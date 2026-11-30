#!/usr/bin/env python3
"""Transparent text checks for generic, interchangeable listing copy. Standard library only.

This is NOT an AI detector. It counts visible patterns that make copy generic:
filler phrases, low specificity, repeated phrasing, keyword stuffing and
near-duplicate copy across listings. Use the counts as evidence, not as a verdict.

    python3 slop_lint.py examples/listings/*.txt
"""
import argparse
import itertools
import pathlib
import re
from collections import Counter

FILLER = [
    "perfect gift", "for any occasion", "elevate your", "take your", "to the next level",
    "whether you're", "whether you are", "in today's", "fast-paced world", "game-changer",
    "game changer", "unleash", "step into", "timeless", "must-have", "look no further",
    "ultimate", "transform your", "stand out from the crowd", "something for everyone",
    "high-quality", "high quality", "meticulously crafted", "carefully curated",
    "attention to detail", "will surely", "is sure to", "testament to",
]
UNITS = r"(?:mm|cm|m|in|inch|inches|ft|oz|g|kg|lb|lbs|ml|l|x|×|\"|')"
MATERIALS = {
    "cotton", "linen", "wool", "silk", "ceramic", "stoneware", "porcelain", "clay", "glaze",
    "oil", "acrylic", "watercolor", "watercolour", "gouache", "ink", "graphite", "charcoal",
    "pastel", "canvas", "paper", "wood", "oak", "walnut", "brass", "silver", "enamel", "resin",
    "linocut", "screenprint", "risograph", "giclee", "etching", "woodcut", "leather", "felt",
}
STOPWORDS = set("""a an and are as at be by for from has have in is it its of on or that the
this to was were will with you your our we they their them these those can not but if so""".split())

THRESHOLDS = {"filler_hits": 3, "specifics_per_100": 1.0, "repeat_trigram_share": 0.15, "top_word_share": 0.08}


def words(text):
    return re.findall(r"[a-z0-9'’]+", text.lower())


def analyse(text):
    tokens = words(text)
    count = len(tokens)
    lowered = text.lower()
    filler_hits = sum(lowered.count(phrase) for phrase in FILLER)
    numbers = len(re.findall(r"\d+(?:[.,]\d+)?\s*" + UNITS + r"?\b", lowered))
    materials = sum(1 for t in tokens if t in MATERIALS)
    specifics = numbers + materials
    trigrams = list(zip(tokens, tokens[1:], tokens[2:]))
    repeated = sum(c for c in Counter(trigrams).values() if c > 1)
    content_words = [t for t in tokens if t not in STOPWORDS and len(t) > 2]
    top_share = Counter(content_words).most_common(1)[0][1] / len(content_words) if content_words else 0.0
    metrics = {
        "words": count,
        "filler_hits": filler_hits,
        "specifics": specifics,
        "specifics_per_100": specifics / count * 100 if count else 0.0,
        "repeat_trigram_share": repeated / len(trigrams) if trigrams else 0.0,
        "top_word_share": top_share,
    }
    flags = []
    if filler_hits >= THRESHOLDS["filler_hits"]:
        flags.append(f"{filler_hits} filler phrases")
    if count >= 40 and metrics["specifics_per_100"] < THRESHOLDS["specifics_per_100"]:
        flags.append("almost no concrete details (sizes, materials, techniques)")
    if metrics["repeat_trigram_share"] > THRESHOLDS["repeat_trigram_share"]:
        flags.append("repetitive phrasing")
    if count >= 40 and top_share > THRESHOLDS["top_word_share"]:
        flags.append("one term dominates the text (possible keyword stuffing)")
    return metrics, flags


def shingles(text, size=5):
    tokens = words(text)
    return {tuple(tokens[i:i + size]) for i in range(max(len(tokens) - size + 1, 0))}


def similarity(a, b):
    """Jaccard similarity of word 5-gram sets, from 0 (distinct) to 1 (identical)."""
    sa, sb = shingles(a), shingles(b)
    return len(sa & sb) / len(sa | sb) if sa and sb else 0.0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", nargs="+")
    parser.add_argument("--duplicate-threshold", type=float, default=0.5)
    args = parser.parse_args()

    texts = {pathlib.Path(f).name: pathlib.Path(f).read_text(encoding="utf-8") for f in args.files}
    print("Lint summary (computed by slop_lint.py; counts visible patterns, does not detect AI)")
    for name, text in texts.items():
        m, flags = analyse(text)
        print(f"- {name}: {m['words']} words, {m['filler_hits']} filler phrases, "
              f"{m['specifics']} concrete details ({m['specifics_per_100']:.1f} per 100 words), "
              f"repeat share {m['repeat_trigram_share']:.0%}, top term {m['top_word_share']:.0%}")
        print(f"  flags: {'; '.join(flags) if flags else 'none'}")
    for (a, ta), (b, tb) in itertools.combinations(texts.items(), 2):
        s = similarity(ta, tb)
        if s >= args.duplicate_threshold:
            print(f"- Near-duplicate copy: {a} and {b} (similarity {s:.0%})")


if __name__ == "__main__":
    main()
