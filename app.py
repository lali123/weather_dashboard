import cmocean
import numpy as np
import pandas as pd
import panel as pn
import plotly.express as px
import plotly.graph_objects as go

pn.extension("plotly", "tabulator", sizing_mode="stretch_width")

# Adatok betöltése
hourly_df = pd.read_parquet("data/weather_hourly_precip.parquet")
daily_df = pd.read_parquet("data/weather_daily_precip.parquet")
monthly_df = pd.read_parquet("data/weather_monthly_precip.parquet")

hourly_df["date_dt"] = pd.to_datetime(hourly_df["date"])
daily_df["date_dt"] = pd.to_datetime(daily_df["date"])

MIN_DATE = daily_df["date_dt"].min().date()
MAX_DATE = daily_df["date_dt"].max().date()

CITIES = sorted(daily_df["city"].unique().tolist())
SEASONS = ["Összes", "Tél", "Tavasz", "Nyár", "Ősz"]
MONTH_NAMES = ["Jan", "Feb", "Már", "Ápr", "Máj", "Jún", "Júl", "Aug", "Szep", "Okt", "Nov", "Dec"]

SPATIAL_METRICS = {
    "Összes csapadék (mm)": ("daily_precip", "sum", "mm", [200, 2200]),
    "Csapadékos napok száma (≥1 mm)": ("is_wet_day", "sum", "nap", [40, 320]),
    "Max. napi csapadékösszeg (mm)": ("daily_precip", "max", "mm", [15, 90]),
    "Leghosszabb száraz időszak (nap)": ("dry_spell_days", "max", "nap", [10, 45]),
}

def cmocean_to_plotly(cmap, steps: int = 12) -> list:
    scale = []
    for i in range(steps):
        frac = i / (steps - 1)
        r, g, b, _ = cmap(frac)
        scale.append([frac, f"rgb({int(r * 255)}, {int(g * 255)}, {int(b * 255)})"])
    return scale

RAIN_SCALE = cmocean_to_plotly(cmocean.cm.rain)
TEMPO_SCALE = cmocean_to_plotly(cmocean.cm.tempo)

# Szűrők
city_selector = pn.widgets.Select(
    name="Kiválasztott város",
    options=CITIES,
    value="Debrecen",
)
season_selector = pn.widgets.RadioButtonGroup(
    name="Évszak szűrő",
    options=SEASONS,
    value="Összes",
    button_type="primary",
)
start_date_picker = pn.widgets.DatePicker(
    name="Kezdő dátum",
    start=MIN_DATE,
    end=MAX_DATE,
    value=MIN_DATE,
)
end_date_picker = pn.widgets.DatePicker(
    name="Záró dátum",
    start=MIN_DATE,
    end=MAX_DATE,
    value=MAX_DATE,
)

reset_counter = pn.widgets.IntInput(value=0, visible=False)
reset_btn = pn.widgets.Button(
    name="Minden szűrő és nagyítás alaphelyzetbe",
    button_type="warning",
)

def reset_filters(event):
    city_selector.value = "Debrecen"
    season_selector.value = "Összes"
    start_date_picker.value = MIN_DATE
    end_date_picker.value = MAX_DATE
    spatial_metric_selector.value = "Összes csapadék (mm)"
    heatmap_mode.value = "Csapadék valószínűsége (%)"
    raincloud_scale.value = "Lineáris skála (mm/nap)"
    wind_filter_mode.value = "Csak csapadékos órák (≥0.1 mm)"
    anomaly_mode.value = "Havi csapadékösszeg (mm)"
    table_search.value = ""
    table_min_precip.value = 1.0
    reset_counter.value += 1

reset_btn.on_click(reset_filters)

