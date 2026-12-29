"""Run with: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gamma_levels as gl  # noqa: E402


def opt(expiry, side, strike, oi, volume=0, delta=0.0, iv=0.2):
    return {"option": f"SPX{expiry}{side}{int(strike * 1000):08d}", "open_interest": oi,
            "volume": volume, "delta": delta, "iv": iv}


def chain(*options, spot=100.0):
    return {"timestamp": "2026-12-29 15:00:00",
            "data": {"symbol": "^SPX", "current_price": spot,
                     "last_trade_time": "2026-12-28T16:00:00", "options": list(options)}}


class Levels(unittest.TestCase):
    def test_black_scholes_gamma_matches_reference(self):
        # S=K=100, 1y, 20% vol, r=0: d1=0.1, gamma = pdf(0.1) / 20
        self.assertAlmostEqual(gl.gamma(100, 100, 1, 0.2), 0.0198476, places=6)

    def test_walls_flip_and_sign(self):
        c = chain(opt("270108", "C", 105, 1000), opt("270108", "C", 110, 10),
                  opt("270108", "P", 95, 1000), opt("270108", "P", 90, 10))
        lv = gl.levels(c, gl.saved_time(c))
        self.assertEqual((lv["call_wall"], lv["put_wall"]), (105, 95))
        self.assertAlmostEqual(lv["flip"], 100, delta=0.5)  # symmetric book flips near the middle

    def test_put_heavy_book_is_negative_and_flips_above_spot(self):
        c = chain(opt("270108", "C", 105, 500), opt("270108", "P", 97, 2000))
        lv = gl.levels(c, 0)
        self.assertLess(lv["gex_bn"], 0)
        self.assertGreater(lv["flip"], 100)

    def test_no_flip_when_one_sided(self):
        self.assertIsNone(gl.levels(chain(opt("270108", "C", 105, 500)), 0)["flip"])

    def test_flow_is_delta_weighted(self):
        c = chain(opt("270108", "C", 105, 1, 300, 0.5), opt("270108", "P", 95, 1, 100, -0.5))
        self.assertAlmostEqual(gl.levels(c, 0)["flow"], 0.5)

    def test_expired_and_far_contracts_are_ignored(self):
        c = chain(opt("261224", "C", 101, 9e6), opt("280121", "C", 102, 9e6), opt("270108", "C", 105, 1))
        self.assertEqual(gl.levels(c, 0)["call_wall"], 105)

    def test_levels_are_stamped_with_download_time_not_quote_time(self):
        c = chain(opt("270108", "C", 105, 1))
        lv = gl.levels(c, gl.saved_time(c))
        self.assertGreater(lv["time"], lv["quote_time"])


class Paste(unittest.TestCase):
    def test_encoding_has_the_ten_fields_pine_expects(self):
        c = chain(opt("270108", "C", 105, 500))
        fields = gl.encode("SPX", gl.levels(c, gl.saved_time(c))).split(",")
        self.assertEqual(len(fields), 10)
        self.assertEqual(fields[3], "na")

    def test_merge_sorts_and_drops_repeats(self):
        self.assertEqual(gl.merge(["A,2,x", "A,1,x"], ["A,2,y", "B,2,z"]), ["A,1,x", "A,2,x", "B,2,z"])

    def test_paste_keeps_newest_within_limit(self):
        text = gl.paste_text([f"A,{i}," + "x" * 90 for i in range(1000)])
        self.assertLessEqual(len(text), 40960)
        self.assertIn("A,999,", text)


class Pine(unittest.TestCase):
    def test_both_scripts_share_one_engine(self):
        def engine(name):
            text = (ROOT / "tradingview" / name).read_text()
            return text.split("// ===== ENGINE START")[1].split("// ===== ENGINE END")[0]
        self.assertEqual(engine("gamma_flow_technicals.pine"), engine("gamma_flow_signals.pine"))


if __name__ == "__main__":
    unittest.main()
