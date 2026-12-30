"""Failure controls for the source-only AI Feynman diagnostic."""

from hashlib import sha256
import unittest
from unittest.mock import patch

from scripts.check_feynman_epochs import check, native_fit


class FeynmanEpochTests(unittest.TestCase):
    def test_mutated_source_is_rejected_before_parsing(self):
        filename = "S_run_aifeynman.py"
        source = b"synthetic bytes"
        digest = sha256(source).hexdigest()
        with patch.object(native_fit, "FEYNMAN_SOURCE", {filename: digest}):
            with self.assertRaisesRegex(ValueError, "Source digest mismatch"):
                check({filename: source + b" "})


if __name__ == "__main__":
    unittest.main()
