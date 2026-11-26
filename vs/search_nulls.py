"""Search a substitution padded with null words: find the filler and the alphabet together.

A text with 10-30% filler is harder for a substitution search than the same text without it:
the filler glyphs dilute the letter statistics, and the filler words add frequent types that
no reading of the language explains. The two unknowns depend on each other -- the filler
cannot be named before the text reads, and the text does not read while the filler is counted
as text -- so the search alternates. It fits an alphabet, treats the frequent short words
whose reading is the least like the language as filler, drops them from the statistics, refits,
and keeps the hypothesis with the best mean reference likelihood per counted trigram after
paying for the declared inventory.

The search assumes filler is short (null_max_glyphs): a period null is a single filler symbol
or a short filler word, and it is the short types that hide among the language's own frequent
short words.
"""
from collections import Counter
from . import ivtff, lm
from .search import climb

SETTINGS = {"null_candidates": 12, "null_set_sizes": (2, 4, 6, 8, 10, 12), "null_max_glyphs": 3,
            "null_rounds": 2, "null_screen_restarts": 1, "null_screen_iterations": 1500,
            "null_bits_per_entry": 12}
CHECKED = ("null_candidates", "null_max_glyphs", "null_rounds", "null_screen_restarts",
           "null_screen_iterations", "null_bits_per_entry")


def _trigrams(pages, segf, skip):
    """Unit trigrams over the lines with the declared filler left out: once a null is not read,
    the words on either side of it stand together, so they pair here too."""
    c = Counter()
    for p in pages:
        for ln in p.lines:
            s = [lm.WB]
            for w in ln.words:
                if w in skip:
                    continue
                s += segf(w) + [lm.WB]
            for x, y, z in zip(s, s[1:], s[2:]):
                c[x, y, z] += 1
    return c


def _mean_logp(tri, table, m):
    """Reference log-likelihood per counted trigram, so hypotheses that drop different numbers
    of words are compared on the same scale."""
    scored = {**m, lm.WB: lm.WB}
    total = sum(tri.values())
    if not total:
        return -float("inf")
    return sum(n * table[scored[a], scored[b], scored[c]] for (a, b, c), n in tri.items()) / total


def _reading_logp(table, m, units):
    """How much like the language one word reads under m, per glyph. A word no reading of m
    covers is the strongest filler signal there is."""
    got = [m[g] for g in units if g in m]
    if not got:
        return -1e9
    padded = [lm.WB, lm.WB, *got, lm.WB]
    return sum(table[a, b, c] for a, b, c in zip(padded, padded[1:], padded[2:])) / len(got)


def search_nulls(lang, pages, budget, tag, table, letters):
    if not all(isinstance(budget.get(k), int) and budget[k] > 0 for k in CHECKED):
        raise ValueError("nulls searches need positive null_candidates, null_max_glyphs, "
                         "null_rounds, null_screen_restarts, null_screen_iterations and "
                         "null_bits_per_entry")
    segf = lambda w: ivtff.segment(w, "eva-basic")
    screen = {**budget, "restarts": budget["null_screen_restarts"],
              "iterations": budget["null_screen_iterations"]}
    counts = Counter(w for p in pages for ln in p.lines for w in ln.words if not ivtff.uncertain(w))
    pool = sorted((w for w in counts if 0 < len(segf(w)) <= budget["null_max_glyphs"]),
                  key=lambda w: (-counts[w], w))[:budget["null_candidates"]]

    tri = _trigrams(pages, segf, set())
    m, _ = climb(tri, table, letters, f"{budget['seed']}/{lang}/nulls/{tag}/0", screen)
    best = (_mean_logp(tri, table, m), set(), m)
    for rnd in range(1, budget["null_rounds"] + 1):
        ranked = sorted(pool, key=lambda w: _reading_logp(table, best[2], segf(w)))
        for size in budget["null_set_sizes"]:
            if not 0 < size <= len(pool):
                continue
            skip = set(ranked[:size])
            tri = _trigrams(pages, segf, skip)
            cand, _ = climb(tri, table, letters, f"{budget['seed']}/{lang}/nulls/{tag}/{rnd}.{size}",
                            screen, init=best[2])
            total = sum(tri.values()) or 1
            score = _mean_logp(tri, table, cand) - size * budget["null_bits_per_entry"] / total
            if score > best[0] + 1e-12:
                best = (score, skip, cand)
        if not best[1]:
            break

    tri = _trigrams(pages, segf, best[1])
    m, _ = climb(tri, table, letters, f"{budget['seed']}/{lang}/nulls/{tag}/final", budget, init=best[2])
    return {"id": f"grid-{lang}-nulls-{tag}", "family": "nulls", "segmentation": "eva-basic",
            "target": {"language": lang, "period": "grid search"},
            "key": {"map": m, "null_words": sorted(best[1]), "null_glyphs": []},
            "search": {"budget": dict(budget)}}
