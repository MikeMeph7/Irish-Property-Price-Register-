# Irish Property Price Register — Data Pipeline & Interactive Dashboard

**Portfolio Statement — RPL Application, Level 8 NFQ**

---

## 1. Project Overview

This project builds a complete data pipeline and interactive analytical dashboard using the Irish Property Price Register (PPR) — a publicly available national dataset of every residential property sale recorded in Ireland since 2010. The dataset contains approximately 765,000 transactions spanning addresses, sale prices, dates, county, and property descriptions across all 26 counties of the Republic.

The objective was to replicate, at a small scale, how data is handled in a professional analytics environment: from raw, inconsistent source data through to a polished, interactive product that a non-technical user can explore and draw conclusions from. Every stage involved real decisions with trade-offs, not a pre-defined set of instructions to follow.

---

## 2. Data Source and Characteristics

The PPR is published by the Revenue Commissioners and updated weekly. It is provided as a single CSV file with no versioning, no data dictionary, and no cleaning guarantees. Key characteristics that shaped the entire pipeline:

- **Price** is stored as a string with a currency symbol encoded in latin-1 (`\x80` rather than `€`), commas as thousands separators, and no numeric type
- **Dates** are formatted as `dd/mm/yyyy` — non-standard for most parsing libraries
- **Descriptions** appear in both English and Irish (Gaeilge) with no flag indicating which language was used
- **Size categories** exist in two phrasings for the same value, and additionally in Irish
- **No town column exists** — only a free-text address string and a county label

These are not textbook problems. They are the kind of inconsistencies encountered in real administrative data that was never intended to be machine-readable.

---

## 3. Data Cleaning — Decisions and Rationale

### Price
Currency symbols were stripped using a byte-level replacement (`\x80`) rather than a Unicode replacement (`€`). This distinction matters: the file is latin-1 encoded, not UTF-8, and using the wrong encoding silently corrupts data rather than raising an error. Prices were cast to float, rounded, then stored as 64-bit integers — whole euros are sufficient precision for property price analysis and reduce file size.

### Dates
Python's `pd.to_datetime` with `format="%d/%m/%Y"` was used with `errors="coerce"` to convert unparseable rows to null rather than crashing. Year and month were extracted as separate integer columns to enable efficient filtering and grouping. The original date string column was dropped.

### Boolean fields
The `not_full_market_price` and `vat_exclusive` columns contain "Yes"/"No" strings. These were mapped to Python booleans. This matters for downstream filtering — comparing a string "Yes" against a boolean condition silently fails rather than raising an error.

### Property descriptions
Irish-language rows were identified by keyword search (`str.contains("Teach")`) rather than an exact dictionary lookup. This was a deliberate choice: exact matching would fail silently if a new phrasing appeared; keyword matching is more robust to variation. "Teach Nua" (new house) was mapped to "New Dwelling house /Apartment" and "Teach" without "Nua" to "Second-Hand Dwelling house /Apartment", aligning with the English values already present in the dataset.

### Size categories
An exact replacement map handled the known English variant, followed by a keyword fallback for any remaining non-standard values (primarily Irish-language entries). Any row with no size information was labelled "Unknown" rather than dropped — dropping rows on a field that is frequently absent would have removed a large portion of the dataset without improving analytical validity.

### Storage format
Output was written to Apache Parquet rather than CSV. Parquet stores data with column-level compression and type metadata, meaning the file loads in a fraction of the time and with the correct data types without re-parsing on every load. For a 765,000-row dataset queried by a web application on every filter change, this is a meaningful performance decision.

---

## 4. Data Enrichment — Adding Town Information

The PPR contains no town column. Address strings are free-form text entered by solicitors and auctioneers with no enforced format. The task was to assign a town to each record using only the address string.

### Approach
An external dataset of Irish towns and their associated counties was used as a reference. For each county, all known town names (including alternate names and Irish-language spellings) were compiled into a regular expression pattern. Names were sorted longest-first to prevent partial matches — for example, "Dún Laoghaire" must be matched before "Laoghaire" would be attempted.

The rightmost (last) match in the cleaned address string was taken as the town, since Irish address formats typically end with the most specific location. Addresses were pre-cleaned to strip trailing county labels ("Co. Cork") and Dublin postal district codes ("Dublin 14") which would otherwise confuse the matcher.

### Dublin postal districts
Dublin presented a specific challenge: its addresses use postal districts ("Dublin 2", "Dublin 4", "Dublin 14") rather than town names, resulting in an initial match rate of only 24.6% for the county. A dedicated second pass was added that matches Dublin 1–18 as valid area identifiers after the general town-matching step. This raised Dublin's match rate to 64.2% and the national overall rate from 65.1% to 77.5%.

### Results

| Scope | Match Rate |
|---|---|
| National overall | 77.5% |
| Dublin | 64.2% |
| Rural counties (e.g. Tipperary, Monaghan) | 90–94% |

The lower Dublin rate reflects a structural difference in how Dublin addresses are formatted, not a failure of the algorithm. This is acknowledged in the dashboard — the town panel for Dublin displays postal districts rather than town names.

---

## 5. Analysis — What the Data Shows

### National price trends
Median property prices in Ireland fell sharply from 2010 through to 2012–2013, reflecting the aftermath of the 2008 financial crisis and the collapse of the Irish property market. Recovery began gradually from 2013, accelerating through 2016–2019. Prices dipped slightly in 2020 before resuming a steep upward trajectory through the dataset's most recent year.

