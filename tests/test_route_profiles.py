"""Synthetic controls for the portable validation-profile dossier reader."""

from __future__ import annotations

import itertools
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bench_harness import route, route_profiles


def _stub(method, features, targets, seed, timeout):
    if method == "sparse":
        return {"status": "unavailable", "reason": r"Missing C:\private\solver.exe"}
    return {"status": "ok", "formula": "x0"}


class RouteProfilesTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def dossier(self, name="run", *, test_response=3, rules=None, solver=_stub):
        run, data = self.root / name, self.root / f"{name}.csv"
        data.write_text(
            "x,y,group\n-1,-1,private-1\n-0.75,-1,private-2\n0.5,1,private-3\n"
            f"2.25,1,private-4\n3,{test_response},private-5\n", encoding="utf-8",
        )
        # Freeze the elapsed time to 1 second/attempt without calling any actual solver.
        clock = itertools.count()
        with patch.object(route.time, "perf_counter", side_effect=clock.__next__):
            route.fit(
                data, target="y", features=("x",), group="group", holdout_high="x", out=run,
                methods=("sparse", "quadratic", "linear"), folds=2, seed=41, timeout=3,
                rules=rules, solver=solver,
            )
        data.unlink()
        return run

    @staticmethod
    def read(run):
        return route_profiles.profile(run, name="control", title="Control", kind="Planted", caption="Known area")

    @staticmethod
    def mutate(path, edit):
        original = path.read_text(encoding="utf-8")
        document = json.loads(original)
        edit(document)
        path.write_text(json.dumps(document), encoding="utf-8")
        return original

    def test_planted_area_known_from_rectangles_and_holdout_isolation(self):
        original = self.read(self.dossier())
        changed = self.read(self.dossier("changed", test_response=17))
        self.assertEqual(original["methods"], changed["methods"])
        self.assertEqual(original["method"], changed["method"])
        self.assertEqual(original["formula"], changed["formula"])
        self.assertEqual(original["holdout"]["rmse"], 0)
        self.assertEqual(changed["holdout"]["rmse"], 14)
        self.assertEqual(original["holdout"]["groups"], 1)
        self.assertIsNone(original["holdout"]["row_nmse"])
        self.assertEqual(original["holdout"]["within_10pct"], 1)
        self.assertEqual(original["holdout"]["within_1pct"], 1)
        self.assertEqual(changed["holdout"]["within_10pct"], 0)
        self.assertEqual(changed["holdout"]["within_1pct"], 0)
        self.assertEqual(original["feature_map"], {"x0": "x"})
        self.assertEqual((original["development_groups"], original["holdout_groups"], original["observations"]),
                         (4, 1, 5))
        linear, quadratic, sparse = original["methods"]
        self.assertEqual([row["id"] for row in (linear, quadratic, sparse)], ["linear", "quadratic", "sparse"])
        self.assertEqual(linear["errors"], [0, 0.25, 0.5, 1.25])
        independent_area = 0.25 * 0.25 + 0.25 * 0.50 + 0.50 * 0.75
        self.assertEqual(linear["axes"][0], independent_area)
        self.assertEqual(linear["loss"], (0 + 0.25**2 + 0.5**2 + 1.25**2) / 4)
        decision = json.loads((self.root / "run" / "decision.json").read_text(encoding="utf-8"))
        per_group = {
            int(group): mse for fold in decision["baseline_folds"]
            for group, mse in fold["validation_group_mse"].items()
        }
        self.assertEqual(linear["axes"][1], sum(
            error**2 < per_group[group] for group, error in enumerate((0, 0.25, 0.5, 1.25))
        ) / 4)
        self.assertEqual(linear["axes"][2:], [None, 1, 1, 0.5])
        self.assertEqual(sparse["axes"], [None] * 6)
        self.assertEqual(sparse["errors"], [])
        self.assertEqual(sparse["reasons"], ["incomplete", "unavailable"])
        serialized = json.dumps(original)
        self.assertNotIn("private", serialized)
        self.assertNotIn("input_sha256", serialized)

    def test_inconsistent_dossier_is_rejected(self):
        run = self.dossier()
        checks = (
            ("decision.json", lambda d: d["rows"][2].update(loss=42), "linear summary.*loss"),
            ("decision.json", lambda d: d.update(eligible=[]), "Decision.*eligible"),
            ("decision.json", lambda d: d.update(baseline=42), "Baseline summary.*baseline"),
            ("decision.json", lambda d: d["baseline_folds"][0]["validation_group_mse"].update({"4": 0}),
             "Group losses.*baseline fold"),
            ("split.json", lambda d: d["validation_group_ids"][0].append(4), "partition"),
            ("split.json", lambda d: d["groups"][0]["rows"].append(4), "row membership"),
            ("result.json", lambda d: d.update(status="refit_failed"), "successful refit"),
            ("result.json", lambda d: d["holdout"]["scores"].update(total=True), "score total.*row count"),
            ("result.json", lambda d: d["holdout"]["scores"].update(nmse=-1), "row NMSE.*nonnegative"),
            ("result.json", lambda d: d["holdout"]["scores"]["pointwise_acc"].update({"0.1": 0.5}),
             "pointwise accuracy.*row count"),
            ("result.json", lambda d: d["holdout"]["scores"]["pointwise_acc"].update({"0.1": 0}),
             "disagree across tolerances"),
            ("model.json", lambda d: d.update(formula="0"), "Frozen model.*formula"),
        )
        for filename, edit, reason in checks:
            with self.subTest(reason=reason):
                path = run / filename
                original = self.mutate(path, edit)
                try:
                    with self.assertRaisesRegex(ValueError, reason):
                        self.read(run)
                finally:
                    path.write_text(original, encoding="utf-8")
        self.assertEqual(self.read(run)["run_status"], "scored")

    def test_trial_membership_and_raw_loss_disagreement(self):
        run = self.dossier()
        path = run / "trials.jsonl"
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        original = list(records)
        path.write_text("\n".join(map(json.dumps, records[:-2] + records[-1:])), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Missing validation trial"):
            self.read(run)
        path.write_text("\n".join(map(json.dumps, records + records[:1])), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate validation trial"):
            self.read(run)
        record = next(record for record in records if record["method"] == "linear")
        record["validation_group_mse"] = dict.fromkeys(record["validation_group_mse"], 0)
        path.write_text("\n".join(map(json.dumps, records)), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "linear summary.*loss"):
            self.read(run)
        self.assertEqual(len(original), 7)

    def test_unavailable_refit_failed_and_holdout_failed(self):
        def unavailable(*_):
            return {"status": "unavailable"}

        empty = self.read(self.dossier("empty", solver=unavailable))
        self.assertEqual(empty["run_status"], "abstain")
        self.assertIsNone(empty["holdout"])
        self.assertIsNone(empty["best_predictor"])
        for method in empty["methods"]:
            self.assertEqual(method["axes"], [None] * 6)
            self.assertEqual(method["errors"], [])

        def refit_fails(method, features, targets, seed, timeout):
            return {"status": "failed", "reason": "synthetic failure"} if seed == 43 else _stub(
                method, features, targets, seed, timeout,
            )

        failed = self.read(self.dossier("refit-failed", solver=refit_fails))
        self.assertEqual(failed["method"], "linear")
        self.assertEqual(failed["run_status"], "refit_failed")
        self.assertIsNone(failed["formula"])
        self.assertIsNone(failed["holdout"])

        rules = {"domain": {"x0": [-1, 2.25]}, "monotone": {"x0": "increasing"}}
        holdout_failed = self.read(self.dossier("holdout-failed", rules=rules))
        self.assertEqual(holdout_failed["run_status"], "holdout_failed")
        self.assertIsNone(holdout_failed["holdout"]["rmse"])
        self.assertEqual(holdout_failed["holdout"]["rows"], 1)
        self.assertIsNone(holdout_failed["holdout"]["beats_baseline"])
        self.assertEqual(holdout_failed["methods"][0]["passes"], 2)
        self.assertEqual(holdout_failed["methods"][0]["axes"][2], 1)

    def test_writer_keeps_dossier_and_existing_report_bytes(self):
        run = self.dossier()
        evidence = {path: path.read_bytes() for path in run.iterdir()}
        output = route_profiles.write_report(run)
        self.assertEqual(output, run / "report.html")
        self.assertEqual({path: path.read_bytes() for path in run.iterdir() if path != output}, evidence)
        original_report = output.read_bytes()
        with self.assertRaises(FileExistsError):
            route_profiles.write_report(run, title="Replacement")
        self.assertEqual(output.read_bytes(), original_report)
        self.assertEqual({path: path.read_bytes() for path in run.iterdir() if path != output}, evidence)

    def test_optional_row_scores_stay_missing(self):
        run = self.dossier()
        self.mutate(run / "result.json", lambda d: d["holdout"].pop("scores"))
        holdout = self.read(run)["holdout"]
        self.assertEqual(holdout["groups"], 1)
        self.assertIsNone(holdout["row_nmse"])
        self.assertIsNone(holdout["within_10pct"])
        self.assertIsNone(holdout["within_1pct"])

    def test_cli_writes_standalone_path_and_escapes_json(self):
        run = self.dossier()
        title = "</ScRiPt><script>bad()</script> & Thé"
        command = [sys.executable, "-B", "-m", "bench_harness.route_profiles", str(run), "--title", title]
        replay = subprocess.run(command, capture_output=True, text=True, check=False, timeout=20)
        self.assertEqual(replay.returncode, 0, replay.stderr)
        self.assertEqual(replay.stderr, "")
        output = run / "report.html"
        self.assertEqual(replay.stdout.strip(), str(output))
        contents = output.read_text(encoding="utf-8")
        self.assertNotIn(title, contents)
        matched = re.search(r'<script type="application/json" id="profile-data">(.*?)</script>', contents)
        self.assertIsNotNone(matched)
        self.assertEqual(json.loads(matched.group(1))["datasets"][0]["title"], title)
        self.assertNotRegex(contents, r'<(?:script|link)\s[^>]*(?:src|href)="')
        self.assertIn("default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:", contents)
        self.assertIn("width: 92%; max-width: 1320px; margin-inline: auto", contents)
        self.assertIn("font-family: Arial, Helvetica, sans-serif", contents)
        self.assertIn('id="rp-svg-export"', contents)
        self.assertIn('id="rp-csv-export"', contents)
        repeat = subprocess.run(command, capture_output=True, text=True, check=False, timeout=20)
        self.assertEqual(repeat.returncode, 2)
        self.assertEqual(output.read_text(encoding="utf-8"), contents)


if __name__ == "__main__":
    unittest.main()
