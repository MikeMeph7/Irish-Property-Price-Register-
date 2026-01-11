Irish Residential Property Price Analysis

A layered data cleaning, analysis, enrichment, and presentation project

Project Overview

This project analyses residential property transactions in Ireland using data from the Property Price Register.
While the dataset is structurally clean, the analytical challenge lies in semantic normalisation, market interpretation, and controlled data enrichment, rather than basic error correction.

The project is intentionally designed as a layered system, separating data, logic, storage, presentation, and documentation to ensure clarity, reproducibility, and transparency.

Project Objectives

Build a reproducible data pipeline from raw public data

Perform conservative but meaningful data cleaning

Apply semantic normalisation to improve analytical usefulness

Analyse housing market behaviour beyond simple averages

Explore optional locality-level enrichment in a controlled way

Present results clearly through interactive visualisations

Explicitly document assumptions, constraints, and limitations

Layered Architecture
Data Layer

Raw Property Price Register CSV (immutable)

Cleaned transaction datasets

Semantically normalised datasets

External reference datasets (town–county list)

Logic Layer

Cleaning rules (price, date, flags)

Semantic mapping rules (property type, market status)

Aggregation logic

Enrichment logic (town matching)

Inclusion and exclusion rules

Storage Layer

Relational database

Clean transaction tables

Aggregated analytical tables

Enriched locality tables (stored separately)

Presentation Layer

Shiny dashboards

County-level and town-level maps

Charts and filters

Exploratory and authoritative views clearly labelled

Documentation Layer

Assumptions and constraints

Methodology

Analytical decisions

Limitations

Future extensions

Assumptions

The Property Price Register data is broadly accurate as published.

County values are assumed correct and are treated as authoritative.

Dates can be reliably compared across years once parsed.

Locality (town) information is only assigned when explicitly present in address text.

Town-level analysis is exploratory and indicative, not definitive.

Constraints

Address fields are free-text and inconsistently formatted.

Not all transactions can be assigned a town.

Analysis prioritises interpretability over predictive modelling.

Infrastructure is limited to a personal computer and lightweight tools.

External reference data quality limits enrichment accuracy.

Data Cleaning Approach

Cleaning is intentionally conservative and does not add information.

Includes:

Price normalisation (removal of currency symbols and separators)

Date parsing and extraction of time components

County standardisation

Conversion of binary flags to boolean values

Semantic Normalisation

Certain fields require semantic interpretation to be analytically useful:

Property Description
Values are normalised into:

New

SecondHand
Irish-language variants are mapped, not discarded.

Market Status
Derived fields are created using:

Not Full Market Price

VAT Exclusive

Original values are always preserved.

Analysis Scope
Authoritative Analysis (No Enrichment)

County-level price trends

Average, minimum, and maximum prices

New vs second-hand comparisons

Full market vs non-full market sales

Rolling averages

Seasonal patterns

Price distributions and outliers

Exploratory Analysis (With Enrichment)

Town-level aggregation within counties

Partial coverage with explicit caveats

Data Enrichment (Town Matching)

Locality-level enrichment is performed using an external town–county reference dataset.

Rules:

County is used as a constraint before searching addresses

Towns are only assigned on explicit text matches

No inference is made when no match is found

Enrichment results are stored separately from base data

Presentation

Results are presented using interactive dashboards:

County Map (Authoritative)

Year slider

Average, minimum, and maximum prices

Town Map (Exploratory)

County selection

Town-level results for enriched subset only

Analytical Dashboards

Market structure comparisons

Temporal trends

Distribution views

Assumption-testing toggles

Limitations

Town-level analysis does not cover all transactions

Averages may obscure underlying distribution effects

Results should not be interpreted as valuation advice

External reference data may be incomplete

Future Extensions

Improved locality matching using geocoding

Integration of additional socioeconomic datasets

Predictive modelling using enriched data

Automated data updates

Reproducibility

All derived datasets and analyses are reproducible from raw data using documented logic and scripts.
Raw data remains immutable at all times.