"""
charts.py
Pure plotly figure-building functions — no Shiny imports.
Each function accepts pre-aggregated data and returns a go.Figure.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from data import geojson, PRICE_BINS, PRICE_LABELS, COUNTY_LINE_COLOURS


def make_county_map(agg: pd.DataFrame, selected_county: str | None) -> go.Figure:
    col, label = "avg_price", "Average Price (€)"

    fig = px.choropleth_mapbox(
        agg,
        geojson=geojson,
        locations="county",
        featureidkey="properties.county",
        color=col,
        color_continuous_scale="Blues",
        mapbox_style="carto-positron",
        zoom=5.8,
        center={"lat": 53.4, "lon": -8.2},
        opacity=0.75,
        labels={col: label, "avg_price": "Average Price (€)",
                "median_price": "Median Price (€)", "total_sales": "Total Sales"},
        hover_name="county",
        hover_data={"avg_price": ":,", "median_price": ":,",
                    "total_sales": ":,", "county": False},
    )

    if selected_county:
        highlight = agg[agg["county"] == selected_county]
        fig.add_trace(go.Choroplethmapbox(
            geojson=geojson,
            locations=highlight["county"],
            z=[1] * len(highlight),
            featureidkey="properties.county",
            colorscale=[[0, "rgba(0,0,0,0)"], [1, "rgba(0,0,0,0)"]],
            showscale=False,
            marker_line_color="orange",
            marker_line_width=3,
            hoverinfo="skip",
        ))

    fig.update_layout(
        margin={"r": 0, "t": 0, "l": 0, "b": 0},
        height=430,
        coloraxis_colorbar={"title": label, "thickness": 14},
        clickmode="event+select",
    )
    return fig


def make_town_chart(town_agg: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        town_agg.sort_values("avg_price"),
        x="avg_price", y="town", orientation="h",
        color="avg_price", color_continuous_scale="Blues",
        labels={"avg_price": "Average Price (€)", "town": "", "total_sales": "Total Sales"},
        hover_data={"total_sales": True, "avg_price": ":,"},
    )
    fig.update_layout(
        margin={"r": 10, "t": 10, "l": 10, "b": 10}, height=410,
        showlegend=False, coloraxis_showscale=False,
        xaxis_tickprefix="€", xaxis_tickformat=",",
    )
    return fig


def make_trend_chart(trend: pd.DataFrame, title: str) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=trend["year"], y=trend["avg_price"],
        name="Average", mode="lines+markers",
        line={"color": "#1a5276", "width": 2},
    ))
    fig.add_trace(go.Scatter(
        x=trend["year"], y=trend["median_price"],
        name="Median", mode="lines+markers",
        line={"color": "#2e86c1", "width": 2, "dash": "dash"},
    ))
    fig.add_trace(go.Bar(
        x=trend["year"], y=trend["total_sales"],
        name="Sales volume", yaxis="y2",
        marker_color="rgba(174,214,241,0.45)",
    ))
    fig.update_layout(
        title=title,
        xaxis={"title": "Year", "dtick": 1},
        yaxis={"title": "Price (€)", "tickprefix": "€", "tickformat": ","},
        yaxis2={"title": "Sales", "overlaying": "y", "side": "right",
                "tickformat": ",", "showgrid": False},
        legend={"orientation": "h", "y": -0.2},
        height=320, hovermode="x unified",
        margin={"r": 60, "t": 40, "l": 60, "b": 40},
    )
    return fig


def make_yoy_chart(d: pd.DataFrame) -> go.Figure:
    d = d.sort_values("year").copy()
    d["yoy_pct"] = d["price"].pct_change() * 100
    title = "National year-on-year price change (%)"

    fig = px.bar(
        d.dropna(),
        x="year", y="yoy_pct",
        color="yoy_pct",
        color_continuous_scale=["#c0392b", "#f4f4f4", "#1a5276"],
        color_continuous_midpoint=0,
        labels={"yoy_pct": "YoY Change (%)", "year": "Year"},
        title=title,
    )
    fig.update_layout(
        coloraxis_showscale=False,
        yaxis_ticksuffix="%",
        xaxis_dtick=1,
        height=300,
        margin={"r": 20, "t": 40, "l": 50, "b": 40},
        hovermode="x",
    )
    fig.add_hline(y=0, line_dash="dot", line_color="grey", line_width=1)
    return fig


def make_type_gap_chart(trend: pd.DataFrame) -> go.Figure:
    desc_labels = {
        "New Dwelling house /Apartment":         "New",
        "Second-Hand Dwelling house /Apartment": "Second-Hand",
    }
    trend = trend.copy()
    trend["type"] = trend["description"].map(desc_labels)

    fig = px.line(
        trend, x="year", y="price", color="type",
        markers=True,
        color_discrete_map={"New": "#1a5276", "Second-Hand": "#2e86c1"},
        labels={"price": "Average Price (€)", "year": "Year", "type": ""},
        title="New vs Second-Hand average price over time",
    )
    fig.update_layout(
        yaxis_tickprefix="€", yaxis_tickformat=",",
        xaxis_dtick=1, height=300,
        legend={"orientation": "h", "y": -0.25},
        margin={"r": 20, "t": 40, "l": 60, "b": 40},
        hovermode="x unified",
    )
    return fig


def make_county_heatmap(agg: pd.DataFrame, county_order: list) -> go.Figure:
    pivot = agg.pivot(index="county", columns="year", values="price")
    pivot = pivot.reindex(county_order)

    fig = px.imshow(
        pivot,
        color_continuous_scale="Blues",
        aspect="auto",
        labels={"color": "Avg Price (€)"},
        title="Average price by county and year — sorted lowest to highest (€)",
    )
    fig.update_layout(
        xaxis={"title": "Year", "dtick": 1},
        yaxis={"title": ""},
        height=500,
        margin={"r": 20, "t": 40, "l": 100, "b": 40},
        coloraxis_colorbar={"tickprefix": "€", "tickformat": ","},
    )
    fig.update_traces(
        hovertemplate="<b>%{y}</b><br>Year: %{x}<br>Avg Price: €%{z:,.0f}<extra></extra>"
    )
    return fig


def make_county_ranking(agg: pd.DataFrame, metric: str,
                         col_label: str, prefix: str) -> go.Figure:
    agg_sorted = agg.sort_values(metric, ascending=True)
    fig = px.bar(
        agg_sorted,
        x=metric, y="county", orientation="h",
        color=metric, color_continuous_scale="Blues",
        labels={metric: col_label, "county": ""},
        title=f"County ranking — {col_label}",
    )
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_tickprefix=prefix,
        xaxis_tickformat=",",
        height=500,
        margin={"r": 20, "t": 40, "l": 90, "b": 40},
    )
    return fig


def make_price_band_chart(d: pd.DataFrame, county_order: list) -> go.Figure:
    d = d.copy()
    d["band"] = pd.cut(d["price"], bins=PRICE_BINS, labels=PRICE_LABELS, right=False)
    band_agg = (
        d.groupby(["county", "band"], observed=True)
        .size().reset_index(name="count")
    )
    total = band_agg.groupby("county")["count"].transform("sum")
    band_agg["pct"] = (band_agg["count"] / total * 100).round(1)
    band_agg["county"] = pd.Categorical(band_agg["county"], categories=county_order, ordered=True)
    band_agg = band_agg.sort_values("county")

    fig = px.bar(
        band_agg,
        x="pct", y="county", color="band", orientation="h",
        color_discrete_sequence=px.colors.sequential.Blues[1:],
        labels={"pct": "% of Sales", "county": "", "band": "Price Band"},
        title="Sales by price band per county — sorted by highest price band (%)",
    )
    fig.update_layout(
        xaxis_ticksuffix="%",
        height=500, barmode="stack",
        legend={"orientation": "h", "y": -0.15, "font": {"size": 11}},
        margin={"r": 20, "t": 40, "l": 90, "b": 60},
    )
    return fig


def make_county_lines_chart(agg: pd.DataFrame) -> go.Figure:
    counties = sorted(agg["county"].unique())

    fig = go.Figure()
    for county in counties:
        d = agg[agg["county"] == county].sort_values("year")
        fig.add_trace(go.Scatter(
            x=d["year"], y=d["avg_price"],
            name=county,
            mode="lines+markers",
            line={"color": COUNTY_LINE_COLOURS[county], "width": 2},
            marker={"size": 5},
            hovertemplate=f"<b>{county}</b><br>Year: %{{x}}<br>Avg Price: €%{{y:,.0f}}<extra></extra>",
        ))

    fig.update_layout(
        title="Average price per county over time — click legend to show/hide",
        xaxis={"title": "Year", "dtick": 1},
        yaxis={"title": "Average Price (€)", "tickprefix": "€", "tickformat": ","},
        height=500,
        hovermode="x unified",
        legend={"orientation": "v", "x": 1.02, "y": 1, "font": {"size": 11}},
        margin={"r": 160, "t": 40, "l": 70, "b": 40},
    )
    return fig


def make_type_donut(counts: pd.DataFrame) -> go.Figure:
    fig = px.pie(
        counts, names="type", values="count",
        hole=0.55,
        color_discrete_sequence=["#1a5276", "#aed6f1"],
        title="Sales split: New vs Second-Hand",
    )
    fig.update_traces(
        textinfo="percent+label",
        hovertemplate="%{label}: %{value:,}<extra></extra>",
    )
    fig.update_layout(
        showlegend=False, height=320,
        margin={"r": 20, "t": 40, "l": 20, "b": 20},
    )
    return fig


def make_size_bar(agg: pd.DataFrame) -> go.Figure:
    short_labels = {
        "less than 38 sq metres": "<38 m²",
        "greater than or equal to 38 sq metres and less than 125 sq metres": "38–125 m²",
        "greater than 125 sq metres": ">125 m²",
        "Unknown": "Unknown",
    }
    agg = agg.copy()
    agg["label"] = agg["size_description"].map(short_labels)

    fig = px.bar(
        agg, x="label", y="avg_price",
        text=agg["total_sales"].apply(lambda x: f"{x:,} sales"),
        labels={"avg_price": "Average Price (€)", "label": "Size Category"},
        title="Average price by property size category",
        color_discrete_sequence=["#2e86c1"],
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        yaxis_tickprefix="€", yaxis_tickformat=",",
        height=320,
        margin={"r": 20, "t": 40, "l": 60, "b": 40},
    )
    return fig


def make_size_trend(trend: pd.DataFrame) -> go.Figure:
    short_labels = {
        "less than 38 sq metres": "<38 m²",
        "greater than or equal to 38 sq metres and less than 125 sq metres": "38–125 m²",
        "greater than 125 sq metres": ">125 m²",
    }
    trend = trend.copy()
    trend["size"] = trend["size_description"].map(short_labels)

    fig = px.line(
        trend, x="year", y="price", color="size",
        markers=True,
        color_discrete_map={
            "<38 m²":    "#e74c3c",
            "38–125 m²": "#2e86c1",
            ">125 m²":   "#27ae60",
        },
        labels={"price": "Average Price (€)", "year": "Year", "size": "Size"},
        title="Average price by size category over time",
    )
    fig.update_layout(
        yaxis_tickprefix="€", yaxis_tickformat=",",
        xaxis_dtick=1, height=300,
        legend={"orientation": "h", "y": -0.25},
        hovermode="x unified",
        margin={"r": 20, "t": 40, "l": 60, "b": 60},
    )
    return fig
