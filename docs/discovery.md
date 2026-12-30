# Manual paper discovery

Run the helper from the EquationRadar root with Python 3.11 or newer. It uses only the standard library.

~~~powershell
python -B scripts/fetch_arxiv_sr.py --query symbolic-regression --limit 15
python -B scripts/fetch_arxiv_sr.py --query equation-discovery --query benchmark-lineage --since 2026-12-01
python -B -m unittest discover -s tests -p test_paper_watch.py -v
~~~

With no query option, the helper runs all presets in [paper_queries.yaml](../configs/paper_queries.yaml). The file is YAML written in JSON syntax. Each preset specifies one arXiv query expression and the tags it adds. Each request retrieves one bounded page, sorted by latest update. The default is 15 records per query. The date filter applies to newly returned records by their arXiv update date, and leaves older staged editions available. The printed total identifies when a query exceeded the requested page. [arXiv API manual](https://info.arxiv.org/help/api/user-manual.html)

**Use one active edition.** When an archival journal or proceedings article exists, cite that version alone. Verify its title, authors, full text, identifiers, corrections and supplements. Check each imported result and page again. Replace the active reading reference and rebuild the bibliography, tables and site together. Preserve historical evidence in its source archive. A programme entry, submission or non-archival workshop presentation alone does not supply a published article.

The intake helper suppresses new and previously staged preprints when the normalized title and first author match a published record. Changed titles and author order need inspection against the publisher. A normalized match is a filter and cannot establish authorship on its own. The active bibliography rejects dual versions and inconsistent versions. For the 29 December 2026 snapshot, 26 works without verified final editions were checked by title against Crossref and inspected against primary venue records where available. A similarly titled 1988 paper did not match the SINDy paper's authors or topic. Negative searches do not prove absence.

Inspect **local/paper_candidates.jsonl** with your editor. Each line identifies one versioned arXiv edition and its source abstract page. The record includes the first-submission date, update date, matched presets and tags. An unpublished work can still yield an unseen version. Distinct numbered revisions remain available for comparison, and `revision_candidate` flags versions above v1. The flag captures any numbered revision. Use the source version history and compare scope, experiments, denominators and numerical conclusions to decide whether a revision merits curating. The search endpoint normally returns the latest version of a work. Previously observed versions survive in staging, but the helper does not enumerate full version histories. [arXiv version history](https://info.arxiv.org/help/versions.html)

Only the staged candidate file under Git-ignored `local/` is written. The curated `data/papers_feed.jsonl` is read to suppress editions already recorded explicitly. When a curated record has an unversioned ID and no explicit `vN` field, its work is flagged as known but its available editions remain eligible for review. Manually check editions against the primary source before adding a curated record. Curated entries and benchmark results remain a separate review process.

Requests run serially at least three seconds apart. Temporary connection, timeout, rate-limit and server errors are retried up to three times in total, with bounded increasing waits and support for the server’s Retry-After value. A successful empty response is printed explicitly. A failed mandatory query exits nonzero and preserves existing staging. Run one instance at a time. This tool currently reads the public arXiv API. The scope omits venues or papers that are only indexed elsewhere, including OpenReview-only papers. [arXiv API terms](https://info.arxiv.org/help/api/tou.html)

To replay one locally saved Atom feed without network access, pass `--fixture` with one configured `--query`. A separate filename keeps test records away from the main candidate list.

~~~powershell
python -B scripts/fetch_arxiv_sr.py --query symbolic-regression --fixture local/saved.xml --output replay_candidates.jsonl
~~~

