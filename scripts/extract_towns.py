"""
extract_towns.py
Parses the downloaded citypopulation.de HTML file for Ireland towns,
extracts town name, optional English alias, and county, then writes
data/cleaned/towns.csv with a ppr_county column normalised to match
the county labels used in the Irish Property Price Register (PPR).
"""

import csv
from html.parser import HTMLParser
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

ROOT = Path(__file__).resolve().parent.parent
HTML_PATH = ROOT / "data" / "raw" / (
    "All Towns (Ireland)_ Towns in Counties - Population Statistics, Charts and Map.html"
)
OUT_PATH = ROOT / "data" / "cleaned" / "towns.csv"

# ---------------------------------------------------------------------------
# Sub-county → PPR county mapping
# The HTML uses CSO administrative areas; the PPR uses the 26 traditional
# county names.  Dublin's four local authorities and the city/county
# designations for Cork, Galway, Limerick, and Waterford are merged here.
# ---------------------------------------------------------------------------

COUNTY_MAP = {
    "Dublin City": "Dublin",
    "South Dublin": "Dublin",
    "Fingal": "Dublin",
    "Dún Laoghaire-Rathdown": "Dublin",
    "Dún Laoghaire- Rathdown": "Dublin",
    "Dun Laoghaire-Rathdown": "Dublin",
    "Cork City": "Cork",
    "Galway City": "Galway",
    "Limerick City": "Limerick",
    "Waterford City": "Waterford",
}

# ---------------------------------------------------------------------------
# HTML parser — targets the towns table (id="ts")
# ---------------------------------------------------------------------------

class TownParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ts_found = False
        self.in_ts_tbody = False
        self.in_row = False
        self.in_rname = False
        self.in_radm = False
        self.in_name_span = False
        self.current_names: list[str] = []
        self.current_county: str = ""
        self.towns: list[tuple[list[str], str]] = []

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)

        if tag == "table" and attrs_dict.get("id") == "ts":
            self.ts_found = True
        if self.ts_found and tag == "tbody":
            self.in_ts_tbody = True
        if self.in_ts_tbody and tag == "tr":
            self.in_row = True
            self.current_names = []
            self.current_county = ""
        if self.in_row and tag == "td":
            cls = attrs_dict.get("class", "")
            if "rname" in cls:
                self.in_rname = True
            if "radm" in cls and "rarea" in cls:
                self.in_radm = True
        if self.in_rname and tag == "span" and attrs_dict.get("itemprop") == "name":
            self.in_name_span = True

    def handle_endtag(self, tag):
        if tag == "span" and self.in_name_span:
            self.in_name_span = False
        if tag == "td":
            self.in_rname = False
            self.in_radm = False
        if tag == "tr" and self.in_row:
            self.in_row = False
            if self.current_names and self.current_county:
                self.towns.append((self.current_names, self.current_county.strip()))

    def handle_data(self, data):
        data = data.strip()
        if not data:
            return
        if self.in_name_span:
            self.current_names.append(data)
        if self.in_radm:
            self.current_county += data


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def extract_towns() -> None:
    parser = TownParser()
    with HTML_PATH.open(encoding="utf-8") as f:
        parser.feed(f.read())

    rows = []
    for names, county in parser.towns:
        primary = names[0]
        alt = names[1] if len(names) > 1 else ""
        # Some towns straddle two counties (e.g. Athlone: Westmeath / Roscommon).
        # Create one row per county so matching works for either side.
        for c in [c.strip() for c in county.split("/")]:
            ppr_county = COUNTY_MAP.get(c, c)
            rows.append({
                "town": primary,
                "alt_name": alt,
                "county": c,
                "ppr_county": ppr_county,
            })

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["town", "alt_name", "county", "ppr_county"])
        writer.writeheader()
        writer.writerows(rows)

    print(f"Extracted {len(rows)} rows -> {OUT_PATH}")


if __name__ == "__main__":
    extract_towns()
