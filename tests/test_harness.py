import json
import unittest

from bench_harness import (
    EvaluationError,
    ExpressionError,
    SeedScore,
    anytime_incumbent,
    ast_complexity,
    evaluate,
    evaluate_rows,
    make_trial,
    paired_bootstrap_interval,
    parse_expression,
    score_predictions,
    summarize_seeds,
    symbolic_recovery,
    tree_edit_distance,
)


def expression(source):
    return parse_expression(source, ("x", "y"))


class ArithmeticControls(unittest.TestCase):
    def test_portable_arithmetic_and_row_failures(self):
        tree = expression("sqrt(x) + y^2")
        self.assertEqual(evaluate(tree, {"x": 9, "y": 2}), 7)
        self.assertEqual(evaluate_rows(tree, [{"x": 9, "y": 2}, {"x": -1, "y": 2}, {"x": 9}]), (7, None, None))
        with self.assertRaises(EvaluationError):
            evaluate(expression("x**y"), {"x": 2, "y": 1000})
        with self.assertRaises(EvaluationError):
            evaluate(expression("x*y"), {"x": 1e300, "y": 1e300})

    def test_syntax_and_resource_bounds_reject_bad_controls(self):
        invalid = [
            "open(x)", "x.real", "x[0]", "(lambda: x)()", "[x for x in y]",
            "sin(x, y)", "sin(x=x)", "x // y", "True", "'3'", "unknown + x",
            "1e10000", "x" * 4100, "sin(" * 27 + "x" + ")" * 27,
        ]
        for text in invalid:
            with self.subTest(text=text[:80]), self.assertRaises(ExpressionError):
                expression(text)

    def test_exact_polynomial_control_and_deliberate_wrong_expression(self):
        target = expression("3*x*x + 2*y")
        self.assertEqual(symbolic_recovery(expression("x**2 + (y+x*x)*2"), target).status, "confirmed")
        self.assertEqual(symbolic_recovery(expression("2*x*x + 2*y"), target).status, "different")
        self.assertEqual(symbolic_recovery(expression("0.1*x + 0.2*x"), expression("0.3*x")).status, "confirmed")
        self.assertEqual(symbolic_recovery(None, target).status, "unknown")

    def test_exact_domain_evidence_is_conservative(self):
        self.assertEqual(symbolic_recovery(expression("2/(2*x)"), expression("1/x")).status, "confirmed")
        self.assertEqual(symbolic_recovery(expression("x/x"), expression("1")).status, "unknown")
        self.assertEqual(symbolic_recovery(expression("1/(x-x)"), expression("1")).status, "unknown")
        self.assertEqual(symbolic_recovery(expression("sqrt(x)**2"), expression("x")).status, "unknown")
        self.assertEqual(symbolic_recovery(expression("x**24*x"), expression("x**25")).status, "unknown")

    def test_ordered_distance_abstracts_constants_and_normalizes_only_declared_operations(self):
        self.assertEqual(ast_complexity(expression("x+2*y")), 5)
        self.assertEqual(tree_edit_distance(expression("x+y*2"), expression("y*7+x")), 0)
        self.assertEqual(tree_edit_distance(expression("2-x"), expression("x+2")), 1)
        self.assertEqual(tree_edit_distance(expression("x-2"), expression("x+2")), 3)
        self.assertEqual(tree_edit_distance(expression("x-y"), expression("y-x")), 2)
        self.assertEqual(tree_edit_distance(expression("sin(x+y)"), expression("x+y")), 1)
        self.assertEqual(tree_edit_distance(expression("x"), expression("x+y")), 2)