# Lokális Diagram-kapcsolók
spatial_metric_selector = pn.widgets.Select(
    name="Térképi mutató",
    options=list(SPATIAL_METRICS.keys()),
    value="Összes csapadék (mm)",
    width=280,
)
heatmap_mode = pn.widgets.RadioButtonGroup(
    name="Hőtérkép nézet",
    options=["Csapadék valószínűsége (%)", "Átlagos intenzitás (mm/óra)"],
    value="Csapadék valószínűsége (%)",
    button_type="default",
)
raincloud_scale = pn.widgets.RadioButtonGroup(
    name="Eloszlás skálája",
    options=["Lineáris skála (mm/nap)", "Logaritmikus skála"],
    value="Lineáris skála (mm/nap)",
)
wind_filter_mode = pn.widgets.RadioButtonGroup(
    name="Szélrózsa szűrés",
    options=["Csak csapadékos órák (≥0.1 mm)", "Összes óra"],
    value="Csak csapadékos órák (≥0.1 mm)",
)
anomaly_mode = pn.widgets.RadioButtonGroup(
    name="Havi nézet",
    options=["Havi csapadékösszeg (mm)", "Havi csapadékeltérés (%)"],
    value="Havi csapadékösszeg (mm)",
)
table_search = pn.widgets.TextInput(
    name="Keresés dátumra vagy évszakra (pl. 2024-07 vagy Nyár)",
    placeholder="Dátum vagy évszakot...",
    width=320,
)
table_min_precip = pn.widgets.FloatInput(
    name="Min. napi csapadék (mm)",
    value=1.0,
    step=1.0,
    start=0.0,
    width=180,
)

def resolve_dates(start_val, end_val):
    s = pd.to_datetime(start_val) if start_val else pd.to_datetime(MIN_DATE)
    e = pd.to_datetime(end_val) if end_val else pd.to_datetime(MAX_DATE)
    if s > e:
        s, e = e, s
    return s, e

def filter_daily(season, start_val, end_val, selected_cities=None):
    start_dt, end_dt = resolve_dates(start_val, end_val)
    mask = (daily_df["date_dt"] >= start_dt) & (daily_df["date_dt"] <= end_dt)
    if season != "Összes":
        mask &= daily_df["season"] == season
    if selected_cities:
        mask &= daily_df["city"].isin(selected_cities)
    return daily_df.loc[mask]

def filter_hourly(season, start_val, end_val, selected_cities=None):
    start_dt, end_dt = resolve_dates(start_val, end_val)
    mask = (hourly_df["date_dt"] >= start_dt) & (hourly_df["date_dt"] <= end_dt)
    if season != "Összes":
        mask &= hourly_df["season"] == season
    if selected_cities:
        mask &= hourly_df["city"].isin(selected_cities)
    return hourly_df.loc[mask]

# 1. Összesítő kártyák
@pn.depends(city_selector, season_selector, start_date_picker, end_date_picker)
def kpi_row(city, season, start_val, end_val):
    sub = filter_daily(season, start_val, end_val, [city])
    if sub.empty:
        return pn.pane.Markdown("### Nincs adat a kiválasztott szűrőkre.")

    total_p = sub["daily_precip"].sum()
    wet_days = int(sub["is_wet_day"].sum())
    wet_ratio = wet_days / len(sub) * 100
    max_p = sub["daily_precip"].max()
    max_date = sub.loc[sub["daily_precip"].idxmax(), "date"]
    max_dry = int(sub["dry_spell_days"].max())

    style = {
        "background": "#f8fafc",
        "border-left": "4px solid #0369a1",
        "padding": "10px 14px",
        "border-radius": "6px",
    }
    return pn.Row(
        pn.pane.Markdown(f"**Összes csapadék ({city})**\n## {total_p:.0f} mm", styles=style),
        pn.pane.Markdown(f"**Csapadékos napok (≥1 mm)**\n## {wet_days} nap ({wet_ratio:.1f}%)", styles=style),
        pn.pane.Markdown(f"**Max. napi csapadék**\n## {max_p:.1f} mm ({max_date})", styles=style),
        pn.pane.Markdown(f"**Leghosszabb száraz időszak**\n## {max_dry} nap", styles=style),
    )

map_pane = pn.pane.Plotly(height=410)

def on_map_click(event):
    if not event.new or "points" not in event.new:
        return
    pt = event.new["points"][0]
    clicked_city = pt["customdata"][0] if pt.get("customdata") else pt.get("hovertext")
    if clicked_city in CITIES and clicked_city != city_selector.value:
        city_selector.value = clicked_city

map_pane.param.watch(on_map_click, "click_data")

@pn.depends(
    city_selector,
    season_selector,
    spatial_metric_selector,
    start_date_picker,
    end_date_picker,
    reset_counter,
    watch=True,
)

