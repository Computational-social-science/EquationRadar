import itertools
import json
import sys
import unittest

from bench_harness.route_policy import choose, probe, structure, validate_rules


def method(name, loss=0.2, *, se=0.03, instability=0.1, nodes=5, mechanism="passed"):
    return {
        "method": name, "status": "complete", "loss": loss, "se": se,
        "instability": instability, "nodes": nodes, "mechanism": mechanism,
    }


class MechanismControls(unittest.TestCase):
    def test_positive_increasing_plant_and_sign_flip(self):
        variables = ["x0", "x1"]
        rules = {
            "domain": {"x0": [0, 3], "x1": [0, 3]},
            "positive": True,
            "monotone": {"x0": "increasing", "x1": "decreasing"},
            "required": variables,
        }
        plant = probe("4+x0-x1", variables, rules)
        self.assertEqual(plant["status"], "passed")
        self.assertTrue(all(test["checks"] > 0 for test in plant["tests"]))
        corrupted = probe("x1-x0-4", variables, rules)
        self.assertEqual(corrupted["status"], "failed")
        failed = {test["rule"] for test in corrupted["tests"] if not test["passed"]}
        self.assertEqual(failed, {"positive", "monotone"})
        positive = next(test for test in corrupted["tests"] if test["rule"] == "positive")
        self.assertLess(positive["counterexample"]["outputs"][0], 0)

    def test_permutation_zero_and_dependence_have_independent_corruptions(self):
        variables = ["x0", "x1"]
        rules = {
            "domain": {"x0": [-1, 2], "x1": [-1, 2]},
            "swap": [variables],
            "zero_when": variables,
            "required": variables,
        }
        self.assertEqual(probe("x0*x1", variables, rules)["status"], "passed")
        for formula, expected in (
            ("x0*x1*(1+x0)", "swap"),
            ("x0*x1+1", "zero_when"),
            ("x0*0", "required"),
        ):
            with self.subTest(formula=formula):
                result = probe(formula, variables, rules)
                self.assertEqual(result["status"], "failed")
                failed = {test["rule"] for test in result["tests"] if not test["passed"]}
                self.assertEqual(failed, {expected})
                self.assertTrue(all("counterexample" in test for test in result["tests"]
                                    if not test["passed"]))

    def test_non_strict_monotone_with_tolerance_without_cumulative_drift(self):
        rules = {"domain": {"x0": [0, 1]}, "monotone": {"x0": "increasing"}}
        for formula in ("3", "1-1e-10*x0"):
            with self.subTest(formula=formula):
                self.assertEqual(probe(formula, ["x0"], rules)["status"], "passed")
        self.assertEqual(probe("1-1e-8*x0", ["x0"], rules)["status"], "failed")

    def test_domain_only_success_is_unassessed_and_hole_has_explicit_counterexample(self):
        variables = ["x0"]
        rules = {"domain": {"x0": [-1, 2]}}
        self.assertEqual(probe("2", variables, rules)["status"], "unassessed")
        self.assertEqual(probe("2", variables, {**rules, "positive": False})["status"], "unassessed")
        self.assertEqual(probe("2", variables, {}), {"status": "unassessed", "tests": []})
        corrupted = probe("x0/x0", variables, rules)
        self.assertEqual(corrupted["status"], "failed")
        self.assertEqual(corrupted["tests"][0]["counterexample"], {
            "kind": "undefined", "inputs": [{"x0": 0.0}], "outputs": [None],
        })
        json.dumps(corrupted, allow_nan=False)

    def test_nonfinite_expression_and_strictly_positive_zero_failure(self):
        variables = ["x0"]
        large = sys.float_info.max
        rules = {"domain": {"x0": [-large, large]}}
        self.assertEqual(probe("1", variables, rules)["status"], "unassessed")
        overflow = probe("x0*x0", variables, rules)
        self.assertEqual(overflow["status"], "failed")
        self.assertIsNone(overflow["tests"][0]["counterexample"]["outputs"][0])
        json.dumps(overflow, allow_nan=False)
        result = probe("x0", variables, {"domain": {"x0": [0, 1]}, "positive": True})
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["tests"][1]["counterexample"]["outputs"], [0.0])

    def test_syntax_attacks_and_alias_mismatches(self):
        for formula in ("x0.real", "__import__('os')", "x1", "x0 # hi", "1e9999"):
            with self.subTest(formula=formula):
                result = probe(formula, ["x0"], {})
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["tests"][0]["rule"], "syntax")
        for variables in (["feature"], ["x1"], ["x0", "x0"]):
            with self.subTest(variables=variables), self.assertRaises(ValueError):
                validate_rules({}, variables)

    def test_rejects_malformed_rules(self):
        domain = {"x0": [0, 1], "x1": [0, 2]}
        cases = [
            None, [], {"positive": True},
            {"domain": {"x0": [0, 1]}},
            {"domain": {"x0": [1, 1], "x1": [0, 2]}},
            {"domain": {"x0": [False, 1], "x1": [0, 2]}},
            {"domain": {"x0": [0, float("inf")], "x1": [0, 2]}},
            {"domain": domain, "positive": 1},
            {"domain": domain, "monotone": {"x0": "flat"}},
            {"domain": domain, "monotone": {"x2": "increasing"}},
            {"domain": domain, "swap": [["x0", "x1"]]},
            {"domain": domain, "swap": [["x0", "x0"]]},
            {"domain": domain, "required": ["x2"]},
            {"domain": domain, "required": ["x1", "x1"]},
            {"domain": {"x0": [1, 2], "x1": [0, 2]}, "zero_when": ["x0"]},
            {"domain": domain, "unexpected": True},
        ]
        for rules in cases:
            with self.subTest(rules=rules), self.assertRaises(ValueError):
                validate_rules(rules, ["x0", "x1"])


