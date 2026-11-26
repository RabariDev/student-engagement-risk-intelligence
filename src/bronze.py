"""
Bronze layer -- The Dropout Signal
==================================
Ingests the raw UCI dropout CSV as-is (only column-name normalization,
no business logic) into a Bronze Delta table, and documents the schema.

Run: python -m src.bronze
"""
from datetime import datetime, timezone

import pandas as pd
from deltalake import write_deltalake

from src import config
from src.column_dictionary import COLUMN_DOCS
from src.utils import to_snake_case


def load_raw() -> pd.DataFrame:
    df = pd.read_csv(config.RAW_CSV, sep=";", encoding="utf-8-sig")
    df.columns = [to_snake_case(c) for c in df.columns]
    return df


def ingest_bronze() -> pd.DataFrame:
    df = load_raw()

    unknown = [c for c in df.columns if c not in COLUMN_DOCS]
    if unknown:
        raise ValueError(f"Undocumented columns found in raw source: {unknown}")

    # Bronze = raw fidelity + minimal ingestion metadata. No cleaning, no
    # feature engineering happens here -- that is Silver's job.
    df.insert(0, "student_id", [f"STU{i:05d}" for i in range(1, len(df) + 1)])
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    df["_source_file"] = config.RAW_CSV.name

    write_deltalake(config.BRONZE_PATH, df, mode="overwrite", schema_mode="overwrite")
    print(f"[bronze] wrote {len(df)} rows x {df.shape[1]} cols -> {config.BRONZE_PATH}")
    return df


def write_schema_doc(df: pd.DataFrame) -> None:
    lines = [
        "# Bronze Layer Schema -- `students`",
        "",
        f"Source file: `{config.RAW_CSV.name}`  ",
        f"Delta path: `{config.BRONZE_PATH}`  ",
        f"Row count: {len(df)}  ",
        f"Column count: {df.shape[1]}  ",
        "",
        "Bronze preserves raw fidelity: only column names are normalized to "
        "snake_case and two ingestion-metadata columns are appended. No "
        "values are cleaned, cast, or dropped at this layer.",
        "",
        "| Column | Dtype | Nulls | Description |",
        "|---|---|---|---|",
    ]
    meta_docs = {
        "student_id": "Synthetic stable identifier assigned at ingestion (row order). Primary key for all downstream layers.",
        "_ingested_at": "UTC ingestion timestamp (pipeline metadata).",
        "_source_file": "Name of the source CSV this row was ingested from (pipeline metadata).",
    }
    docs = {**COLUMN_DOCS, **meta_docs}
    for col in df.columns:
        dtype = str(df[col].dtype)
        nulls = int(df[col].isnull().sum())
        desc = docs.get(col, "").replace("|", "\\|")
        lines.append(f"| `{col}` | {dtype} | {nulls} | {desc} |")

    out_path = config.REPORTS_DIR / "schema.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    print(f"[bronze] schema doc -> {out_path}")


def main():
    df = ingest_bronze()
    write_schema_doc(df)


if __name__ == "__main__":
    main()