def update_map_view(active_city, season, metric_label, start_val, end_val, rev):
    col, agg_fn, unit, crange = SPATIAL_METRICS[metric_label]
    sub = filter_daily(season, start_val, end_val)
    if sub.empty:
        return

    agg = (
        sub.groupby(["city", "region", "lat", "lon"], as_index=False)
        .agg(
            metric_val=(col, agg_fn),
            total_precip=("daily_precip", "sum"),
            wet_days=("is_wet_day", "sum"),
            total_days=("date", "count"),
            max_daily=("daily_precip", "max"),
        )
    )
    agg["wet_pct"] = agg["wet_days"] / agg["total_days"] * 100
    agg["label"] = agg.apply(
        lambda r: f"{'★ ' if r['city'] == active_city else ''}{r['city']}<br>({r['metric_val']:.1f} {unit})",
        axis=1,
    )

    text_positions = {
        "Győr": "top center",
        "Budapest": "top center",
        "Debrecen": "bottom center",
        "Zalaegerszeg": "bottom center",
        "Pécs": "bottom center",
        "Szeged": "bottom center",
    }
    positions = [text_positions.get(c, "top center") for c in agg["city"]]

    fig = px.scatter_geo(
        agg,
        lat="lat",
        lon="lon",
        color="metric_val",
        size="wet_pct",
        hover_name="city",
        custom_data=["city"],
        range_color=crange if season == "Összes" else None,
        labels={
            "metric_val": metric_label,
            "wet_pct": "Csapadékos napok aránya (%)",
            "total_precip": "Összes csapadék (mm)",
            "max_daily": "Max. napi csapadék (mm)",
            "region": "Tájegység",
        },
        hover_data={
            "region": True,
            "metric_val": ":.1f",
            "wet_pct": ":.1f",
            "total_precip": ":.0f",
            "max_daily": ":.1f",
            "lat": False,
            "lon": False,
            "label": False,
        },
        text="label",
        color_continuous_scale=RAIN_SCALE,
        size_max=25,
        opacity=0.95,
        title=f"Térbeli csapadékeloszlás: {metric_label}",
    )
    fig.update_traces(
        textposition=positions,
        textfont=dict(size=11, color="#0f172a"),
        marker=dict(line=dict(width=1.5, color="#0f172a")),
    )
    fig.update_geos(
        scope="europe",
        center={"lat": 47.15, "lon": 19.3},
        projection_scale=12.5,
        showcountries=True,
        countrycolor="#94a3b8",
        showland=True,
        landcolor="#f1f5f9",
        showlakes=True,
        lakecolor="#bae6fd",
    )
    fig.update_coloraxes(colorbar=dict(title=unit, tickformat=".0f", len=0.85))
    fig.update_layout(
        height=410,
        uirevision=rev,
        geo=dict(uirevision=rev),
        margin=dict(l=10, r=45, t=45, b=35),
    )
    map_pane.object = fig

update_map_view(
    city_selector.value,
    season_selector.value,
    spatial_metric_selector.value,
    start_date_picker.value,
    end_date_picker.value,
    reset_counter.value,
)

# 3. 2D Hőtérkép
@pn.depends(city_selector, heatmap_mode, start_date_picker, end_date_picker, reset_counter)
def convective_heatmap(city, mode, start_val, end_val, rev):
    sub = filter_hourly("Összes", start_val, end_val, [city])
    if sub.empty:
        return pn.pane.Markdown("### Nincs adat a kiválasztott időszakra.")

    if mode == "Csapadék valószínűsége (%)":
        piv = sub.pivot_table(index="hour", columns="month", values="is_wet_hour", aggfunc="mean") * 100
        unit = "%"
        fmt = ".1f"
    else:
        piv = sub.pivot_table(index="hour", columns="month", values="precipitation", aggfunc="mean")
        unit = "mm/óra"
        fmt = ".2f"

    cols = [MONTH_NAMES[m - 1] for m in piv.columns]

    fig = go.Figure(
        data=go.Heatmap(
            z=piv.values,
            x=cols,
            y=piv.index,
            colorscale=TEMPO_SCALE,
            colorbar=dict(title=unit, tickformat=fmt),
            hovertemplate=f"Hónap: %{{x}}<br>Óra: %{{y}}:00<br>{mode}: %{{z:{fmt}}}<extra></extra>",
        )
    )
    fig.update_layout(
        title=f"{city}: Napszakos és havi csapadékmintázat",
        xaxis_title="Hónap",
        yaxis_title="Napszak (0–23 óra)",
        height=410,
        uirevision=rev,
        margin=dict(l=40, r=20, t=45, b=40),
    )
    return pn.pane.Plotly(fig)

