import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import Mock
from urllib.error import HTTPError, URLError

from scripts import fetch_github_stats as watch

REPO = "example/scientific-engine"
STAMP = "2026-12-29T12:00:00Z"
CONFIG = {"tool": "Example", "repo": REPO, "tier": "reference", "notes": "Fixture"}
METADATA = {
    "full_name": REPO, "private": False, "archived": False,
    "stargazers_count": 42, "pushed_at": STAMP, "license": {"spdx_id": "MIT"},
}
RELEASE = {"tag_name": "v1.2.3", "published_at": STAMP, "draft": False, "prerelease": False}


class Response(io.BytesIO):
    def __init__(self, payload, headers=None):
        super().__init__(payload if isinstance(payload, bytes) else json.dumps(payload).encode())
        self.headers = headers or {}


def http_error(code, headers=None):
    return HTTPError(watch.API + REPO, code, "fixture", headers or {}, io.BytesIO())


class WatchTests(unittest.TestCase):
    def setup_client(self, *responses, budget=4):
        opener = Mock(side_effect=list(responses))
        return watch.GitHub(budget, 1, opener)

    def run_refresh(self, client, *, previous=None, configs=None):
        with redirect_stderr(io.StringIO()):
            return watch.refresh(configs or [CONFIG], previous or {}, client, STAMP)

    def test_public_release_snapshot_and_registry_roundtrip(self):
        client = self.setup_client(Response(METADATA), Response(RELEASE))
        rows, counts = self.run_refresh(client)
        self.assertEqual(counts, {"current": 1})
        self.assertEqual(client.calls, 2)
        self.assertEqual(rows[0]["release"], "v1.2.3")
        self.assertEqual(rows[0]["release_published_at"], STAMP)
        request = client.opener.call_args_list[0].args[0]
        self.assertNotIn("Authorization", dict(request.header_items()))
        self.assertEqual(request.full_url, watch.API + REPO)
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "registry.csv"
            watch.write_registry(target, rows)
            self.assertEqual(watch.read_registry(target), {REPO: rows[0]})

    def test_release_404_only_is_success(self):
        archived = dict(METADATA, archived=True, license=None)
        client = self.setup_client(Response(archived), http_error(404))
        rows, counts = self.run_refresh(client)
        self.assertEqual(counts, {"archived_no_release": 1})
        self.assertEqual(rows[0]["license"], "unidentified")
        self.assertEqual(rows[0]["release"], "")
        self.assertEqual(rows[0]["checked_at"], STAMP)

    def test_failed_release_leaves_last_complete_values(self):
        before, _ = self.run_refresh(self.setup_client(Response(METADATA), Response(RELEASE)))
        earlier = dict(before[0], checked_at="2026-12-28T12:00:00Z")
        client = self.setup_client(Response(dict(METADATA, stargazers_count=99)), Response(b"{"))
        rows, counts = self.run_refresh(client, previous={REPO: earlier})
        self.assertEqual(counts, {"invalid_response": 1})
        self.assertEqual(rows[0], dict(earlier, status="invalid_response"))

    def test_unavailable_repo_does_not_fetch_release_or_invent_values(self):
        for failure in (URLError("offline"), http_error(404)):
            with self.subTest(failure=failure):
                client = self.setup_client(failure)
                rows, counts = self.run_refresh(client)
                self.assertEqual(counts, {"unavailable": 1})
                self.assertEqual(client.calls, 1)
                self.assertEqual(rows[0]["stars"], "")
                self.assertEqual(rows[0]["checked_at"], "")

    def test_rate_limit_stops_further_requests(self):
        second = dict(CONFIG, repo="example/other")
        client = self.setup_client(http_error(403, {"X-RateLimit-Remaining": "0"}))
        rows, counts = self.run_refresh(client, configs=[CONFIG, second])
        self.assertEqual(counts, {"rate_limited": 2})
        self.assertEqual(client.calls, 1)
        self.assertTrue(all(row["checked_at"] == "" for row in rows))

    def test_budget_does_not_commit_incomplete_repository_observation(self):
        client = self.setup_client(Response(METADATA), budget=1)
        rows, counts = self.run_refresh(client)
        self.assertEqual(counts, {"budget_exhausted": 1})
        self.assertEqual(client.calls, 1)
        self.assertEqual(rows[0]["license"], "")

    def test_wrong_repository_identity_is_rejected(self):
        client = self.setup_client(Response(dict(METADATA, full_name="example/unexpected")))
        rows, counts = self.run_refresh(client)
        self.assertEqual(counts, {"invalid_response": 1})
        self.assertEqual(rows[0]["checked_at"], "")
        self.assertEqual(client.calls, 1)

    def test_cli_does_not_replace_corrupt_existing_registry(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            config = root / "watch.yaml"
            config.write_text(json.dumps({"repos": [CONFIG]}), encoding="utf-8")
            existing = root / "registry.csv"
            payload = b"unexpected,columns\nold,data\n"
            existing.write_bytes(payload)
            with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
                code = watch.main(["--config", str(config), "--output", str(existing)])
            self.assertEqual(code, 2)
            self.assertEqual(existing.read_bytes(), payload)


if __name__ == "__main__":
    unittest.main()
