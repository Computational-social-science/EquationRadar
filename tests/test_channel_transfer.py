"""Planted, bad and missing-support controls for the cross-meeting analysis."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import wave

import numpy as np

from scripts import channel_transfer as transfer


class Channels(unittest.TestCase):
    def test_xml_uses_channel_identifiers_and_rejects_bad_mapping(self):
        xml = ('<meetings><meeting observation="EN1001a"><speaker nxt_agent="A" channel="0"/>'
               '<speaker nxt_agent="C" channel="3"/></meeting></meetings>')
        self.assertEqual(transfer.channel_maps(xml, {"EN1001a": ("A", "C")}),
                         {"EN1001a": {"A": 0, "C": 3}})
        for bad in (xml.replace('channel="3"', 'channel="0"'), xml.replace('channel="3"', 'channel="-1"'),
                    xml.replace('nxt_agent="C"', 'nxt_agent="A"')):
            with self.assertRaises(RuntimeError):
                transfer.channel_maps(bad, {"EN1001a": ("A", "C")})

    def test_rotate_positions_across_gapped_noncanonical_map(self):
        speakers = ["C", "C", "A", "A", "A"]
        mapped = {"A": 4, "C": 2}
        masks = np.array([[True, False, False, True], [False, True, True, False]])
        same = np.array([True, False, True, True])
        aligned = transfer.assignments(masks, speakers, mapped, same)
        self.assertEqual([a.tolist() for a in aligned],
                         [[True, False, True, False], [False, False, False, True]])

    def test_missing_and_mismatched_audio_status(self):
        with TemporaryDirectory() as tmp:
            tracks = Path(tmp)
            for i, frames in ((0, 320), (2, 160)):
                with wave.open(str(transfer.track_path(tracks, "test", i)), "wb") as w:
                    w.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
                    w.writeframes(b"\0" * (frames*2))
            result = transfer.acquisition(tracks, "test", [0, 2, 4], 320)
            self.assertEqual(result["invalid_channels"], [2])
            self.assertEqual(result["missing_channels"], [4])
            self.assertEqual(set(result["tracks"]), {"0", "2"})

    def test_scores_and_all_assignments_required(self):
        yes = np.ones(4, dtype=bool)
        hits = np.array([True, True, False, False])
        same = yes.copy()
        p = [0.25]*4
        transcript = np.array([True, False, True, False])
        designated, reverse, mixed = hits, ~hits, transcript
        result = transfer.score([designated, reverse, mixed], same, hits, p, transcript)
        self.assertEqual([r["D"] for r in result["assignments"]], [10000., -10000., 0.])
        self.assertEqual(result["A"], 15000.)
        self.assertEqual(result["W"], 10000.)
        self.assertEqual(result["assignments"][0]["flagged"], {"n": 2, "matches": 2, "expected": 0.5})
        result = transfer.score([designated, ~yes], same, hits, p, transcript)
        self.assertIsNone(result["A"])
        self.assertIsNone(result["W"])
        self.assertIsNone(result["assignments"][1]["D"])
        self.assertEqual(result["assignments"][1]["flagged"]["n"], 0)

    def test_component_not_meeting_weighting_and_sign_tail(self):
        groups = [(str(i),) for i in range(6)] + [tuple(str(i) for i in range(6, 30))]
        values = {str(i): 1. if i < 5 else 0. if i == 5 else -100. for i in range(30)}
        summary = transfer._summary(values, groups)
        self.assertEqual(summary["median"], 1.)
        self.assertEqual(summary["positive"], 5)
        self.assertEqual(summary["ties"], 1)
        self.assertEqual(summary["p"], (21+7+1)/128)
        values.pop("7")
        summary = transfer._summary(values, groups)
        self.assertFalse(summary["complete"])
        self.assertIsNone(summary["p"])
        self.assertEqual(summary["n_groups"], 7)
        self.assertEqual(summary["n_supported"], 29)
        self.assertEqual(summary["median"], 1.)

    def test_split_omits_entire_calibration_component(self):
        comps = (("EN2001a", "joined"), ("EN2005a", "valid"),
                 *((f"held{i}",) for i in range(6)))
        result = transfer.split(comps)
        self.assertEqual(result["calibration"], ("EN2001a", "joined"))
        self.assertEqual(result["clean"][0], ("valid",))
        self.assertEqual(result["excluded"], ["EN2005a"])


if __name__ == "__main__":
    unittest.main()
