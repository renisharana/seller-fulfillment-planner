"""Check complaint-theme precision against hand labels.

    python validate_themes.py sample   # write outputs/theme_sample_<theme>.csv
    python validate_themes.py score    # precision per theme from the labelled files

Label the "correct" column 1 if the comment really is about the theme, 0 if not.
"""
import sys
from pathlib import Path

import pandas as pd

import analysis as a
import review_themes as rt

OUT = Path(__file__).parent / "outputs"
SEED = 42
N = 50


def low_score_tagged(themes=rt.THEMES):
    """1-2 star commented reviews with theme flags, one row per review."""
    tagged = rt.tag_reviews(a.load_data()["reviews"], themes)
    return tagged[tagged["review_score"] <= 2].drop_duplicates("review_id")


def matched_keywords(text, keywords):
    clean = rt.normalize(text)
    return ", ".join(k for k in keywords if k in clean)


def sample():
    OUT.mkdir(exist_ok=True)
    low = low_score_tagged()
    for theme, keywords in rt.THEMES.items():
        s = low[low[theme]].sample(N, random_state=SEED)
        out = pd.DataFrame({
            "review_id": s["review_id"],
            "review_score": s["review_score"],
            "comment": s["review_comment_message"].str.replace(r"\s+", " ", regex=True),
            "matched_keywords": s["review_comment_message"].map(lambda t: matched_keywords(t, keywords)),
            "correct": "",
        })
        path = OUT / f"theme_sample_{theme}.csv"
        out.to_csv(path, index=False)
        print(f"{path}  ({low[theme].sum():,} tagged reviews, {N} sampled)")


def score():
    """Precision for every labelled sample file in outputs/ (including re-check samples)."""
    for path in sorted(OUT.glob("theme_sample_*.csv")):
        name = path.stem.removeprefix("theme_sample_")
        labels = pd.to_numeric(pd.read_csv(path)["correct"], errors="coerce")
        n = labels.notna().sum()
        if n == 0:
            print(f"{name:<32} not labelled yet")
            continue
        print(f"{name:<32} precision {labels.mean():.0%}  ({int(labels.sum())}/{n} correct)")


if __name__ == "__main__":
    {"sample": sample, "score": score}[sys.argv[1]]()