# 4. Összes város összehasonlítása
@pn.depends(city_selector, season_selector, raincloud_scale, start_date_picker, end_date_picker, reset_counter)
def city_comparison_box(active_city, season, scale_mode, start_val, end_val, rev):
    sub = filter_daily(season, start_val, end_val)
    wet_sub = sub[sub["is_wet_day"]].copy()

    is_log = scale_mode != "Lineáris skála (mm/nap)"
    x_col = "daily_precip_log1p" if is_log else "daily_precip"
    x_label = "Logaritmikus napi csapadékösszeg [ln(1 + mm)]" if is_log else "Napi csapadékösszeg (mm) – csak ≥1 mm napok"

    fig = go.Figure()

    for city in sorted(CITIES, reverse=True):
        city_df = wet_sub[wet_sub["city"] == city]
        if city_df.empty:
            continue
        is_active = city == active_city
        color = "#0369a1" if is_active else "#64748b"
        med_val = city_df["daily_precip"].median()
        p90_val = city_df["daily_precip"].quantile(0.90)
        prefix = "★ " if is_active else ""
        label_y = (
            f"<b>{prefix}{city}</b><br>"
            f"<span style='font-size:10px;color:#475569'>Medián: {med_val:.1f} mm | 90. perc.: {p90_val:.1f} mm</span>"
        )

        fig.add_trace(
            go.Box(
                x=city_df[x_col],
                y=[label_y] * len(city_df),
                name=city,
                orientation="h",
                boxpoints="all",
                jitter=0.35,
                pointpos=-1.6,
                marker=dict(size=5, opacity=0.6 if is_active else 0.35, color=color),
                line=dict(color=color, width=2.2 if is_active else 1.4),
                fillcolor="rgba(3, 105, 161, 0.15)" if is_active else "rgba(255,255,255,0.6)",
                customdata=city_df[["date", "daily_precip"]].values,
                hovertemplate=(
                    f"<b>{city}</b><br>"
                    "Dátum: %{customdata[0]}<br>"
                    "Csapadék: %{customdata[1]:.1f} mm<extra></extra>"
                ),
            )
        )

    fig.update_layout(
        title=f"Esős napok (≥1 mm) eloszlása városonként ({season})",
        xaxis_title=x_label,
        yaxis_title="",
        showlegend=False,
        height=430,
        uirevision=rev,
        margin=dict(l=165, r=20, t=50, b=70),
        annotations=[
            dict(
                text="Doboz: középső 50% (Q1–Q3) | Függőleges vonal: medián | Kiemelve: kiválasztott város",
                xref="paper",
                yref="paper",
                x=0.5,
                y=-0.22,
                showarrow=False,
                font=dict(size=11, color="#475569"),
            )
        ],
    )
    return pn.pane.Plotly(fig)

# 5. Csapadékhozó Szélrózsa, Poláris diagram
@pn.depends(city_selector, season_selector, wind_filter_mode, start_date_picker, end_date_picker, reset_counter)
def wet_wind_rose(city, season, mode, start_val, end_val, rev):
    sub = filter_hourly(season, start_val, end_val, [city])
    if mode == "Csak csapadékos órák (≥0.1 mm)":
        sub = sub[sub["is_wet_hour"] == 1]

    dir_order = ["É", "ÉK", "K", "DK", "D", "DNy", "Ny", "ÉNy"]
    if sub.empty:
        return pn.pane.Markdown("### Nincs csapadékos óra a kiválasztott időszakban.")

    grouped = (
        sub.groupby(["wind_dir_cardinal", "precip_intensity_cat"], observed=False)
        .size()
        .reset_index(name="count")
    )
    grouped["pct"] = grouped["count"] / len(sub) * 100

    # A kategória feliratok egységesítése mm/óra formátumra
    cat_rename = {
        "Száraz (<0.1 mm/h)": "Száraz (<0.1 mm/óra)",
        "Gyenge / szitálás (0.1–1.0 mm/h)": "Gyenge / szitálás (0.1–1.0 mm/óra)",
        "Mérsékelt eső (1.0–5.0 mm/h)": "Mérsékelt eső (1.0–5.0 mm/óra)",
        "Intenzív / záporos (>5.0 mm/h)": "Intenzív / záporos (>5.0 mm/óra)",
    }
    grouped["precip_intensity_cat"] = grouped["precip_intensity_cat"].astype(str).replace(cat_rename)
    cat_order = list(cat_rename.values())

    fig = px.bar_polar(
        grouped,
        r="pct",
        theta="wind_dir_cardinal",
        color="precip_intensity_cat",
        category_orders={
            "wind_dir_cardinal": dir_order,
            "precip_intensity_cat": cat_order,
        },
        color_discrete_sequence=["#94a3b8", "#38bdf8", "#0284c7", "#1e3a8a"],
        labels={
            "pct": "Gyakoriság (%)",
            "wind_dir_cardinal": "Szélirány",
            "precip_intensity_cat": "Csapadékintenzitás",
            "count": "Órák száma",
        },
        hover_data={"pct": ":.1f", "count": True},
        title=f"{city}: Szélirány és csapadékintenzitás ({season})",
    )
    fig.update_layout(
        height=430,
        uirevision=rev,
        polar=dict(uirevision=rev),
        margin=dict(l=30, r=30, t=50, b=30),
        legend=dict(title="Intenzitás", font=dict(size=10)),
    )
    return pn.pane.Plotly(fig)


