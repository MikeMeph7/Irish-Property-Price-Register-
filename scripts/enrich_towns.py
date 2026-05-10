"""
enrich_towns.py
Adds a 'town' column to ppr_cleaned.parquet by matching address strings
against the towns lookup built from extract_towns.py.

Matching strategy (per row):
  1. Strip trailing county suffixes ("Co.Dublin") and Dublin postal codes
     ("Dublin 14") from the address so they don't confuse the matcher.
  2. For the row's county, run a compiled regex of all known town names
     (primary + alt names, sorted longest-first to avoid partial matches)
     against the cleaned address.
  3. Take the LAST (rightmost) match — town names almost always appear
     toward the end of Irish addresses.
  4. Normalise matched text back to the canonical primary town name.
  5. Rows with no match are left as None.

Outputs:
  data/cleaned/ppr_enriched.parquet  — full dataset with 'town' column
  outputs/unmatched_addresses.csv    — distinct unmatched addresses for review
"""

import re
import pandas as pd
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT         = Path(__file__).resolve().parent.parent
PPR_PATH     = ROOT / "data"    / "cleaned" / "ppr_cleaned.parquet"
TOWNS_PATH   = ROOT / "data"    / "cleaned" / "towns.csv"
OUT_PATH     = ROOT / "data"    / "cleaned" / "ppr_enriched.parquet"
UNMATCHED_PATH = ROOT / "outputs" / "unmatched_addresses.csv"

# ---------------------------------------------------------------------------
# Build per-county regex patterns and canonical name lookup
# ---------------------------------------------------------------------------

def build_county_lookups(towns: pd.DataFrame) -> tuple[dict, dict]:
    """
    Returns:
      county_patterns  : { county -> compiled regex }
      county_name_map  : { county -> { lowercase_name -> canonical_name } }
    """
    county_patterns = {}
    county_name_map = {}

    for county, group in towns.groupby("ppr_county"):
        name_map: dict[str, str] = {}

        for _, row in group.iterrows():
            primary = str(row["town"]).strip() if pd.notna(row["town"]) else ""
            alt     = str(row["alt_name"]).strip() if pd.notna(row["alt_name"]) else ""
            if primary:
                name_map[primary.lower()] = primary
            if alt:
                # alt name resolves to the primary canonical name
                name_map[alt.lower()] = primary

        # Sort longest-first so "Dún Laoghaire" is tried before "Laoghaire"
        names_sorted = sorted(name_map.keys(), key=len, reverse=True)

        if names_sorted:
            pattern = r"\b(" + "|".join(re.escape(n) for n in names_sorted) + r")\b"
            county_patterns[county] = re.compile(pattern, re.IGNORECASE)
            county_name_map[county] = name_map

    return county_patterns, county_name_map


# ---------------------------------------------------------------------------
# Address pre-cleaning
# ---------------------------------------------------------------------------

def clean_addresses(addresses: pd.Series) -> pd.Series:
    """Remove trailing county labels and Dublin postal codes."""
    return (
        addresses
        # Strip "Co. Cork", "Co.Dublin" etc. at end
        .str.replace(r",?\s*Co\.?\s*[\w\s]+$", "", regex=True)
        # Strip "Dublin 4", "Dublin 14" etc. at end
        .str.replace(r",?\s*Dublin\s+\d+\s*$", "", regex=True, flags=re.IGNORECASE)
        .str.strip()
    )


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def enrich_towns() -> None:
    print(f"Loading {PPR_PATH} ...")
    df = pd.read_parquet(PPR_PATH)

    print(f"Loading {TOWNS_PATH} ...")
    towns = pd.read_csv(TOWNS_PATH)

    print("Building county lookup tables ...")
    county_patterns, county_name_map = build_county_lookups(towns)

    print("Pre-cleaning addresses ...")
    addr_clean = clean_addresses(df["address"])

    print("Matching towns county by county ...")
    town_col = pd.Series([None] * len(df), index=df.index, dtype=object)

    for county, pattern in county_patterns.items():
        mask = df["county"] == county
        if not mask.any():
            continue

        name_map = county_name_map[county]

        # findall returns all matches; take the last (rightmost = most likely town)
        all_matches = addr_clean[mask].str.findall(pattern)
        last_match  = all_matches.apply(lambda hits: hits[-1] if hits else None)

        # Normalise to canonical primary name
        town_col[mask] = last_match.apply(
            lambda m: name_map.get(m.lower()) if isinstance(m, str) else None
        )

    # Dublin postal district pass — runs on original addresses, fills unmatched rows only
    # Accepts Dublin 1–18 (the valid postal districts in use)
    VALID_DISTRICTS = set(range(1, 19))
    dist_re = re.compile(r'\bDublin\s+(\d{1,2})\b', re.IGNORECASE)

    dublin_unmatched = (df["county"] == "Dublin") & town_col.isna()
    if dublin_unmatched.any():
        def extract_district(addr):
            m = dist_re.search(addr)
            if m:
                n = int(m.group(1))
                if n in VALID_DISTRICTS:
                    return f"Dublin {n}"
            return None
        town_col[dublin_unmatched] = df.loc[dublin_unmatched, "address"].apply(extract_district)

    df["town"] = town_col

    # ---------------------------------------------------------------------------
    # Stats
    # ---------------------------------------------------------------------------
    total    = len(df)
    matched  = df["town"].notna().sum()
    unmatched = total - matched

    print(f"\n--- Match summary ---")
    print(f"Total rows   : {total:>10,}")
    print(f"Matched      : {matched:>10,}  ({matched/total*100:.1f}%)")
    print(f"Unmatched    : {unmatched:>10,}  ({unmatched/total*100:.1f}%)")

    print(f"\n--- Match rate by county ---")
    county_stats = (
        df.groupby("county")["town"]
        .agg(total="size", matched=lambda s: s.notna().sum())
        .assign(unmatched=lambda x: x["total"] - x["matched"],
                pct=lambda x: (x["matched"] / x["total"] * 100).round(1))
        .sort_values("pct")
    )
    print(county_stats.to_string())

    # ---------------------------------------------------------------------------
    # Save unmatched addresses for review
    # ---------------------------------------------------------------------------
    unmatched_df = (
        df[df["town"].isna()][["address", "county"]]
        .drop_duplicates(subset="address")
        .sort_values(["county", "address"])
        .reset_index(drop=True)
    )
    UNMATCHED_PATH.parent.mkdir(parents=True, exist_ok=True)
    unmatched_df.to_csv(UNMATCHED_PATH, index=False)
    print(f"\nUnmatched addresses ({len(unmatched_df):,} distinct) saved to:")
    print(f"  {UNMATCHED_PATH}")

    # ---------------------------------------------------------------------------
    # Write enriched parquet
    # ---------------------------------------------------------------------------
    print(f"\nWriting {OUT_PATH} ...")
    df.to_parquet(OUT_PATH, index=False)
    print("Done.")


if __name__ == "__main__":
    enrich_towns()