class PrecisionControls(unittest.TestCase):
    def test_pointwise_perfect_is_required_for_all_points(self):
        result = score_predictions([0, 100, 100, 50], [0, 101, 110, 45])
        self.assertEqual(result.pointwise_acc, {0.01: 0.5, 0.1: 1.0})
        self.assertEqual(result.all_points_acc, {0.01: 0, 0.1: 1})
        self.assertAlmostEqual(result.nmse, 126 / 6875)
        self.assertIsNone(result.nmse_undefined)

    def test_near_zero_is_not_exact_and_bad_rows_stay_in_denominator(self):
        result = score_predictions([0, -100, 10], [1e-20, -110, None])
        self.assertEqual((result.predicted, result.total), (2, 3))
        self.assertEqual(result.pointwise_acc, {0.01: 0, 0.1: 1 / 3})
        self.assertEqual(result.all_points_acc, {0.01: 0, 0.1: 0})
        self.assertIsNone(result.nmse)
        self.assertEqual(result.nmse_undefined, "invalid_prediction")

    def test_undefined_scores_are_not_zero(self):
        self.assertEqual(score_predictions([2, 2], [2, 2]).nmse_undefined, "constant_target")
        empty = score_predictions([], [])
        self.assertEqual(empty.nmse_undefined, "empty_split")
        self.assertIsNone(empty.pointwise_acc[0.1])
        self.assertIsNone(empty.all_points_acc[0.1])
        with self.assertRaises(ValueError):
            score_predictions([1], [1, 2])
        with self.assertRaises(ValueError):
            score_predictions([float("nan")], [0])


class MaskingControls(unittest.TestCase):
    def test_disclosure_allowlists_and_stable_column_order(self):
        features = {"sensitive_mass": [1, 2], "sensitive_speed": [3, 4]}
        units = {"sensitive_mass": "kg", "sensitive_speed": "m/s", "unused": "secret unit"}
        context = "private variable narrative"
        rich = make_trial("A", features, units=units, context=context)
        unit_only = make_trial("B", features, units=units, context=context)
        blind = make_trial("C", features, units=units, context=context)
        self.assertEqual(rich.as_payload()["context"], context)
        self.assertEqual(rich.variable_names, tuple(features))
        self.assertEqual(unit_only.as_payload(), {
            "features": {"x0": [1, 2], "x1": [3, 4]},
            "units": {"x0": "kg", "x1": "m/s"},
        })
        self.assertEqual(blind.as_payload(), {"features": {"x0": [1, 2], "x1": [3, 4]}})
        serial = json.dumps(blind.as_payload())
        for secret in ("sensitive_mass", "sensitive_speed", "kg", "m/s", "private", "secret"):
            self.assertNotIn(secret, serial)
        self.assertNotIn("sensitive_mass", repr(blind))
        self.assertEqual(blind.variable_map, (("sensitive_mass", "x0"), ("sensitive_speed", "x1")))
        blind.as_payload()["features"]["x0"][0] = 99
        self.assertEqual(blind.as_payload()["features"]["x0"], [1, 2])

    def test_invalid_columns_are_rejected(self):
        for invalid in ({}, {"x": []}, {"x": [1], "y": [1, 2]}, {"x": [float("inf")]}, {"x": ["3"]}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                make_trial("C", invalid)


class SummaryControls(unittest.TestCase):
    def test_validation_only_selection_cannot_peek_at_test(self):
        rows = [SeedScore(7, .3, .01), SeedScore(5, .2, None), SeedScore(9, .1, .9)]
        summary = summarize_seeds(rows, lower_is_better=True, k=2)
        self.assertEqual(summary.selected_seed, 5)
        self.assertIsNone(summary.selected_test)
        self.assertEqual((summary.scheduled, summary.available_test, summary.available_validation_in_k), (3, 2, 2))
        self.assertAlmostEqual(summary.median_test, .455)
        self.assertEqual(summarize_seeds(rows, lower_is_better=False, k=2).selected_seed, 7)

    def test_pair_denominators_and_anytime_carry(self):
        left = {"p": .4, "q": None, "r": .5}
        right = {"p": .2, "q": .9, "r": .3}
        interval = paired_bootstrap_interval(left, right, draws=40, random_seed=7)
        self.assertEqual((interval.scheduled, interval.available, interval.draws), (3, 2, 40))
        self.assertAlmostEqual(interval.lower, .2)
        self.assertEqual(interval, paired_bootstrap_interval(left, right, draws=40, random_seed=7))
        self.assertIsNone(paired_bootstrap_interval({"p": .2}, {"p": .1}).lower)
        with self.assertRaises(ValueError):
            paired_bootstrap_interval({"p": .2}, {"q": .1})
        trace = [(2, None), (3, .5), (4, .7), (6, .3)]
        self.assertEqual(
            anytime_incumbent(trace, [0, 2, 3, 4, 6, 7], lower_is_better=True),
            (None, None, .5, .5, .3, .3),
        )
        with self.assertRaises(ValueError):
            anytime_incumbent(trace, [3, 2], lower_is_better=True)


if __name__ == "__main__":
    unittest.main()
