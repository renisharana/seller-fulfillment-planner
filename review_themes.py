"""Tag Portuguese review comments with complaint themes using keyword matching.

Keywords are matched against lower-cased text with accents removed, so
"não chegou" and "nao chegou" both match. Keyword matching is crude: check
precision on a labelled sample before trusting the counts.
"""
import unicodedata

import pandas as pd

THEMES = {
    "late_or_missing_delivery": ["atras", "nao chegou", "nao recebi", "ainda nao", "demor",
                                 "prazo", "nao foi entregue", "nao entreg"],
    "wrong_item": ["errad", "diferente", "outro produto", "veio outr", "trocad"],
    # Not plain "falt": it also matches "falta de respeito" (lack of respect).
    "incomplete_order": ["faltando", "faltou", "faltaram", "faltam", "faltante", "falta entregar",
                         "falta parte", "falta um", "incomplet", "apenas um", "so veio", "somente um"],
    "damaged_or_defective": ["quebrad", "danificad", "defeit", "avariad", "amassad",
                             "nao funciona"],
    "poor_quality": ["qualidade", "fragil", "frac", "material ruim"],
}


def normalize(text):
    """Lower-case and strip accents."""
    text = unicodedata.normalize("NFKD", str(text).lower())
    return "".join(c for c in text if not unicodedata.combining(c))


def tag_reviews(reviews, themes=THEMES):
    """Return reviews that have a comment, with one True/False column per theme."""
    df = reviews[reviews["review_comment_message"].notna()].copy()
    clean = df["review_comment_message"].map(normalize)
    for theme, keywords in themes.items():
        df[theme] = clean.map(lambda t, kw=keywords: any(k in t for k in kw))
    return df


def theme_summary(reviews, themes=THEMES, max_score=2):
    """Share of low-score (1-2 star) commented reviews that mention each theme."""
    tagged = tag_reviews(reviews, themes)
    low = tagged[tagged["review_score"] <= max_score]
    out = pd.DataFrame({"reviews": low[list(themes)].sum(),
                        "share_of_low_score": low[list(themes)].mean()})
    out.attrs["low_score_commented"] = len(low)
    return out.sort_values("reviews", ascending=False)
