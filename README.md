# Irish Property Price Register — Data Pipeline & Interactive Dashboard

An end-to-end data project using real Irish residential property transaction data. Covers data cleaning, enrichment, analysis, and an interactive multi-page dashboard.

---

## Project Structure

```
scripts/
    extract_towns.py        — parses external HTML to build a town/county reference CSV
    clean_ppr.py            — cleans raw PPR CSV and writes ppr_cleaned.parquet
    enrich_towns.py         — adds a town column via address matching, writes ppr_enriched.parquet

data/
    raw/                    — original source files (immutable)
    cleaned/                — parquet and CSV outputs from the pipeline

outputs/
    unmatched_addresses.csv — addresses that could not be assigned a town (for review)

shiny_app/
    data.py                 — data loading, constants, colour maps
    charts.py               — plotly figure functions (no Shiny dependency)
    app.py                  — UI layout and server logic
    ireland_counties_26.geojson — 26-county boundary file for the choropleth map

requirements.txt            — pinned dependency versions
PORTFOLIO.md                — full project write-up for RPL submission
```

---

## How to Run

**1. Install dependencies**
```bash
pip install -r requirements.txt
```

**2. Run the pipeline** (only needed once, or when source data changes)
```bash
python scripts/extract_towns.py
python scripts/clean_ppr.py
python scripts/enrich_towns.py
```

**3. Launch the dashboard**
```bash
shiny run shiny_app/app.py
```

---

## Data Source

The [Irish Property Price Register](https://www.propertypriceregister.ie) is published by the Revenue Commissioners and contains every residential property sale registered in Ireland since 2010. The raw CSV is provided with no data dictionary and requires significant cleaning before use.

---

## Pipeline Summary

| Step | Script | Output |
|---|---|---|
| Extract towns | `extract_towns.py` | `data/cleaned/towns.csv` |
| Clean PPR | `clean_ppr.py` | `data/cleaned/ppr_cleaned.parquet` |
| Enrich with towns | `enrich_towns.py` | `data/cleaned/ppr_enriched.parquet` |

Town matching achieves a **77.5% overall match rate**. Dublin is matched using postal districts (Dublin 1–18) rather than town names, which reflects how Dublin addresses are structured.

---

## Dashboard Pages

| Page | Description |
|---|---|
| Overview | Choropleth map coloured by average price. Click a county to drill into town-level data and a county price trend. |
| Market Trends | National year-on-year price change, new vs second-hand comparison, county × year heatmap. |
| County Comparison | County ranking by price or sales volume, price band breakdown, interactive multi-line price chart. |
| Property Analysis | New vs second-hand split, average price by property size, size category trends over time. |
| Market Explorer | Sortable, filterable table of county-level aggregates by year. |

---

## Assumptions and Limitations

- Town matching is lexical — addresses with no identifiable town name remain unmatched (22.5% of records)
- Not-full-market-price transactions (family transfers, repossessions) are included and may not reflect open market values
- New build prices in the dataset may be VAT-exclusive (13.5% VAT not included), understating the true purchase price
- The dataset reflects the PPR file at time of download and is not automatically updated

---

## Full Write-Up

See [PORTFOLIO.md](PORTFOLIO.md) for a detailed account of every design decision, technical challenge, and analytical finding.
