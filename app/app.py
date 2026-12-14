"""Streamlit front end for the EU Farm-Structure Explorer.

Run with:
    streamlit run app/app.py

The interface reads the artefacts produced by the pipeline (data/processed and
outputs). Data access uses the standard library and rendering uses Plotly
graph objects and HTML tables, because the target environment blocks the
compiled extensions of pandas; the application therefore has no dependency
beyond Streamlit and Plotly.
"""

from __future__ import annotations

import csv
import html
from pathlib import Path
from typing import Dict, List, Optional

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
CLEAN_CSV = ROOT / "data" / "processed" / "farm_structure_clean_v1.csv"
ASSIGNMENTS_CSV = ROOT / "outputs" / "cluster_assignments_v1.csv"
PROFILES_CSV = ROOT / "outputs" / "cluster_profiles_v1.csv"

CLUSTER_COLOURS = ["#1f4e79", "#2e7d32", "#c00000", "#6a1b9a", "#b8860b",
                   "#00838f", "#4e342e", "#283593", "#827717", "#ad1457"]


@st.cache_data(show_spinner=False)
def load_csv(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def as_float(value) -> Optional[float]:
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def format_value(value, digits: int = 1) -> str:
    number = as_float(value)
    if number is None:
        return ""
    if abs(number) >= 1000:
        return f"{number:,.0f}"
    return f"{number:,.{digits}f}"


def html_table(rows: List[Dict[str, object]], columns: List[str]) -> str:
    head = "".join(f"<th style='text-align:left;padding:4px 10px;"
                   f"border-bottom:2px solid #d0d0d0'>{html.escape(column)}</th>"
                   for column in columns)
    body_lines = []
    for row in rows:
        cells = "".join(
            f"<td style='padding:3px 10px;border-bottom:1px solid #e6e6e6'>"
            f"{html.escape(str(row.get(column, '')))}</td>"
            for column in columns)
        body_lines.append(f"<tr>{cells}</tr>")
    return (
        "<div style='max-height:520px;overflow-y:auto'>"
        "<table style='border-collapse:collapse;width:100%;font-size:13px'>"
        f"<thead><tr>{head}</tr></thead><tbody>{''.join(body_lines)}</tbody>"
        "</table></div>"
    )


def enrich(clean: List[Dict[str, str]],
           assignments: Dict[str, Dict[str, str]]) -> List[Dict[str, object]]:
    rows: List[Dict[str, object]] = []
    for record in clean:
        assignment = assignments.get(record["geo"], {})
        rows.append({
            "RegionCode": record["geo"],
            "Region": record["region_name"],
            "Country": record["country_name"],
            "CountryCode": record["country_code"],
            "Year": record["time"],
            "Farms": as_float(record["n_farms"]),
            "UAAha": as_float(record["uaa_ha"]),
            "AvgFarmSizeHa": as_float(record["avg_farm_size_ha"]),
            "SoPerHaEur": as_float(record["so_per_ha_eur"]),
            "FamilySharePct": as_float(record["family_farm_share_pct"]),
            "LargeSharePct": as_float(record["large_farm_share_pct"]),
            "LsuPerHa": as_float(record["lsu_per_ha"]),
            "Cluster": (f"Cluster {assignment['cluster_kmeans']}"
                        if assignment else "Not clustered"),
        })
    return rows


def main() -> None:
    st.set_page_config(page_title="EU Farm-Structure Explorer",
                       layout="wide")
    st.title("EU Farm-Structure Explorer")
    st.caption(
        "NUTS 2 regions, Farm Structure Survey, Eurostat table ef_m_farmleg. "
        "Clusters are descriptive groupings of standardised structure "
        "indicators for the 2020 survey round."
    )

    clean = load_csv(str(CLEAN_CSV))
    assignments = {row["geo"]: row for row in load_csv(str(ASSIGNMENTS_CSV))}
    rows = enrich(clean, assignments)

    years = sorted({str(row["Year"]) for row in rows})
    with st.sidebar:
        st.header("Filters")
        year = st.selectbox("Survey year", years, index=len(years) - 1)
        countries = sorted({str(row["Country"]) for row in rows})
        chosen_countries = st.multiselect("Countries", countries, default=[])
        clusters = sorted({str(row["Cluster"]) for row in rows})
        chosen_clusters = st.multiselect("Clusters", clusters, default=[])

    view = [row for row in rows if row["Year"] == year]
    if chosen_countries:
        view = [row for row in view if row["Country"] in chosen_countries]
    if chosen_clusters:
        view = [row for row in view if row["Cluster"] in chosen_clusters]

    columns = st.columns(4)
    columns[0].metric("Regions shown", len(view))
    columns[1].metric("Countries shown", len({row["Country"] for row in view}))
    columns[2].metric("Farms", f"{sum(row['Farms'] or 0 for row in view):,.0f}")
    total_uaa = sum(row["UAAha"] or 0 for row in view)
    columns[3].metric("UAA (million ha)", f"{total_uaa / 1e6:,.2f}")

    tab_table, tab_scatter, tab_profiles, tab_compare = st.tabs(
        ["Region table", "Cluster scatter", "Cluster profiles",
         "Hungary vs France"]
    )

    with tab_table:
        st.subheader(f"Region table, survey year {year}")
        table_rows = sorted(view, key=lambda row: (row["Country"], row["Region"]))
        display = [{
            "Region code": row["RegionCode"],
            "Region": row["Region"],
            "Country": row["Country"],
            "Farms": format_value(row["Farms"], 0),
            "UAA (ha)": format_value(row["UAAha"], 0),
            "Average farm size (ha)": format_value(row["AvgFarmSizeHa"], 1),
            "Standard output per ha (EUR)": format_value(row["SoPerHaEur"], 1),
            "Family farms (percent)": format_value(row["FamilySharePct"], 1),
            "Large farms (percent)": format_value(row["LargeSharePct"], 1),
            "Cluster": row["Cluster"],
        } for row in table_rows]
        st.markdown(
            html_table(display, list(display[0].keys())) if display
            else "No regions match the current filters.",
            unsafe_allow_html=True,
        )
        st.caption(f"{len(display)} regions. Empty cells indicate values that "
                   "Eurostat did not publish for this region and year.")

    with tab_scatter:
        st.subheader("Farm size against output intensity")
        points = [row for row in view
                  if row["AvgFarmSizeHa"] and row["SoPerHaEur"]]
        if points:
            figure = go.Figure()
            for position, cluster in enumerate(sorted({str(row["Cluster"])
                                                       for row in points})):
                subset = [row for row in points if row["Cluster"] == cluster]
                figure.add_trace(go.Scatter(
                    x=[row["AvgFarmSizeHa"] for row in subset],
                    y=[row["SoPerHaEur"] for row in subset],
                    mode="markers",
                    name=cluster,
                    marker=dict(size=8, opacity=0.85,
                                color=CLUSTER_COLOURS[position % len(CLUSTER_COLOURS)],
                                line=dict(width=0.5, color="white")),
                    text=[f"{row['Region']} ({row['Country']})<br>"
                          f"Farms: {row['Farms']:,.0f}" for row in subset],
                    hoverinfo="text",
                ))
            figure.update_xaxes(type="log", title="Average farm size (ha)")
            figure.update_yaxes(type="log", title="Standard output per ha (EUR)")
            figure.update_layout(height=560, legend_title_text="Cluster",
                                 margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(figure, use_container_width=True)
            st.caption("Both axes use a logarithmic scale because farm size and "
                       "output per hectare are strongly right-skewed.")
        else:
            st.info("No regions match the current filters.")

    with tab_profiles:
        st.subheader("Cluster profiles")
        profiles = load_csv(str(PROFILES_CSV))
        options = ["mean_avg_farm_size_ha", "mean_so_per_ha_eur",
                   "mean_family_farm_share_pct", "mean_large_farm_share_pct",
                   "mean_lsu_per_ha"]
        indicator = st.selectbox("Indicator", options,
                                 format_func=lambda name: name.replace("mean_", "")
                                 .replace("_", " "))
        chart_rows = [row for row in profiles
                      if as_float(row[indicator]) is not None]
        if chart_rows:
            figure = go.Figure(go.Bar(
                x=[f"Cluster {row['cluster']} ({row['n_regions']} regions)"
                   for row in chart_rows],
                y=[as_float(row[indicator]) for row in chart_rows],
                marker_color=[CLUSTER_COLOURS[int(row["cluster"]) % len(CLUSTER_COLOURS)]
                              for row in chart_rows],
                text=[format_value(row[indicator], 1) for row in chart_rows],
                textposition="outside",
            ))
            figure.update_layout(height=440, yaxis_title=indicator.replace(
                "mean_", "").replace("_", " "), margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(figure, use_container_width=True)

        profile_display = [{
            "Cluster": row["cluster"],
            "Regions": row["n_regions"],
            "Mean farm size (ha)": format_value(row["mean_avg_farm_size_ha"], 1),
            "Mean output per ha (EUR)": format_value(row["mean_so_per_ha_eur"], 0),
            "Mean family share (percent)":
                format_value(row["mean_family_farm_share_pct"], 1),
            "Mean large-farm share (percent)":
                format_value(row["mean_large_farm_share_pct"], 1),
            "Countries": row["countries"],
        } for row in profiles]
        st.markdown(html_table(profile_display,
                               list(profile_display[0].keys())),
                    unsafe_allow_html=True)
        st.caption("Profile values are arithmetic means of the untransformed "
                   "indicators for the regions assigned to each cluster.")

    with tab_compare:
        st.subheader("Hungary versus France")
        pair = [row for row in rows
                if row["CountryCode"] in ("HU", "FR") and row["Year"] == "2020"]
        if not pair:
            st.info("No 2020 data available for Hungary or France in the "
                    "current extract.")
        else:
            figure = go.Figure()
            for code, colour in (("HU", "#1f4e79"), ("FR", "#c00000")):
                subset = [row for row in pair if row["CountryCode"] == code
                          and row["AvgFarmSizeHa"] and row["FamilySharePct"]]
                figure.add_trace(go.Scatter(
                    x=[row["AvgFarmSizeHa"] for row in subset],
                    y=[row["FamilySharePct"] for row in subset],
                    mode="markers",
                    name="Hungary" if code == "HU" else "France",
                    marker=dict(size=[max(6, (row["Farms"] or 0) ** 0.25 / 4)
                                      for row in subset],
                                color=colour, opacity=0.8,
                                line=dict(width=0.6, color="white")),
                    text=[f"{row['Region']} ({row['Cluster']})<br>"
                          f"Farm size: {row['AvgFarmSizeHa']:.1f} ha<br>"
                          f"Family share: {row['FamilySharePct']:.1f} percent"
                          for row in subset],
                    hoverinfo="text",
                ))
            figure.update_xaxes(type="log", title="Average farm size (ha)")
            figure.update_yaxes(title="Family farms (percent)")
            figure.update_layout(height=520, margin=dict(l=10, r=10, t=30, b=10))
            st.plotly_chart(figure, use_container_width=True)
            st.caption("Marker size is proportional to the fourth root of the "
                       "number of farms so that small and large regions remain "
                       "visible.")

            summary = []
            for code, label in (("HU", "Hungary"), ("FR", "France")):
                members = [row for row in pair if row["CountryCode"] == code]

                def mean(column: str) -> str:
                    values = [row[column] for row in members
                              if row[column] is not None]
                    return format_value(sum(values) / len(values), 1) if values else ""

                summary.append({
                    "Country": label,
                    "Regions": len(members),
                    "Average farm size (ha)": mean("AvgFarmSizeHa"),
                    "Standard output per ha (EUR)": mean("SoPerHaEur"),
                    "Family farms (percent)": mean("FamilySharePct"),
                    "Large farms (percent)": mean("LargeSharePct"),
                })
            st.markdown(html_table(summary, list(summary[0].keys())),
                        unsafe_allow_html=True)

            hungarian = [{"Region": row["Region"], "Cluster": row["Cluster"],
                          "Farm size (ha)": format_value(row["AvgFarmSizeHa"], 1),
                          "Family share (percent)":
                              format_value(row["FamilySharePct"], 1)}
                         for row in pair if row["CountryCode"] == "HU"]
            french = [{"Region": row["Region"], "Cluster": row["Cluster"],
                       "Farm size (ha)": format_value(row["AvgFarmSizeHa"], 1),
                       "Family share (percent)":
                           format_value(row["FamilySharePct"], 1)}
                      for row in pair if row["CountryCode"] == "FR"]
            left, right = st.columns(2)
            with left:
                st.markdown("**Hungarian regions, 2020**")
                if hungarian:
                    st.markdown(html_table(hungarian, list(hungarian[0].keys())),
                                unsafe_allow_html=True)
            with right:
                st.markdown("**French regions, 2020**")
                if french:
                    st.markdown(html_table(french, list(french[0].keys())),
                                unsafe_allow_html=True)

    st.divider()
    st.caption(
        "Source: Eurostat, Farm Structure Survey, table ef_m_farmleg "
        "(accessed 2026-12-13). Clustering is descriptive and does not imply "
        "causality."
    )


if __name__ == "__main__":
    main()
