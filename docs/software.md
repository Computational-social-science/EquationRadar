# Software inventory

[Watched repositories](../configs/watched_repos.yaml) is the curated list. [Software registry](../data/tools_registry.csv) is its last public GitHub metadata check. This inventory tracks software artifacts and release availability. Performance results use the evidence requirements in [Methodology](methodology.md).

## Refresh

From the repository root, use Python 3.10 or newer. The watcher uses only the standard library and public GitHub metadata.

```text
python -B scripts/fetch_github_stats.py
python -B scripts/fetch_github_stats.py --repo deep-symbolic-mathematics/llm-srbench --max-requests 2
python -B -m unittest discover -s tests -p test_repo_watch.py -v
```

The configuration uses JSON syntax, a subset of YAML, with a top-level `repos` list. Each entry supplies `tool`, canonical GitHub `repo` (owner/name), `tier` and `notes`. The same repository cannot appear twice. Use `--repo` repeatedly to select several entries. Each run writes the entries in configuration order. Removing a repository from the configuration removes its row on the next write.

The watcher uses up to two sequential GET requests per selected repository, one for the repository and one for its latest GitHub Release. The default budget is 36 requests, configurable up to 60. GitHub documents a baseline unauthenticated quota of 60 requests per hour. Other requests sharing the network's quota can reduce the number available. The watcher stops making requests for the run when it detects rate limiting or exhausts its configured budget. [GitHub REST repository API](https://docs.github.com/en/rest/repos/repos#get-a-repository) · [Release API](https://docs.github.com/en/rest/releases/releases#get-the-latest-release) · [REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api)

## Field interpretation

| Field | Definition |
| --- | --- |
| `tool`, `repo`, `url` | Name, case-insensitive GitHub identity, and canonical public repository URL |
| `tier`, `notes` | Curated inclusion and source context from the configuration |
| `license` | GitHub's SPDX identifier. `unidentified` covers missing or unasserted SPDX metadata |
| `stars`, `pushed_at` | GitHub star count and repository push time in UTC |
| `release`, `release_published_at` | Tag and UTC publication time returned by GitHub's latest published non-prerelease endpoint. Git tags and package-index releases are outside its scope |
| `checked_at` | UTC timestamp of the most recent successful metadata observation for this repository |
| `status` | Outcome of the latest attempted check. A partial refresh preserves the statuses of entries outside its selection |

`current` describes a successful observation with a published release. `no_release` is a successful repository observation with an HTTP 404 from the latest release endpoint. `archived` and `archived_no_release` additionally reflect GitHub's archive flag. A 404 from the repository endpoint is `unavailable`. A network failure, invalid payload, budget stop or rate limit leaves the last successful values and timestamp intact. A first failure leaves metadata blank. `pending` marks a configured entry outside the selection with no prior observation. The CSV is replaced atomically after validation. Exit codes are 0 for successful checks, 1 for one or more unsuccessful selected entries and 2 for invalid inputs or a write failure.

## Inclusion

- **Active core** requires maintenance within six months, an identified open-source license, a documented interface and evidence that the installation can be reproduced. The inaugural metadata refresh did not perform an install replay. Candidate engines such as PySR, its Julia backend and Operon are listed as references until that evidence is available.
- **Research frontier** tracks relevant new papers or major preprints from the past 18 months with published author code. Notes flag ancillary costs, access limits or sparse evidence. The code and paper remain distinct artifacts.
- **Reference** preserves established baselines, benchmark infrastructure and adjacent research software. This tier includes PySINDy and the Zipf teaching example. Repository popularity, push date and software version provide no performance evidence.

The canonical PySR and SymbolicRegression.jl repositories now belong to `astroautomata`. GitHub resolves the historical `MilesCranmer` names to those repositories. [PySR](https://github.com/astroautomata/PySR) · [SymbolicRegression.jl](https://github.com/astroautomata/SymbolicRegression.jl)

Syxplain and LangLaw have author-linked code and are tracked. LangLaw documents an external LLM API as its default. The HybridSR preprint links an official repository whose checked default branch exposes a README only. L2G-SR has a paper record, but an author implementation repository was not established from the checked paper links. These remain discovery leads. [Syxplain author link](https://arxiv.org/abs/2612.31030) · [LangLaw code availability](https://arxiv.org/pdf/2602.22967v1#page=8) · [LangLaw repository](https://github.com/NAKONAKO4/langlaw) · [HybridSR official repository](https://github.com/hennsn/hybrid_sr) · [L2G-SR paper](https://arxiv.org/abs/2610.20685)

The dated inaugural registry captures GitHub API metadata only. For example, LLM-SRBench's README declares MIT while the repository API does not identify an SPDX license. Treat those as separate source observations. [LLM-SRBench README](https://github.com/deep-symbolic-mathematics/llm-srbench#license)
