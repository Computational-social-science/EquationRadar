"""The pinned upstream formatter appends .png to the name of a vector file."""

from pathlib import Path
from types import SimpleNamespace
import unittest

from scripts.prepare_readme import figure_context


class FigureContextTests(unittest.TestCase):
    def test_svg_is_kept_and_unrelated_renames_fail(self):
        svg = Path("srbench-paired.svg")

        def render(name):
            def upstream(items):
                self.assertEqual(items, [{"name": svg.name, "caption": "Summary"}])
                return f"Item 1:\n  - Filename: {name}\n  - Caption: Summary\n"
            return SimpleNamespace(_format_figures_context=upstream)

        for name in (svg.name, svg.name + ".png"):
            content = figure_context(render(name), svg, "Summary")
            self.assertIn("Filename: srbench-paired.svg\n", content)
        with self.assertRaises(ValueError):
            figure_context(render("different.svg.png"), svg, "Summary")