# 6. Évek közötti összevetés
@pn.depends(city_selector, anomaly_mode, reset_counter)
def monthly_interannual_chart(city, mode, rev):
    sub = monthly_df[monthly_df["city"] == city].copy()
    sub["month_name"] = sub["month"].apply(lambda m: MONTH_NAMES[m - 1])
    sub["year_str"] = sub["year"].astype(str)

    if mode == "Havi csapadékösszeg (mm)":
        fig = px.bar(
            sub,
            x="month_name",
            y="daily_precip",
            color="year_str",
            barmode="group",
            color_discrete_sequence=["#94a3b8", "#0284c7", "#0f172a"],
            labels={
                "month_name": "Hónap",
                "daily_precip": "Havi csapadékösszeg (mm)",
                "year_str": "Év",
            },
            title=f"{city}: Havi csapadékösszegek alakulása évenként (2023–2025)",
        )
    else:
        fig = px.bar(
            sub,
            x="month_name",
            y="precip_anomaly_pct",
            color="year_str",
            barmode="group",
            color_discrete_sequence=["#94a3b8", "#0284c7", "#0f172a"],
            labels={
                "month_name": "Hónap",
                "precip_anomaly_pct": "Eltérés a 3 éves havi átlagtól (%)",
                "year_str": "Év",
            },
            title=f"{city}: Havi csapadékeltérés (%) a 3 éves átlaghoz képest",
        )
        fig.add_hline(y=0, line_dash="solid", line_color="#334155")

    fig.update_layout(height=400, uirevision=rev, margin=dict(l=40, r=20, t=50, b=40))
    return pn.pane.Plotly(fig)

# 7. Légköri előrejelző változók állapottér
@pn.depends(city_selector, season_selector, start_date_picker, end_date_picker, reset_counter)
def predictor_phase_space(city, season, start_val, end_val, rev):
    sub = filter_hourly(season, start_val, end_val, [city])
    if sub.empty:
        return pn.pane.Markdown("### Nincs adat a kiválasztott időszakra.")
    wet = sub[sub["is_wet_hour"] == 1]
    dry = sub[sub["is_wet_hour"] == 0]

    if len(dry) > 1500:
        dry = dry.sample(1500, random_state=42)
    if len(wet) > 1500:
        wet = wet.sample(1500, random_state=42)
    plot_df = pd.concat([dry, wet], ignore_index=True).sort_values("precipitation")

    fig = px.scatter(
        plot_df,
        x="dew_point_depression",
        y="pressure_tendency_3h",
        color="precipitation",
        size="cloud_cover",
        size_max=13,
        opacity=0.75,
        color_continuous_scale=RAIN_SCALE,
        range_color=[0, 5],
        hover_data={
            "time": True,
            "precipitation": ":.1f",
            "dew_point_depression": ":.1f",
            "pressure_tendency_3h": ":.1f",
            "cloud_cover": ":.0f",
            "relative_humidity_2m": ":.0f",
        },
        title=f"{city}: Légköri előrejelző változók állapottér ({season})",
        labels={
            "time": "Időpont",
            "dew_point_depression": "Harmatpont-különbség T − Td (°C)",
            "pressure_tendency_3h": "3 órás légnyomásváltozás (hPa)",
            "precipitation": "Csapadék (mm/óra)",
            "cloud_cover": "Felhőzet (%)",
            "relative_humidity_2m": "Relatív páratartalom (%)",
        },
    )
    fig.add_hline(y=0, line_dash="dash", line_color="#64748b", annotation_text="Változatlan légnyomás (0 hPa)")
    fig.add_vline(x=2.0, line_dash="dash", line_color="#0284c7", annotation_text="Telítettségközeli tartomány (<2 °C)")
    fig.update_layout(height=400, uirevision=rev, margin=dict(l=40, r=20, t=50, b=40))
    return pn.pane.Plotly(fig)

