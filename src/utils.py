"""Small shared helpers used across pipeline stages."""
import re


def to_snake_case(col: str) -> str:
    col = col.replace("\t", "").strip()
    col = col.replace("'", "")
    col = re.sub(r"[^0-9a-zA-Z]+", "_", col)
    col = re.sub(r"_+", "_", col).strip("_")
    return col.lower()
