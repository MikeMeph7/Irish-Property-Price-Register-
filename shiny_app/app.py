"""
Irish Property Price Register — Multi-page Interactive Dashboard
Pages: Overview | Market Trends | County Comparison | Property Analysis | Market Explorer
"""

import pandas as pd
from shiny import App, reactive, render, ui

from data import df, geojson, YEARS, PRICE_BINS, PRICE_LABELS, COUNTY_COLOURS, COUNTY_LINE_COLOURS, ALL_COUNTIES
from charts import (
    make_county_map, make_town_chart, make_trend_chart,
    make_yoy_chart, make_type_gap_chart, make_county_heatmap,
    make_county_ranking, make_price_band_chart, make_county_lines_chart,
    make_type_donut, make_size_bar, make_size_trend,
)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def phtml(fig, height=None):
    if height:
        fig.update_layout(height=height)
    return ui.HTML(fig.to_html(
        include_plotlyjs=False, full_html=False,
        config={"displayModeBar": False},
    ))

def card(*children, style=""):
    return ui.div(*children, class_="card", style=style)

# ---------------------------------------------------------------------------
# UI — sidebar
# ---------------------------------------------------------------------------

sidebar = ui.sidebar(
    ui.h5("Filters", style="margin-top:0"),
    ui.input_slider(
        "year_range", "Year range",
        min=YEARS[0], max=YEARS[-1],
        value=[YEARS[0], YEARS[-1]],
        step=1, sep="",
    ),
    ui.input_select(
        "prop_type", "Property type",
        choices={
            "All": "All",
            "Second-Hand Dwelling house /Apartment": "Second-Hand",
            "New Dwelling house /Apartment": "New",
        },
        selected="All",
    ),
    ui.hr(),
    ui.p("Overview: click a county to drill down.",
         style="font-size:0.8rem; color:#666"),
    ui.output_ui("clear_btn"),
    width=240,
    bg="#f0f4f8",
)

# ---------------------------------------------------------------------------
# UI — pages
# ---------------------------------------------------------------------------

overview_ui = ui.div(
    ui.row(
        ui.column(3, ui.output_ui("stat_sales")),
        ui.column(3, ui.output_ui("stat_avg")),
        ui.column(3, ui.output_ui("stat_median")),
        ui.column(3, ui.output_ui("stat_highest")),
        style="margin-bottom:12px",
    ),
    ui.row(
        ui.column(7, ui.output_ui("county_map")),
        ui.column(5, card(
            ui.output_ui("town_panel_header"),
            ui.output_ui("town_chart"),
        )),
    ),
    ui.row(
        ui.column(12, ui.output_ui("trend_chart")),
    ),
)

trends_ui = ui.div(
    ui.row(
        ui.column(6, ui.output_ui("yoy_chart")),
        ui.column(6, ui.output_ui("type_gap_chart")),
    ),
    ui.row(
        ui.column(12, ui.output_ui("county_heatmap")),
    ),
)

comparison_ui = ui.div(
    ui.row(
        ui.column(4,
            ui.input_select(
                "cmp_metric", "Rank counties by",
                choices={
                    "avg_price":    "Average Price",
                    "median_price": "Median Price",
                    "total_sales":  "Total Sales",
                },
                selected="avg_price",
            ),
        ),
    ),
    ui.row(
        ui.column(6, ui.output_ui("county_ranking")),
        ui.column(6, ui.output_ui("price_band_chart")),
    ),
    ui.row(
        ui.column(12, card(
            ui.h6("Select counties to display", style="margin:0 0 8px; color:#555"),
            ui.input_checkbox_group(
                "selected_counties", None,
                choices={
                    c: ui.HTML(
                        f'<span style="display:inline-flex;align-items:center;gap:6px;">'
                        f'<span style="display:inline-block;width:20px;height:3px;'
                        f'background:{COUNTY_LINE_COLOURS[c]};border-radius:2px;"></span>'
                        f'{c}</span>'
                    )
                    for c in ALL_COUNTIES
                },
                selected=ALL_COUNTIES,
                inline=True,
            ),
            ui.output_ui("county_lines"),
        )),
    ),
)

property_ui = ui.div(
    ui.row(
        ui.column(4, ui.output_ui("type_donut")),
        ui.column(8, ui.output_ui("size_bar")),
    ),
    ui.row(
        ui.column(12, ui.output_ui("size_trend")),
    ),
)

