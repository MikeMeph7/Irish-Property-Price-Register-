"""
clean_ppr.py
Cleans the raw Irish Property Price Register CSV and writes a
structured Parquet file to data/cleaned/ppr_cleaned.parquet.

Cleaning decisions:
  - Price       : strip currency symbol/commas, cast to int (whole euros)
  - Date        : parse dd/mm/yyyy, extract year and month as int columns
  - Booleans    : "Yes"/"No" -> True/False
  - Description : Irish-language values detected by keyword, mapped to English
  - Size        : normalise Irish-language values; blank -> "Unknown"
  - Eircode     : kept as-is
  - Duplicates  : kept as-is
"""

import pandas as pd
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "PPR-ALL.csv"
OUT_PATH = ROOT / "data" / "cleaned" / "ppr_cleaned.parquet"

# ---------------------------------------------------------------------------
# Size description map (exact-match on known English/Irish variants)
# ---------------------------------------------------------------------------

SIZE_MAP = {
    # Normalise the two phrasings for the 125 sq metre upper bracket
    "greater than or equal to 125 sq metres": "greater than 125 sq metres",
}

VALID_SIZES = {
    "greater than or equal to 38 sq metres and less than 125 sq metres",
    "greater than 125 sq metres",
    "less than 38 sq metres",
}

# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def clean_ppr() -> None:
    print(f"Reading {RAW_PATH} ...")
    df = pd.read_csv(
        RAW_PATH,
        encoding="latin-1",
        dtype=str,
        low_memory=False,
    )

    # Rename columns to clean snake_case names
    df.columns = [
        "date_of_sale",
        "address",
        "county",
        "eircode",
        "price",
        "not_full_market_price",
        "vat_exclusive",
        "description",
        "size_description",
    ]

    # --- Price ---
    print("Cleaning price ...")
    df["price"] = (
        df["price"]
        .str.replace("\x80", "", regex=False)   # euro sign encoded as \x80 in latin-1
        .str.replace(",", "", regex=False)
        .str.strip()
        .astype(float)
        .round()
        .astype("int64")
    )

    # --- Date ---
    print("Parsing dates ...")
    dates = pd.to_datetime(df["date_of_sale"], format="%d/%m/%Y", errors="coerce")
    df["year"]  = dates.dt.year.astype("Int16")
    df["month"] = dates.dt.month.astype("Int8")
    df.drop(columns=["date_of_sale"], inplace=True)

    # --- Booleans ---
    print("Cleaning boolean columns ...")
    for col in ["not_full_market_price", "vat_exclusive"]:
        df[col] = df[col].str.strip().str.lower().map({"yes": True, "no": False})

    # --- Description of Property ---
    # Any row whose description contains "Teach" is an Irish-language entry.
    # "Nua" means "New"; its absence means "Second-Hand".
    print("Normalising description column ...")
    df["description"] = df["description"].str.strip()
    irish_mask = df["description"].str.contains("Teach", na=False)
    df.loc[irish_mask & df["description"].str.contains("Nua", na=False),
           "description"] = "New Dwelling house /Apartment"
    df.loc[irish_mask & ~df["description"].str.contains("Nua", na=False),
           "description"] = "Second-Hand Dwelling house /Apartment"

    # --- Size Description ---
    print("Normalising size_description column ...")
    df["size_description"] = df["size_description"].str.strip()

    # Exact-match replacements for the known English phrasing variant
    df["size_description"] = df["size_description"].replace(SIZE_MAP)

    # Any non-null value not in the valid English set is an Irish-language encoding
    # artefact — infer from whether "125" appears in the text.
    leftover = df["size_description"].notna() & ~df["size_description"].isin(VALID_SIZES)
    df.loc[leftover & df["size_description"].str.contains("125", na=False),
           "size_description"] = "greater than or equal to 38 sq metres and less than 125 sq metres"
    df.loc[leftover & ~df["size_description"].str.contains("125", na=False),
           "size_description"] = "less than 38 sq metres"

    # NaN (originally blank in CSV) -> Unknown
    df["size_description"] = df["size_description"].fillna("Unknown")

    # --- Remaining string columns ---
    print("Tidying remaining string columns ...")
    for col in ["address", "county", "eircode"]:
        df[col] = df[col].str.strip()

    # Reorder columns
    df = df[[
        "year", "month",
        "address", "county", "eircode",
        "price",
        "not_full_market_price", "vat_exclusive",
        "description", "size_description",
    ]]

    print(f"Writing {OUT_PATH} ...")
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT_PATH, index=False)

    print(f"\nDone. {len(df):,} rows written.")
    print(f"\nColumn dtypes:\n{df.dtypes}")
    print(f"\nDescription counts:\n{df['description'].value_counts()}")
    print(f"\nSize counts:\n{df['size_description'].value_counts()}")
    print(f"\nYear range: {df['year'].min()} - {df['year'].max()}")
    print(f"\nNull counts:\n{df.isnull().sum()}")


if __name__ == "__main__":
    clean_ppr()
