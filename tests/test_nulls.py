import json, os, unittest
from vs import path, families, judge
from vs.families import nulls

HAVE_DATA = os.path.exists(path("data", "raw", "ZL3b-n.txt"))


class NullsFamilyTest(unittest.TestCase):
    def test_declared_null_word_decodes_to_nothing(self):
        key = {"map": {"o": "a", "d": "b", "y": "c", "q": "x", "f": "z"}, "null_words": ["qf"], "null_glyphs": []}
        seg = judge.seg_fn("eva-basic")
        self.assertEqual(nulls.decode_word("qf", key, seg), "")
        self.assertEqual(nulls.decode_word("ody", key, seg), "abc")

    def test_declared_null_glyph_is_dropped_inside_a_word(self):
        key = {"map": {"o": "a", "d": "b", "y": "c"}, "null_words": [], "null_glyphs": ["q"]}
        seg = judge.seg_fn("eva-basic")
        self.assertEqual(nulls.decode_word("oqdy", key, seg), "abc")
        self.assertEqual(nulls.decode_word("qq", key, seg), "")

    def test_key_units_skips_null_glyphs(self):
        seg = judge.seg_fn("eva-basic")
        cut = judge.key_units({"family": "nulls", "key": {"map": {"o": "a"}, "null_glyphs": ["q"]}}, seg)
        self.assertEqual("".join(cut("oqo")), "oo")

    def test_registered_everywhere_a_family_must_be(self):
        self.assertIn("nulls", families.FAMILIES)
        self.assertIs(families.load("nulls"), nulls)
        from vs import season, search, search_nulls
        self.assertIn("nulls", season.FAMILIES)
        self.assertEqual(season.CONTROL_FOR["nulls"], "nulls")
        self.assertIn("nulls", season.GRID_FAMILIES)
        self.assertEqual(search.cell_budget("latin", "nulls"), {**search.BUDGET, **search_nulls.SETTINGS})


@unittest.skipUnless(HAVE_DATA, "run python3 -m vs fetch first")
class NullsControlTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tr, cls.ev, cls.true = controls_make()

    def test_control_carries_10_to_30_percent_filler(self):
        words = [w for p in self.tr + self.ev for ln in p.lines for w in ln.words]
        share = sum(w in set(self.true["key"]["null_words"]) for w in words) / len(words)
        self.assertGreaterEqual(share, 0.10)
        self.assertLessEqual(share, 0.30)

    def test_true_key_passes_a_b_kill(self):
        r = judge.evaluate(self.true, self.tr, self.ev, "control")
        self.assertTrue(r["a_compresses"]["pass"])
        self.assertTrue(r["b_reads"]["pass"])
        self.assertTrue(r["kill_tests"]["pass"])
        self.assertEqual(r["failed"], ["c_pictures"])

    def test_search_cracks_the_control_at_2_percent_noise(self):
        import time
        from vs import search
        t0 = time.time()
        sub = search.search_cell("latin", "nulls", self.tr, tag="test")
        print(f"\nnulls search on the test control: {time.time() - t0:.1f}s, "
              f"null_words={sub['key']['null_words']}", flush=True)
        r = judge.evaluate(sub, self.tr, self.ev, "control")
        self.assertTrue(r["a_compresses"]["pass"], json.dumps(r["a_compresses"], default=str)[:400])
        self.assertTrue(r["b_reads"]["pass"])
        self.assertTrue(r["kill_tests"]["pass"])


def controls_make():
    from vs import controls
    return controls.make("latin", "nulls", words_per_line=6, lines_per_page=6, noise=0.02)
