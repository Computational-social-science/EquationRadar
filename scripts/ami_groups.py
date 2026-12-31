"""Define the AMI panels from meeting and participant metadata only."""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from xml.dom.minidom import parseString
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from scripts.measure_speech import require, sha

ARCHIVE = "b56e5babb2496b8795deeeda7e71178d7fbc9963f94276cf2a3f4b56ebbc9f9d"
SOURCE = "https://groups.inf.ed.ac.uk/ami/AMICorpusAnnotations/ami_public_manual_1.6.2.zip"
METADATA = "corpusResources/meetings.xml"
EMPTY = {"EN2002c.D", "EN2009b.D", "IN1001.D", "EN2009c.D", "EN2003a.D"}
# Starts are usable. Omit entire affected recordings only in the declared sensitivity.
ISSUES = frozenset(("EN2005a", "EN2006a", "ES2008a", "ES2011c", "TS3003d"))
PANELS = ("natural", "scenario")


@dataclass(frozen=True)
class Grouping:
    members: dict[str, tuple[str, ...]]
    clusters: dict[str, tuple[tuple[str, ...], ...]]
    audit: dict


def _metadata(raw):
    meetings = {}
    for m in ET.fromstring(raw):
        key = m.attrib["observation"]
        require(key not in meetings and key[1] in "NSB", "Unexpected meeting or duplicate ID.")
        agents = {a.attrib["nxt_agent"]: a.attrib["global_name"] for a in m}
        require(len(agents) == len(m) == len(set(agents.values())) and all(agents.values()),
                "An agent lacks a distinct participant tag.")
        meetings[key] = agents
    return meetings


def _blocks(records, keys):
    """Connected components using either series membership or a shared global name."""
    sets = []
    for key in sorted(keys):
        tags = {("series", key[:6])} | {("person", x) for x in records[key].values()}
        group = {key}
        for names, existing in sets.copy():
            if names & tags:
                sets.remove((names, existing))
                tags.update(names)
                group.update(existing)
        sets.append((tags, group))
    return tuple(sorted(tuple(sorted(g)) for _, g in sets))


def _check_blocks(raw, groups):
    """Reconstruct both sets and the partition from an explicit meeting graph."""
    with parseString(raw) as doc:
        people = {m.getAttribute("observation"):
                  {x.getAttribute("global_name") for x in m.getElementsByTagName("speaker")}
                  for m in doc.getElementsByTagName("meeting")}
    n = {k for k in people if k.startswith(("EN", "IN"))}
    existing = set().union(*(people[i] for i in n))
    s = {k for k in people if k.startswith(("IS", "ES", "TS"))}
    s = {k for k in s if not any(people[z] & existing for z in s if k[:-1] == z[:-1])}
    for panel, remaining in zip(PANELS, (n, s), strict=True):
        expected = set()
        while remaining:
            pool = {remaining.pop()}
            found = True
            while found:
                neighbors = {i for i in remaining if any(
                    i[:6] == j[:6] or not people[i].isdisjoint(people[j]) for j in pool
                )}
                found = bool(neighbors)
                pool.update(neighbors)
                remaining.difference_update(neighbors)
            expected.add(tuple(sorted(pool)))
        require(expected == set(groups[panel]), "Component graph disagrees with meeting membership.")


def partition(records):
    natural = {k for k in records if k[1] == "N"}
    scenario = {k for k in records if k[1] == "S"}
    people = set().union(*(set(records[k].values()) for k in natural))
    overlap = people & set().union(*(set(records[k].values()) for k in scenario))
    linked = {k[:6] for k in scenario if overlap.intersection(records[k].values())}
    hold = {k for k in scenario if k[:6] not in linked}
    require(all(not people.intersection(records[k].values()) for k in hold),
            "The two panels share participant tags.")
    selected = {"natural": natural, "scenario": hold}
    groups = {panel: _blocks(records, keys) for panel, keys in selected.items()}
    stats = {
        "meetings": len(records),
        "other_scenario_excluded": sum(k[1] == "B" for k in records),
        "shared_participant_tags": len(overlap),
        "scenario_series_excluded": len(linked),
        "scenario_meetings_excluded": len(scenario - hold),
    }
    for panel, keys in selected.items():
        stats[panel] = {
            "meetings": len(keys), "series": len({k[:6] for k in keys}),
            "participant_tags": len(set().union(*(set(records[k].values()) for k in keys))),
            "cluster_sizes": sorted(map(len, groups[panel])),
        }
    return groups, stats


def _streams(archive, records):
    members = archive.namelist()
    require(len(set(members)) == len(members), "Duplicate archive member.")
    streams = {p[len("words/"):-len(".words.xml")] for p in members
               if p.startswith("words/") and p.endswith(".words.xml")}
    segments = {p[len("segments/"):-len(".segments.xml")] for p in members
                if p.startswith("segments/") and p.endswith(".segments.xml")}
    roster = {k + "." + a for k, agents in records.items() for a in agents}
    require(len(streams) == 687 and streams == segments == roster | EMPTY and not roster & EMPTY,
            "Incorrect channel inventory.")
    for stem in sorted(EMPTY):
        for layer in ("words", "segments"):
            require(len(ET.fromstring(archive.read(f"{layer}/{stem}.{layer}.xml"))) == 0,
                    "A non-roster channel is not empty.")


def inventory(archive):
    raw = archive.read(METADATA)
    records = _metadata(raw)
    require(Counter(k[1] for k in records) == {"N": 26, "S": 138, "B": 7},
            "Wrong edition or unscheduled type of meeting.")
    _streams(archive, records)
    groups, metadata = partition(records)
    _check_blocks(raw, groups)
    require(metadata["shared_participant_tags"] == 11 and metadata["scenario_series_excluded"] == 7
            and metadata["natural"]["cluster_sizes"] == [1, 1, 1, 2, 4, 4, 4, 9]
            and metadata["scenario"]["cluster_sizes"] == [4] * 28,
            "Participant overlap or cluster sizes changed.")
    metadata["empty_non_roster_channels"] = len(EMPTY)
    members = {key: tuple(sorted(agents)) for key, agents in records.items()}
    return Grouping(members, groups, metadata)


def open_source(path: Path):
    require(sha(path) == ARCHIVE, "AMI manual archive digest mismatch.")
    return ZipFile(path)