class StructureControls(unittest.TestCase):
    def test_repeated_folds_and_constant_abstracted_distances(self):
        formulas = ["x0 + 1", "2 + x0", "sin(x0 + 3)"]
        expected = {"instability": (1 / 7 + 1 / 7) / 3, "nodes": 3}
        for permuted in itertools.permutations(formulas):
            self.assertEqual(structure(list(permuted), ["x0"]), expected)
        self.assertEqual(structure(["x0"], ["x0"]), {"instability": 0.0, "nodes": 1})
        with self.assertRaises(ValueError):
            structure([], ["x0"])


class RoutingControls(unittest.TestCase):
    def test_wrong_best_predictor_anchors_but_cannot_route(self):
        variables = ["x0"]
        rules = {"domain": {"x0": [0, 1]}, "positive": True}
        wrong = probe("-1-x0", variables, rules)["status"]
        right = probe("1+x0", variables, rules)["status"]
        result = choose([
            method("wrong", 0.1, mechanism=wrong),
            method("right", 0.12, mechanism=right),
            method("outside", 0.14, instability=0.0, nodes=1),
            method("unassessed", 0.11, mechanism="unassessed", instability=0.0),
        ], 1.0)
        self.assertEqual((result["status"], result["method"], result["best_predictor"]),
                         ("constrained", "right", "wrong"))
        self.assertEqual(result["limit"], 0.13)
        self.assertEqual(result["eligible"], ["right"])
        self.assertEqual(result["reasons"]["wrong"], ["mechanism_failed"])
        self.assertEqual(result["reasons"]["outside"], ["above_accuracy_limit"])
        self.assertEqual(result["reasons"]["unassessed"], ["mechanism_unassessed"])

    def test_failed_or_unassessed_cannot_supply_fallback_in_assessed_context(self):
        result = choose([method("wrong", mechanism="failed"),
                         method("unknown", mechanism="unassessed")], 1.0)
        self.assertEqual((result["status"], result["method"]), ("abstain", None))

    def test_tie_order_partial_folds_dominance_and_permutation(self):
        rows = [
            method("B", mechanism="unassessed"), method("A", mechanism="unassessed"),
            method("simpler", nodes=3, mechanism="unassessed"),
            method("dominated", 0.22, nodes=7, instability=0.2, mechanism="unassessed"),
            {"method": "partial", "status": "partial", "loss": 0.0},
        ]
        expected = choose(rows, 1.0)
        self.assertEqual((expected["status"], expected["method"], expected["best_predictor"]),
                         ("provisional", "simpler", "A"))
        self.assertEqual(expected["eligible"], ["simpler", "A", "B", "dominated"])
        self.assertEqual(expected["reasons"]["partial"], ["incomplete"])
        for permuted in itertools.permutations(rows):
            self.assertEqual(choose(list(permuted), 1.0), expected)

    def test_zero_se_floor_and_strict_baseline(self):
        rows = [method("anchor", 0.25, se=0), method("on_baseline", 0.2500000000005)]
        output = choose(rows, 0.2500000000005)
        self.assertEqual(output["limit"], 0.25 + 1e-12)
        self.assertEqual(output["eligible"], ["anchor"])
        self.assertEqual(output["reasons"]["on_baseline"], ["does_not_beat_baseline"])
        self.assertEqual(choose(rows, 0.25)["status"], "abstain")

    def test_empty_and_all_incomplete_abstain(self):
        self.assertEqual(choose([], 1.0), {
            "status": "abstain", "method": None, "best_predictor": None,
            "limit": None, "eligible": [], "reasons": {},
        })
        self.assertEqual(choose([{"method": "partial", "status": "partial"}], 1.0)["status"],
                         "abstain")

    def test_invalid_metrics_rows_and_baseline(self):
        for field, value in (
            ("loss", float("nan")), ("se", -1), ("nodes", 0), ("instability", 1.1),
            ("mechanism", None), ("status", []), ("loss", True), ("se", 10**1000),
        ):
            with self.subTest(field=field), self.assertRaises(ValueError):
                choose([method("a") | {field: value}], 1.0)
        with self.assertRaises(ValueError):
            choose([method("a"), method("a")], 1.0)
        with self.assertRaises(ValueError):
            choose([], float("inf"))
        with self.assertRaises(ValueError):
            choose([method("a", sys.float_info.max, se=sys.float_info.max)], 1.0)


if __name__ == "__main__":
    unittest.main()
