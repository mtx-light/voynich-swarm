"""Nulls: an enciphered text padded with meaningless filler.

Period cipher writers (Trithemius, Porta, the Bellifortis) prescribe throwing nulls into a
text: symbols or whole words that carry no meaning, used to fill space and to break up
frequent letter patterns. A null key declares which glyphs and which whole words are
filler; what is left is read as an ordinary substitution.

A declared null word decodes to nothing, so it never enters the plaintext stream and its
neighbours become adjacent, exactly as the filler disappears when the text is read. A null
glyph is dropped inside a word, so a word made only of null glyphs also decodes to nothing.
"""


def units(word, key, seg):
    """The units a key reads: the word's glyphs, with the declared null glyphs dropped."""
    nulls = set(key.get("null_glyphs") or ())
    return [g for g in seg(word) if g not in nulls]


def decode_word(word, key, seg):
    if word in set(key.get("null_words") or ()):
        return ""
    return "".join(key["map"].get(g, "") for g in units(word, key, seg))