Average prices consistently sit above median prices throughout the full period, indicating a right-skewed distribution — a small number of high-value transactions pull the mean upward. Median is therefore the more representative figure for a "typical" transaction.

### Dublin premium
Dublin's average price has consistently been the highest of all 26 counties, typically running 40–60% above the national median. This gap widened during the recovery period (2013–2019) before other counties began to close it partially from 2020 onward — likely driven by remote working making commuter counties more attractive.

### New vs second-hand
New properties command a consistent price premium over second-hand properties, and this gap has grown over time. Part of this is compositional — new developments are disproportionately built in Dublin and other high-demand areas — but even within individual counties the premium is visible, likely reflecting modern energy ratings and the VAT structure of new home pricing.

### County comparison
Wicklow, Kildare, and Meath consistently rank second to Dublin in average price, reflecting their role as commuter counties. Counties in the west and midlands (Leitrim, Longford, Roscommon) consistently show the lowest average prices and the highest proportion of sales in the sub-€150,000 band.

### Property size
Larger properties (above 125 sq metres) command a significant price premium, as expected. The "Unknown" size category — properties with no size recorded — shows average prices close to the mid-range, suggesting it is not systematically associated with either low or high value properties.

---

## 6. Dashboard Design Decisions

The dashboard was built using PyShiny — Python's port of the R Shiny reactive web framework — with Plotly for interactive visualisations.

**Five pages** were chosen to separate concerns: Overview (national snapshot and county drill-down), Market Trends (national time series), County Comparison (ranking and distribution), Property Analysis (type and size breakdown), and Market Explorer (raw sortable table).

**A global sidebar** with year range and property type filters applies across all pages. Changing a filter updates every chart across the entire dashboard simultaneously.

**The choropleth map** uses a click event bridged from JavaScript back to the Python server via `Shiny.setInputValue`. Clicking a county updates a reactive value that flows through to the town chart, the trend chart, and the stat boxes simultaneously — all without writing a single explicit callback.

**Reactivity and performance** — computed aggregations are cached using `@reactive.calc`. Changing the year slider does not recompute the county aggregation separately for each chart that depends on it; it is computed once and shared.

**Modular code structure** — the application is split across three files: `data.py` (loading and constants), `charts.py` (pure Plotly figure functions with no Shiny dependency), and `app.py` (UI layout and server logic). This separation means chart functions can be tested or reused independently of the web framework.

---

## 7. Technical Challenges Encountered

This project was not completed by following a tutorial. Every problem required independent research and iteration:

- **Encoding**: The latin-1 `\x80` euro sign caused silent data corruption until diagnosed at the byte level
- **Irish-language data**: Keyword matching was chosen over exact matching after recognising that a dictionary lookup would fail on any phrasing variation
- **GeoJSON boundary mismatch**: The raw GeoJSON contained 34 administrative areas rather than 26 PPR counties, requiring a geopandas dissolve operation to merge sub-counties
- **Plotly version compatibility**: The application broke silently when the installed Plotly version (6.7.0) generated HTML using APIs not present in the CDN version (2.27.0) that was being loaded in the browser — diagnosed by checking the CDN URL that Plotly itself uses when bundling
- **JavaScript event timing**: The map click handler failed because `Plotly.newPlot()` is asynchronous in Plotly 3.x — fixed by polling for the element's `.on()` method rather than attaching the handler immediately

---

## 8. Limitations and Honest Assessment

- **Town matching is incomplete.** 22.5% of records have no town assigned. This is largely structural (unrecognised address formats) rather than a failure of the algorithm.
- **Not-full-market-price transactions** are included in all calculations. Transfers between relatives, repossessions, and similar non-arm's-length sales may not reflect true market value.
- **VAT-exclusive prices** for new builds mean some new property prices are reported exclusive of 13.5% VAT, deflating new-build prices relative to the actual purchase price paid.
- **No geocoding at town level.** A more complete enrichment would use a geocoder to assign coordinates to each address, enabling a true town-level map rather than lexical matching.
- **The dataset is static.** It reflects the PPR file at the time of download and does not update automatically.

---

## 9. Technical Stack

| Tool | Purpose |
|---|---|
| Python 3.12 | Primary language |
| pandas 3.0.2 | Data cleaning, transformation, aggregation |
| PyArrow / Parquet | Efficient columnar storage and loading |
| geopandas 1.1.3 | GeoJSON processing and county boundary dissolve |
| PyShiny 1.6.1 | Reactive web framework |
| Plotly 6.7.0 | Interactive charts and choropleth map |
| requests 2.33.1 | External data retrieval |
| re (stdlib) | Regular expression town matching |

---

## 10. What This Project Demonstrates

This project was not completed by following a tutorial. Every problem encountered required independent research, decision-making, and iteration. It demonstrates the ability to:

- Take an ambiguous real-world dataset and make defensible, documented technical decisions
- Build a reproducible, layered data pipeline that separates concerns cleanly
- Solve a genuinely hard enrichment problem (adding town data that doesn't exist in the source) using a robust algorithmic approach
- Diagnose and fix non-obvious technical failures (encoding issues, version mismatches, async timing bugs)
- Produce an interactive analytical tool that a non-technical user can navigate and interpret
- Critically evaluate the output — acknowledging match rate gaps, VAT distortions, and market price limitations rather than presenting results uncritically
