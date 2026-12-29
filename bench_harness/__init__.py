"""Local EquationRadar benchmark metrics and leakage controls."""

from .anonymize import MaskedTrial, make_trial
from .metrics import (
    DEFAULT_TOLERANCES,
    EvaluationError,
    Expression,
    ExpressionError,
    NumericScores,
    RecoveryResult,
    ast_complexity,
    evaluate,
    evaluate_rows,
    parse_expression,
    score_predictions,
    symbolic_recovery,
    tree_edit_distance,
)
from .summary import PairedInterval, SeedScore, SeedSummary, anytime_incumbent, paired_bootstrap_interval, summarize_seeds

__all__ = [
    "DEFAULT_TOLERANCES",
    "EvaluationError",
    "Expression",
    "ExpressionError",
    "MaskedTrial",
    "NumericScores",
    "PairedInterval",
    "RecoveryResult",
    "SeedScore",
    "SeedSummary",
    "anytime_incumbent",
    "ast_complexity",
    "evaluate",
    "evaluate_rows",
    "make_trial",
    "paired_bootstrap_interval",
    "parse_expression",
    "score_predictions",
    "summarize_seeds",
    "symbolic_recovery",
    "tree_edit_distance",
]