explorer_ui = ui.div(
    ui.p(
        "County-level summary for the selected filters. Click column headers to sort.",
        style="color:#666; margin-bottom:12px",
    ),
    ui.output_data_frame("explorer_table"),
)

# ---------------------------------------------------------------------------
# UI — full app
# ---------------------------------------------------------------------------

app_ui = ui.page_navbar(
    ui.nav_panel("Overview",          overview_ui),
    ui.nav_panel("Market Trends",     trends_ui),
    ui.nav_panel("County Comparison", comparison_ui),
    ui.nav_panel("Property Analysis", property_ui),
    ui.nav_panel("Market Explorer",   explorer_ui),
    title="Irish Property Price Register",
    navbar_options=ui.navbar_options(bg="#1a5276"),
    sidebar=sidebar,
    header=ui.tags.head(
        ui.tags.script(src="https://cdn.plot.ly/plotly-3.5.0.min.js"),
        ui.tags.style("""
            body { background:#f4f6f9; font-family:'Segoe UI',sans-serif; }
            .card {
                background:white; border-radius:8px; padding:16px;
                box-shadow:0 1px 4px rgba(0,0,0,.08); margin-bottom:16px;
            }
            .stat-box { text-align:center; padding:14px; background:#eaf4fb; border-radius:6px; }
            .stat-box .val { font-size:1.4rem; font-weight:700; color:#1a5276; }
            .stat-box .lbl { font-size:0.75rem; color:#666; margin-top:3px; }
            #selected_counties .shiny-options-group {
                display: grid;
                grid-template-columns: repeat(4, 1fr);
                gap: 4px 12px;
            }
        """),
    ),
)

# ---------------------------------------------------------------------------
# Server
# ---------------------------------------------------------------------------

