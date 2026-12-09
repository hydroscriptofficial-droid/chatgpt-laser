"""Normalize extracted page text without rewriting its meaning."""
from __future__ import annotations

import re
import unicodedata


def clean_text(value: str) -> str:
    value = unicodedata.normalize("NFC", value or "")
    value = value.replace("\xa0", " ").replace("\u200b", "")
    value = re.sub(r"[\t\r ]+", " ", value)
    value = re.sub(r" *\n *", "\n", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()
