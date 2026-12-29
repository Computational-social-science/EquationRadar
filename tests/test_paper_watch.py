"""Offline fixtures for the manual arXiv discovery entry point."""

from contextlib import redirect_stderr, redirect_stdout
from io import BytesIO, StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit

from scripts import fetch_arxiv_sr as watch


def entry(version, *, base="2612.12051", updated="2026-12-28"):
    return f"""
        <entry>
          <id>http://arxiv.org/abs/{base}v{version}</id>
          <title>Symbolic regression &amp; equation discovery</title>
          <author><name>Example Author</name></author>
          <published>2026-12-24T00:00:00Z</published>
          <updated>{updated}T00:00:00Z</updated>
        </entry>
    """


def feed(*entries, total=None):
    total = len(entries) if total is None else total
    return f"""
    <feed xmlns="http://www.w3.org/2005/Atom" xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/">
      <opensearch:totalResults>{total}</opensearch:totalResults>
      {"".join(entries)}
    </feed>
    """.encode()


class MetadataTest(unittest.TestCase):
    def test_edition_normalizes_current_and_legacy_identifiers(self):
        self.assertEqual(watch.edition("https://arxiv.org/pdf/2612.12051v2.pdf"), ("2612.12051", 2))
        self.assertEqual(watch.edition("arXiv:hep-th/9901001v3"), ("hep-th/9901001", 3))
        self.assertEqual(watch.edition("2612.12051"), ("2612.12051", None))
        with self.assertRaises(ValueError):
            watch.edition("https://example.com/2612.12051v1")

    def test_atom_metadata_and_explicit_empty_response(self):
        papers, count = watch.parse_atom(feed(entry(2), total=31))
        self.assertEqual(count, 31)
        self.assertEqual(papers[0]["arxiv_id"], "2612.12051v2")
        self.assertEqual(papers[0]["title"], "Symbolic regression & equation discovery")
        self.assertEqual(papers[0]["authors"], ["Example Author"])
        self.assertEqual(papers[0]["date"], "2026-12-28")
        self.assertEqual(papers[0]["first_submitted"], "2026-12-24")
        self.assertEqual(watch.parse_atom(feed()), ([], 0))
        for invalid in (feed(total=1), b"<html></html>", feed(entry(1, updated="2026-01-01"))):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                watch.parse_atom(invalid)

    def test_deduplication_keeps_distinct_unreviewed_revisions(self):
        papers, _ = watch.parse_atom(
            feed(entry(1), entry(2), entry(3), entry(1, base="2612.00022", updated="2026-12-24"))
        )
        curated = [
            {"arxiv_id": "2612.12051", "version": "v1"},
            {"arxiv_id": "", "version": "published", "url": "https://example.com/a"},
        ]
        queries = [
            ({"name": "equations", "tags": ["equations"]}, papers),
            ({"name": "baselines", "tags": ["benchmark"]}, papers[1:3]),
        ]
        result = watch.stage(curated, [], queries, "2026-12-25")
        self.assertEqual([x["arxiv_id"] for x in result], ["2612.12051v3", "2612.12051v2"])
        self.assertEqual(result[0]["tags"], ["benchmark", "equations"])
        self.assertEqual(result[0]["queries"], ["baselines", "equations"])
        self.assertTrue(result[0]["revision_candidate"])
        self.assertTrue(result[0]["known_work"])
        updated = watch.stage([*curated, {"arxiv_id": "2612.12051v2"}], result, [], "2026-12-30")
        self.assertEqual([x["arxiv_id"] for x in updated], ["2612.12051v3"])

    def test_curated_unknown_version_does_not_hide_a_revision(self):
        papers, _ = watch.parse_atom(feed(entry(2)))
        result = watch.stage(
            [{"arxiv_id": "2612.12051", "version": "preprint"}],
            [],
            [({"name": "equations", "tags": []}, papers)],
            None,
        )
        self.assertEqual(result[0]["arxiv_id"], "2612.12051v2")
        self.assertTrue(result[0]["known_work"])


class RequestTest(unittest.TestCase):
    def test_retry_after_is_respected_and_query_is_encoded(self):
        error = HTTPError(watch.API, 429, "slow down", {"Retry-After": "7"}, BytesIO())
        opener = Mock(side_effect=[error, BytesIO(feed())])
        wait = Mock()
        self.assertEqual(watch.fetch('ti:"symbolic regression"', 5, 3, opener=opener, wait=wait), feed())
        wait.assert_called_once_with(7)
        request = opener.call_args.args[0]
        self.assertEqual(
            parse_qs(urlsplit(request.full_url).query),
            {
                "search_query": ['ti:"symbolic regression"'],
                "start": ["0"],
                "max_results": ["5"],
                "sortBy": ["lastUpdatedDate"],
                "sortOrder": ["descending"],
            },
        )

    def test_exhausted_transient_errors_and_permanent_error(self):
        opener = Mock(side_effect=URLError("offline"))
        wait = Mock()
        with self.assertRaises(URLError):
            watch.fetch("all:example", 1, 3, opener=opener, wait=wait)
        self.assertEqual([call.args[0] for call in wait.call_args_list], [3, 6])
        opener = Mock(side_effect=HTTPError(watch.API, 403, "forbidden", None, BytesIO()))
        wait = Mock()
        with self.assertRaises(HTTPError):
            watch.fetch("all:example", 1, 3, opener=opener, wait=wait)
        self.assertEqual(opener.call_count, 1)
        wait.assert_not_called()


class ManualWorkflowTest(unittest.TestCase):
    def test_empty_and_invalid_fixtures_preserve_prior_staging_and_curated_data(self):
        with TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            (root / "configs").mkdir()
            (root / "data").mkdir()
            curated = root / "data" / "papers_feed.jsonl"
            curated.write_bytes(b'{"arxiv_id":"2612.12051v1","version":"v1"}\n')
            curated_bytes = curated.read_bytes()
            config = {"queries": [{"name": "sr", "search_query": "all:SR", "tags": ["sr"]}]}
            (root / "configs" / "paper_queries.yaml").write_text(json.dumps(config), encoding="utf-8")
            fixture = root / "saved.xml"
            args = ["--query", "sr", "--fixture", str(fixture)]
            output = root / "local" / "paper_candidates.jsonl"
            with redirect_stdout(StringIO()) as stdout, redirect_stderr(StringIO()) as stderr:
                fixture.write_bytes(feed(entry(1), entry(2)))
                self.assertEqual(watch.main(args, root=root), 0)
                before = output.read_bytes()
                self.assertEqual(json.loads(before)["version"], "v2")
                fixture.write_bytes(feed())
                self.assertEqual(watch.main(args, root=root), 0)
                self.assertEqual(output.read_bytes(), before)
                fixture.write_bytes(b"<broken")
                self.assertEqual(watch.main(args, root=root), 1)
                self.assertEqual(output.read_bytes(), before)
                self.assertEqual(curated.read_bytes(), curated_bytes)
                self.assertIn("received 0 of 0 matches", stdout.getvalue())
                self.assertIn("Staging was not updated", stderr.getvalue())

    def test_output_cannot_address_the_curated_directory(self):
        with redirect_stderr(StringIO()), self.assertRaises(SystemExit) as failure:
            watch.arguments(["--output", "../data/papers_feed.jsonl"])
        self.assertEqual(failure.exception.code, 2)

