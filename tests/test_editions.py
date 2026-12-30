"""A published paper replaces its earlier deposit in all active views."""

from copy import deepcopy
import unittest

from scripts import editions, evidence, fetch_arxiv_sr


class Editions(unittest.TestCase):
    def setUp(self):
        self.paper = dict(title="A field – test", authors=["A. Çan"],
                          venue="Research proceedings", version="Proceedings",
                          arxiv_id="", url="https://example.org/final", status="Peer reviewed")
        self.draft = dict(title="A FIELD TEST", authors=["A Can"], venue="arXiv",
                          version="v2", arxiv_id="2401.12345v2", status="Preprint",
                          url="https://arxiv.org/abs/2401.12345v2", date="2024-10-01")

    def test_valid_distinct_editions_and_denied_duplicates(self):
        for r in (self.paper, self.draft):
            editions.validate_editions([r])
        with self.assertRaises(ValueError):
            editions.validate_editions([self.paper, self.draft])
        for item in (dict(self.paper, arxiv_id=self.draft["arxiv_id"]),
                     dict(self.paper, url=self.draft["url"]),
                     dict(self.draft, status="Peer reviewed"), dict(self.draft, version="v3")):
            with self.assertRaises(ValueError):
                editions.validate_editions([item])

    def test_old_candidates_leave_the_queue_if_published(self):
        prior = dict(self.draft, arxiv_id="2401.12345v1", version="v1")
        different = deepcopy(self.draft)
        different.update(authors=["B. Yang"], arxiv_id="2410.51515v2")
        batches = [({"name": "selection", "tags": []}, [self.draft, different])]
        result = fetch_arxiv_sr.stage([self.paper], [prior], batches, None)
        self.assertEqual([x["arxiv_id"] for x in result], ["2410.51515v2"])

    def test_one_bibtex_record_per_cited_edition(self):
        active = evidence.references()
        bib = (evidence.ROOT / "references.bib").read_text(encoding="utf-8")
        records = bib.strip().split("\n\n")
        self.assertEqual(len(active), len(records))
        for key in ("srbench21", "af2", "llmsr", "llmsrbench", "srbench25", "af1", "sindy"):
            self.assertTrue(editions.published(next(r for r in active if r["id"] == key)))
        for row in active:
            text, = [x for x in records if "{"+row["id"]+"," in x.splitlines()[0]]
            self.assertIn("url={"+row["url"]+"}", text)
            if editions.published(row):
                self.assertNotIn("eprint=", text)
                self.assertNotIn("arxiv.org", text.lower())
            else:
                self.assertIn("eprint={"+row["arxiv_id"]+"}", text)