def server(input, output, session):

    # ── Global filtered dataset ────────────────────────────────────────────
    @reactive.calc
    def filtered():
        d = df[
            (df["year"] >= input.year_range()[0]) &
            (df["year"] <= input.year_range()[1])
        ]
        if input.prop_type() != "All":
            d = d[d["description"] == input.prop_type()]
        return d

    # ── County aggregation ─────────────────────────────────────────────────
    @reactive.calc
    def county_agg():
        agg = (
            filtered()
            .groupby("county")["price"]
            .agg(avg_price="mean", median_price="median", total_sales="count")
            .reset_index()
        )
        agg["avg_price"]    = agg["avg_price"].round(0).astype(int)
        agg["median_price"] = agg["median_price"].round(0).astype(int)
        return agg

    # ── Selected county ────────────────────────────────────────────────────
    selected_county = reactive.value(None)

    @reactive.effect
    @reactive.event(input.clicked_county)
    def _set_county():
        selected_county.set(input.clicked_county())

    @render.ui
    def clear_btn():
        if not selected_county.get():
            return ui.div()
        return ui.input_action_button(
            "clear_county", f"Clear: {selected_county.get()}",
            style=(
                "width:100%; margin-top:6px; background:#1a5276; color:white;"
                "border:none; border-radius:4px; padding:6px; cursor:pointer"
            ),
        )

    @reactive.effect
    @reactive.event(input.clear_county)
    def _clear_county():
        selected_county.set(None)

    # =========================================================================
    # PAGE 1 — OVERVIEW
    # =========================================================================

    @render.ui
    def stat_sales():
        sel = selected_county.get()
        d   = filtered()
        if sel:
            n     = f"{len(d[d['county'] == sel]):,}"
            label = f"{sel} Sales"
        else:
            n     = f"{len(d):,}"
            label = "Total Sales"
        return ui.div(
            ui.div(n, class_="val"),
            ui.div(label, class_="lbl"),
            class_="stat-box card",
        )

    @render.ui
    def stat_avg():
        sel = selected_county.get()
        d   = filtered()
        if sel:
            v     = f"€{d[d['county'] == sel]['price'].mean():,.0f}"
            label = f"{sel} Average"
        else:
            v     = f"€{d['price'].mean():,.0f}"
            label = "National Average"
        return ui.div(
            ui.div(v, class_="val"),
            ui.div(label, class_="lbl"),
            class_="stat-box card",
        )

    @render.ui
    def stat_median():
        sel = selected_county.get()
        d   = filtered()
        if sel:
            v     = f"€{d[d['county'] == sel]['price'].median():,.0f}"
            label = f"{sel} Median"
        else:
            v     = f"€{d['price'].median():,.0f}"
            label = "National Median"
        return ui.div(
            ui.div(v, class_="val"),
            ui.div(label, class_="lbl"),
            class_="stat-box card",
        )

    @render.ui
    def stat_highest():
        sel = selected_county.get()
        if sel:
            agg  = county_agg().sort_values("avg_price", ascending=False).reset_index(drop=True)
            rank = agg[agg["county"] == sel].index[0] + 1
            return ui.div(
                ui.div(f"#{rank} of 26", class_="val", style="font-size:1.05rem"),
                ui.div("National price rank", class_="lbl"),
                class_="stat-box card",
            )
        else:
            row = county_agg().sort_values("avg_price", ascending=False).iloc[0]
            return ui.div(
                ui.div(row["county"], class_="val", style="font-size:1.05rem"),
                ui.div(f"Highest avg (€{row['avg_price']:,})", class_="lbl"),
                class_="stat-box card",
            )

    @render.ui
    def county_map():
        fig  = make_county_map(county_agg(), selected_county.get())
        html = fig.to_html(
            include_plotlyjs=False,
            full_html=False,
            config={"displayModeBar": False},
            div_id="county-map-div",
            post_script="""
                (function attachClick() {
                    var el = document.getElementById('county-map-div');
                    if (el && el.on) {
                        el.on('plotly_click', function(data) {
                            if (data.points && data.points.length > 0) {
                                Shiny.setInputValue('clicked_county',
                                    data.points[0].location, {priority: 'event'});
                            }
                        });
                    } else {
                        setTimeout(attachClick, 100);
                    }
                })();
            """,
        )
        return ui.HTML(html)

    @render.ui
    def town_panel_header():
        sel = selected_county.get()
        if not sel:
            return ui.h5("Town breakdown", style="margin:0 0 8px; color:#999")

        p1, p2 = COUNTY_COLOURS.get(sel, ("#1a5276", "#FFFFFF"))
        stripe = ui.div(
            ui.div(style=f"flex:1; background:{p1};"),
            ui.div(style=f"flex:1; background:{p2};"),
            style=(
                "display:inline-flex; border-radius:5px; overflow:hidden;"
                "width:36px; height:36px; vertical-align:middle;"
                "margin-right:10px; box-shadow:0 1px 3px rgba(0,0,0,0.25);"
                "border:1px solid rgba(0,0,0,0.12); flex-shrink:0;"
            ),
        )
        return ui.div(
            stripe,
            ui.span(
                f"{sel} — Top towns by average price",
                style="font-size:1rem; font-weight:600; vertical-align:middle;",
            ),
            style="display:flex; align-items:center; margin-bottom:10px;",
        )

    @render.ui
    def town_chart():
        sel = selected_county.get()
        if not sel:
            return ui.p(
                "Click a county on the map to see town-level data.",
                style="color:#bbb; margin-top:60px; text-align:center",
            )
        d = filtered()
        d = d[(d["county"] == sel) & d["town"].notna()]
        if d.empty:
            return ui.p("No town-level data for this selection.",
                        style="color:#bbb; text-align:center; margin-top:60px")

        town_agg = (
            d.groupby("town")["price"]
            .agg(avg_price="mean", total_sales="count")
            .reset_index()
            .sort_values("total_sales", ascending=False)
            .head(15)
        )
        town_agg["avg_price"] = town_agg["avg_price"].round(0).astype(int)
        return phtml(make_town_chart(town_agg))

    # =========================================================================
    # PAGE 2 — MARKET TRENDS
    # =========================================================================

    @render.ui
    def trend_chart():
        sel = selected_county.get()
        d   = filtered()
        if sel:
            d     = d[d["county"] == sel]
            title = f"{sel} — Price trend & sales volume by year"
        else:
            title = "National price trend & sales volume by year"

        trend = (
            d.groupby("year")["price"]
            .agg(avg_price="mean", median_price="median", total_sales="count")
            .reset_index()
        )
        trend["avg_price"]    = trend["avg_price"].round(0)
        trend["median_price"] = trend["median_price"].round(0)
        return card(phtml(make_trend_chart(trend, title)))

    @render.ui
    def yoy_chart():
        d = filtered().groupby("year")["price"].mean().reset_index()
        return card(phtml(make_yoy_chart(d)))

    @render.ui
    def type_gap_chart():
        if input.prop_type() != "All":
            return card(ui.p("Select 'All' in Property type filter to see this comparison.",
                             style="color:#aaa; text-align:center; margin-top:40px"))
        trend = (
            filtered()
            .groupby(["year", "description"])["price"]
            .mean().round(0).reset_index()
        )
        return card(phtml(make_type_gap_chart(trend)))

    @render.ui
    def county_heatmap():
        agg = (
            filtered()
            .groupby(["county", "year"])["price"]
            .mean().round(0).reset_index()
        )
        county_order = (
            agg.groupby("county")["price"].mean()
            .sort_values(ascending=True)
            .index.tolist()
        )
        return card(phtml(make_county_heatmap(agg, county_order)))

    # =========================================================================
    # PAGE 3 — COUNTY COMPARISON
    # =========================================================================

    @render.ui
    def county_ranking():
        metric = input.cmp_metric()
        labels = {
            "avg_price":    ("Average Price (€)", "€"),
            "median_price": ("Median Price (€)",  "€"),
            "total_sales":  ("Total Sales",        ""),
        }
        col_label, prefix = labels[metric]
        return card(phtml(make_county_ranking(county_agg(), metric, col_label, prefix)))

    @render.ui
    def price_band_chart():
        d = filtered()
        # Sort counties by % of sales in the highest price band
        tmp = d.copy()
        tmp["band"] = pd.cut(tmp["price"], bins=PRICE_BINS, labels=PRICE_LABELS, right=False)
        top_band = PRICE_LABELS[-1]
        county_order = (
            tmp.groupby("county")["band"]
            .apply(lambda s: (s == top_band).mean())
            .sort_values(ascending=True)
            .index.tolist()
        )
        return card(phtml(make_price_band_chart(d, county_order)))

    @render.ui
    def county_lines():
        selected = list(input.selected_counties())
        if not selected:
            return ui.p("Select at least one county above.",
                        style="color:#aaa; text-align:center; padding:40px 0")
        agg = (
            filtered()[filtered()["county"].isin(selected)]
            .groupby(["county", "year"])["price"]
            .mean().round(0).astype(int)
            .reset_index()
            .rename(columns={"price": "avg_price"})
        )
        return phtml(make_county_lines_chart(agg))

    # =========================================================================
    # PAGE 4 — PROPERTY ANALYSIS
    # =========================================================================

    @render.ui
    def type_donut():
        if input.prop_type() != "All":
            return card(ui.p("Select 'All' in Property type filter to see this comparison.",
                             style="color:#aaa; text-align:center; margin-top:40px"))
        counts = filtered()["description"].value_counts().reset_index()
        counts.columns = ["type", "count"]
        counts["type"] = counts["type"].str.replace("Dwelling house /Apartment", "").str.strip()
        return card(phtml(make_type_donut(counts)))

    @render.ui
    def size_bar():
        d = filtered()
        agg = (
            d.groupby("size_description")["price"]
            .agg(avg_price="mean", total_sales="count")
            .reset_index()
        )
        agg["avg_price"] = agg["avg_price"].round(0).astype(int)
        size_order = [
            "less than 38 sq metres",
            "greater than or equal to 38 sq metres and less than 125 sq metres",
            "greater than 125 sq metres",
            "Unknown",
        ]
        agg["size_description"] = pd.Categorical(
            agg["size_description"], categories=size_order, ordered=True
        )
        agg = agg.sort_values("size_description")
        return card(phtml(make_size_bar(agg)))

    @render.ui
    def size_trend():
        known = filtered()[filtered()["size_description"] != "Unknown"]
        trend = (
            known.groupby(["year", "size_description"])["price"]
            .mean().round(0).reset_index()
        )
        return card(phtml(make_size_trend(trend)))

    # =========================================================================
    # PAGE 5 — MARKET EXPLORER
    # =========================================================================

    @render.data_frame
    def explorer_table():
        agg = (
            filtered()
            .groupby(["county", "year"])["price"]
            .agg(
                avg_price="mean",
                median_price="median",
                min_price="min",
                max_price="max",
                total_sales="count",
            )
            .reset_index()
        )
        agg["avg_price"]    = agg["avg_price"].round(0).astype(int)
        agg["median_price"] = agg["median_price"].round(0).astype(int)
        agg = agg.sort_values(["county", "year"])
        agg.columns = [
            "County", "Year",
            "Avg Price (€)", "Median Price (€)",
            "Min Price (€)", "Max Price (€)",
            "Total Sales",
        ]
        return render.DataGrid(agg, filters=True, height="500px")


app = App(app_ui, server)