# 8. Kereshető és rendezhető napi csapadéknapló
@pn.depends(city_selector, season_selector, start_date_picker, end_date_picker, table_search, table_min_precip)
def events_table(city, season, start_val, end_val, query, min_mm):
    sub = filter_daily(season, start_val, end_val, [city]).copy()
    if min_mm is not None:
        sub = sub[sub["daily_precip"] >= min_mm]

    sub["date_str"] = sub["date"].astype(str)
    if query and query.strip():
        q = query.strip().lower()
        sub = sub[
            sub["date_str"].str.lower().str.contains(q)
            | sub["season"].str.lower().str.contains(q)
        ]

    view_df = (
        sub[[
            "date_str", "season", "daily_precip", "daily_rain", "daily_snow",
            "max_hourly_precip", "wet_hours", "mean_dew_dep", "min_pressure", "mean_cloud"
        ]]
        .sort_values("daily_precip", ascending=False)
        .rename(columns={
            "date_str": "Dátum",
            "season": "Évszak",
            "daily_precip": "Összcsapadék (mm)",
            "daily_rain": "Eső (mm)",
            "daily_snow": "Hó (cm)",
            "max_hourly_precip": "Max. órás intenzitás (mm/óra)",
            "wet_hours": "Csapadékos órák",
            "mean_dew_dep": "Átl. T−Td (°C)",
            "min_pressure": "Min. légnyomás (hPa)",
            "mean_cloud": "Átl. felhőzet (%)",
        })
    )
    return pn.widgets.Tabulator(
        view_df,
        pagination="local",
        page_size=12,
        sizing_mode="stretch_width",
        disabled=True,
    )


# Felület elrendezése
sidebar = [
    pn.pane.Markdown("### Általános szűrők"),
    city_selector,
    season_selector,
    start_date_picker,
    end_date_picker,
    reset_btn,
    pn.layout.Divider(),
    pn.pane.Markdown(
        "**Adatforrás:** Open-Meteo történeti időjárási adatbázis (ERA5 újraelemzés, 2023–2025)\n\n"
        "**Könyvtárak (PyViz.org):** Panel, Plotly, cmocean, Tabulator\n\n"
        "**Készítette:** Turi Lajos"
    ),
]

tab1_overview = pn.Column(
    pn.Row(
        pn.Column(spatial_metric_selector, map_pane),
        pn.Column(heatmap_mode, convective_heatmap),
    ),
    pn.Row(
        pn.Column(raincloud_scale, city_comparison_box),
        pn.Column(wind_filter_mode, wet_wind_rose),
    ),
)

tab2_modeling = pn.Column(
    pn.Row(
        pn.Column(anomaly_mode, monthly_interannual_chart),
        pn.Column(pn.pane.Markdown("**Fizikai előrejelző változók kapcsolata**"), predictor_phase_space),
    ),
    pn.layout.Divider(),
    pn.pane.Markdown("### Kereshető napi csapadékesemény-napló"),
    pn.Row(table_search, table_min_precip),
    events_table,
)

tabs = pn.Tabs(
    ("1. Tér- és időbeli feltárás", tab1_overview),
    ("2. Éves eltérések, előrejelző változók és kereshető napló", tab2_modeling),
)

template = pn.template.FastListTemplate(
    title="Magyarországi Csapadékviszonyok Feltárása (2023–2025)",
    sidebar=sidebar,
    sidebar_width=310,
    main=[kpi_row, tabs],
    accent_base_color="#0369a1",
    header_background="#0f172a",
)

template.servable()