"""Header -> field detection for user-connected Google Sheets.

Pulled out of app.py so this pure logic (stdlib-only) can be unit-tested and
validated by create_sheet_templates.py without importing the whole Flask app
and its heavier dependencies (cv2, stripe, psycopg2, ...).
"""

import re as _re

# Keyword map: field -> (exact_words, substring_words)
# exact_words  — must match the full header word-for-word (e.g. "set" won't match "asset")
# substring_kw — safe substrings that are unambiguous regardless of surrounding text
FIELD_KEYWORDS = {
    "card":     (["card", "description", "listing", "title", "full name", "full card"],
                 ["card desc", "card title"]),
    "name":     (["name", "player", "athlete", "player name"],
                 ["player"]),
    "year":     (["year", "yr", "season"],
                 ["year"]),
    "brand":    (["brand", "manufacturer", "company", "make"],
                 ["brand", "manuf"]),
    "set":      (["set", "set name", "product", "series", "product name"],
                 ["set name", "product"]),
    "parallel": (["parallel", "variant", "variation", "color", "finish", "refractor"],
                 ["parallel", "variant"]),
    "serial":   (["serial", "print run", "numbered", "serial #", "serial number", "#/", "print"],
                 ["serial", "print run", "numbered"]),
    "grade":    (["grade", "condition", "psa", "bgs", "sgc", "cgc", "slab", "graded"],
                 ["grade", "psa", "bgs", "sgc"]),
    "cert":     (["cert", "cert #", "cert number", "certification", "slab #", "cert no"],
                 ["cert#", "certno"]),
    "sport":    (["sport", "league", "category"],
                 ["sport"]),
    "team":     (["team", "franchise"],
                 ["team"]),
    # NOTE: no bare "#" here — it's too ambiguous and used to false-match any
    # header with a standalone "#", e.g. "Cert #" (a card_number match would
    # silently blank out that column since scans rarely populate card_number).
    "card_number": (["card #", "card number", "card no"],
                    ["card#", "cardno"]),
    "value":    (["value", "ebay avg", "market value", "est value", "worth", "ebay value", "current value"],
                 ["ebay", "market val", "est. val"]),
    "paid":     (["paid", "cost", "bought for", "purchase price", "buy price", "my cost"],
                 ["paid", "cost"]),
    "notes":    (["notes", "note", "memo", "comments", "comment"],
                 ["notes"]),
    "tracking": (["tracking", "tracking #", "ship", "shipment"],
                 ["tracking"]),
    "date":     (["date", "date acquired", "date added", "date scanned", "scan date"],
                 ["date"]),
}


def detect_column_mapping(headers):
    """Map field names to column indices based on header keywords.
    Uses word-boundary matching so 'set' won't match 'asset' or 'reset'.

    Runs in three passes, most-specific match first (exact whole-header ->
    word-boundary -> loose substring), and a column is claimed by at most
    one field. Without this, a single pass in dict order lets a general
    keyword steal a column a more specific field should own -- e.g. "Card #"
    word-boundary-matches the bare "card" keyword before "card_number"'s
    exact phrase ever gets checked, so both fields point at the same column,
    build_row() silently drops one of them, and a genuinely distinct real
    column (e.g. "Listing Title") is left completely unmapped because its
    rightful field slot was already taken.
    """
    mapping = {}
    claimed_cols = set()

    def assign_pass(matches_fn):
        for col_idx, header in enumerate(headers):
            if col_idx in claimed_cols:
                continue
            h = (header or "").lower().strip()
            for field, (exact_words, substring_kw) in FIELD_KEYWORDS.items():
                if field in mapping:
                    continue
                if matches_fn(h, exact_words, substring_kw):
                    mapping[field] = col_idx
                    claimed_cols.add(col_idx)
                    break

    # Pass 1: the header IS one of a field's exact phrases, word for word —
    # the least ambiguous signal, so it wins the column outright.
    assign_pass(lambda h, exact_words, substring_kw: h in exact_words)

    # Pass 2: a field's exact phrase appears in the header as a whole word.
    assign_pass(lambda h, exact_words, substring_kw: any(
        _re.search(r'(?<![a-z])' + _re.escape(kw) + r'(?![a-z])', h) for kw in exact_words
    ))

    # Pass 3: loose substring match — only for columns still unclaimed.
    assign_pass(lambda h, exact_words, substring_kw: any(kw in h for kw in substring_kw))

    return mapping
