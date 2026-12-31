"""Exercise the acoustic training and unlabelled prediction interfaces."""

from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from scripts import acoustic_fit as fit


class AcousticFit(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def csv(self, content):
        path = self.root / "data.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_no_targets_in_prediction(self):
        path = self.csv("d,t,f,y\n0,0.15,0.002,0.1\n")
        with self.assertRaisesRegex(ValueError, "ordered CSV columns"):
            fit.read_columns(path, False)

    def test_nonfinite_and_domain(self):
        for bad in ("0,inf,0", "4,0.5,0", "0,-0.1,0", "0,0.1,1.5", "0,0.1,0,0"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fit.read_columns(self.csv("d,t,f\n"+bad+"\n"), False)

    def test_training_schedule(self):
        path = self.csv("d,t,f,y\n0,0.2,0.3,0.1\n1,0.4,0.01,0.2\n")
        mock = {"status": "ok", "elapsed_s": 1, "formula": "x0"}
        with patch.object(fit.route_solvers, "run_fit", return_value=mock) as call:
            ledger = fit.fit(path, 10)
        self.assertEqual(len(ledger["records"]), 11)
        self.assertEqual(call.call_count, 10)
        self.assertEqual(call.call_args.args[1], {"x0": [0, 1], "x1": [.2, .4], "x2": [.3, .01]})
        self.assertEqual(call.call_args.args[3:], (301213, 10))

    def test_prediction_order_and_failure(self):
        path = self.csv("d,t,f\n3,0.2,0.3\n0,0.4,0.01\n-1,0.5,0.02\n")
        ledger = {"feature_names": list(fit.FEATURES), "formula_aliases": list(fit.ALIASES),
                  "records": [{"method": "linear", "seed": 1, "fit": {"status": "ok", "formula": "x0+x1"}},
                              {"method": "pysr", "seed": 1, "fit": {"status": "ok", "formula": "1/x0"}},
                              {"method": "operon", "seed": 1, "fit": {"status": "timeout"}}]}
        records = fit.predict(ledger, path)["records"]
        self.assertEqual(records[0]["values"], [3.2, .4, -.5])
        self.assertEqual(records[1]["status"], "invalid_prediction")
        self.assertEqual(records[2]["status"], "timeout")

    def test_integer_epoch_adaptation(self):
        def train(path, filename, epochs, **kwargs):
            return type(epochs), epochs, kwargs

        caller = SimpleNamespace(NN_train=train)
        with patch.object(fit, "import_module", return_value=caller):
            _, runtime = fit._with_integer_epochs(object(), {})
        self.assertEqual(caller.NN_train(".", "fold", epochs=2.0, flag=True), (int, 2, {"flag": True}))
        self.assertEqual(caller.NN_train(".", "fold", 4), (int, 4, {}))
        self.assertEqual(runtime["integer_epoch_conversions"], 1)
