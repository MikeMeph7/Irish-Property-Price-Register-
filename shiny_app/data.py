import json
import pathlib
import pandas as pd

ROOT      = pathlib.Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "cleaned" / "ppr_enriched.parquet"
GEO_PATH  = pathlib.Path(__file__).resolve().parent / "ireland_counties_26.geojson"

if not DATA_PATH.exists():
    raise FileNotFoundError(
        f"Enriched data not found at {DATA_PATH}\n"
        "Run scripts/clean_ppr.py then scripts/enrich_towns.py first."
    )
if not GEO_PATH.exists():
    raise FileNotFoundError(
        f"GeoJSON not found at {GEO_PATH}\n"
        "Ensure ireland_counties_26.geojson is in the shiny_app/ directory."
    )

df = pd.read_parquet(DATA_PATH)

with open(GEO_PATH, encoding="utf-8") as f:
    geojson = json.load(f)

YEARS        = sorted(df["year"].dropna().unique().astype(int).tolist())
PRICE_BINS   = [0, 150_000, 250_000, 400_000, 600_000, float("inf")]
PRICE_LABELS = ["<€150k", "€150k–€250k", "€250k–€400k", "€400k–€600k", ">€600k"]

import plotly.express as px

ALL_COUNTIES = sorted(df["county"].unique().tolist())

# One distinct colour per county, used for the multi-line chart and checkboxes
_palette = px.colors.qualitative.Alphabet
COUNTY_LINE_COLOURS = {
    county: _palette[i % len(_palette)]
    for i, county in enumerate(ALL_COUNTIES)
}

COUNTY_COLOURS = {
    "Carlow":    ("#CC0000", "#006400"),
    "Cavan":     ("#004B9E", "#FFFFFF"),
    "Clare":     ("#FFD700", "#003DA5"),
    "Cork":      ("#CC0000", "#FFFFFF"),
    "Donegal":   ("#FFD700", "#007A33"),
    "Dublin":    ("#87CEEB", "#003087"),
    "Galway":    ("#6B0D2A", "#FFFFFF"),
    "Kerry":     ("#007A33", "#FFD700"),
    "Kildare":   ("#FFFFFF", "#111111"),
    "Kilkenny":  ("#111111", "#FFB300"),
    "Laois":     ("#003DA5", "#FFFFFF"),
    "Leitrim":   ("#007A33", "#FFD700"),
    "Limerick":  ("#007A33", "#FFFFFF"),
    "Longford":  ("#003DA5", "#FFD700"),
    "Louth":     ("#CC0000", "#FFFFFF"),
    "Mayo":      ("#007A33", "#CC0000"),
    "Meath":     ("#007A33", "#FFD700"),
    "Monaghan":  ("#FFFFFF", "#003DA5"),
    "Offaly":    ("#007A33", "#FFD700"),
    "Roscommon": ("#FFD700", "#003DA5"),
    "Sligo":     ("#111111", "#FFFFFF"),
    "Tipperary": ("#003DA5", "#FFD700"),
    "Waterford": ("#FFFFFF", "#003DA5"),
    "Westmeath": ("#6B0D2A", "#FFFFFF"),
    "Wexford":   ("#6600CC", "#FFD700"),
    "Wicklow":   ("#003DA5", "#FFD700"),
}
