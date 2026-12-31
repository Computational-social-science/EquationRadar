import unittest
from scripts.verify_channel_transfer import check_comparison, check_summary


class TestChannelArithmetic(unittest.TestCase):
    def test_mislabeled_win(self):
        labels = [[chr(65+i)] for i in range(7)]
        values = {k: 1 if k != "A" else -2 for k, in labels}
        report = dict(complete=True, positive=6, negative=1, ties=0, n_scheduled=7, n_supported=7,
                      p=8/128, median=1, groups=[dict(meetings=[k], supported={k:v}, mean=v)
                                                for k,v in values.items()])
        check_summary(report, labels, values)
        report["p"] = 1/128
        with self.assertRaises(ValueError):
            check_summary(report, labels, values)

    def test_unmarked_rotation_cannot_yield_a_test(self):
        values = {i: 1 for i in range(7)}
        values[7] = None
        groups = [[i] for i in range(7)]
        groups[-1].append(7)
        report = dict(complete=False, positive=7, negative=0, ties=0, n_scheduled=8, n_supported=7,
                      p=None, median=1, groups=[dict(meetings=g, supported={g[0]:1}, mean=1)
                                                for g in groups])
        check_summary(report, groups, values)
        report["p"] = 1/128
        with self.assertRaises(ValueError):
            check_summary(report, groups, values)

    def test_pooled_instead_of_paired(self):
        rows = [dict(rotation=i, flagged=dict(matches=n, expected=1, n=100),
                     unflagged=dict(matches=1, expected=1, n=100), D=100*(n-1))
                for i,n in enumerate((6,1,7))]
        case = dict(channel_map=dict(A=0,B=1,C=3), eligible_pairs=200,
                    raw=dict(assignments=rows, A=200, W=-100))
        check_comparison(case, "raw")
        case["raw"]["W"] = 200
        with self.assertRaises(ValueError):
            check_comparison(case, "raw")
