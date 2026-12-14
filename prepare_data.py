import os
import requests
import numpy as np
import pandas as pd

STATIONS = {
    "Debrecen": {"lat": 47.5316, "lon": 21.6273, "region": "Alföld (ÉK)"},
    "Budapest": {"lat": 47.4979, "lon": 19.0402, "region": "Közép-Magyarország"},
    "Szeged":   {"lat": 46.2530, "lon": 20.1414, "region": "Alföld (D)"},
    "Pécs":     {"lat": 46.0727, "lon": 18.2323, "region": "Dél-Dunántúl"},
    "Győr":     {"lat": 47.6875, "lon": 17.6504, "region": "Kisalföld"},
    "Zalaegerszeg": {"lat": 46.8417, "lon": 16.8416, "region": "Nyugat-Dunántúl"},
}

START_DATE = "2023-01-01"
END_DATE = "2025-12-31"

def fetch_station_data(city: str, meta: dict) -> pd.DataFrame:
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": meta["lat"],
        "longitude": meta["lon"],
        "start_date": START_DATE,
        "end_date": END_DATE,
        "hourly": [
            "precipitation",
            "rain",
            "snowfall",
            "temperature_2m",
            "relative_humidity_2m",
            "dew_point_2m",
            "surface_pressure",
            "cloud_cover",
            "wind_speed_10m",
            "wind_direction_10m",
        ],
        "timezone": "Europe/Budapest",
    }
    resp = requests.get(url, params=params, timeout=30)
    resp.raise_for_status()
    payload = resp.json()["hourly"]

    df = pd.DataFrame(payload)
    df["city"] = city
    df["lat"] = meta["lat"]
    df["lon"] = meta["lon"]
    df["region"] = meta["region"]
    return df

def classify_wind_direction(deg: pd.Series) -> pd.Series:
    dirs = ["É", "ÉK", "K", "DK", "D", "DNy", "Ny", "ÉNy"]
    idx = np.floor(((deg + 22.5) % 360) / 45).astype(int)
    return pd.Series([dirs[i] for i in idx], index=deg.index)

def classify_precip_intensity(mm_h: pd.Series) -> pd.Series:
    bins = [-0.01, 0.09, 1.0, 5.0, 500.0]
    labels = [
        "Száraz (<0.1 mm/h)",
        "Gyenge / szitálás (0.1–1.0 mm/h)",
        "Mérsékelt eső (1.0–5.0 mm/h)",
        "Intenzív / záporos (>5.0 mm/h)",
    ]
    return pd.cut(mm_h, bins=bins, labels=labels)

def get_season(month: pd.Series) -> pd.Series:
    season_map = {
        12: "Tél", 1: "Tél", 2: "Tél",
        3: "Tavasz", 4: "Tavasz", 5: "Tavasz",
        6: "Nyár", 7: "Nyár", 8: "Nyár",
        9: "Ősz", 10: "Ősz", 11: "Ősz",
    }
    return month.map(season_map)

def compute_dry_spell_days(daily_df: pd.DataFrame) -> pd.Series:
    """Egymást követő száraz napok (< 1.0 mm) számlálója városonként."""
    dry_spells = []
    for _, grp in daily_df.groupby("city", sort=False):
        count = 0
        for is_wet in grp["is_wet_day"]:
            count = 0 if is_wet else count + 1
            dry_spells.append(count)
    return pd.Series(dry_spells, index=daily_df.index)

def main():
    os.makedirs("data", exist_ok=True)
    frames = []

    for city, meta in STATIONS.items():
        print(f"Letöltés: {city}...")
        frames.append(fetch_station_data(city, meta))

    df = pd.concat(frames, ignore_index=True)
    df["time"] = pd.to_datetime(df["time"])
    df = df.sort_values(["city", "time"]).reset_index(drop=True)

    # 1. Hiányzó értékek kezelése
    precip_cols = ["precipitation", "rain", "snowfall"]
    df[precip_cols] = df[precip_cols].fillna(0.0)

    cont_cols = [
        "temperature_2m", "relative_humidity_2m", "dew_point_2m",
        "surface_pressure", "cloud_cover", "wind_speed_10m", "wind_direction_10m"
    ]
    df[cont_cols] = df.groupby("city")[cont_cols].transform(
        lambda s: s.interpolate(method="linear", limit=6).bfill().ffill()
    )

    # 2. Időbeli és meteorológiai prediktorok
    df["year"] = df["time"].dt.year
    df["month"] = df["time"].dt.month
    df["hour"] = df["time"].dt.hour
    df["date"] = df["time"].dt.date
    df["season"] = get_season(df["month"])

    # Harmatpont-különbség (T - Td)
    df["dew_point_depression"] = (df["temperature_2m"] - df["dew_point_2m"]).clip(lower=0.0)

    # 3 órás légnyomásváltozás
    df["pressure_tendency_3h"] = df.groupby("city")["surface_pressure"].diff(3).fillna(0.0)

    # Órás csapadékjelző és intenzitás-kategória
    df["is_wet_hour"] = (df["precipitation"] >= 0.1).astype(int)
    df["precip_intensity_cat"] = classify_precip_intensity(df["precipitation"])
    df["wind_dir_cardinal"] = classify_wind_direction(df["wind_direction_10m"])

    # 3. Napi aggregáció és WMO csapadékos nap küszöb (>= 1.0 mm)
    daily = (
        df.groupby(["city", "region", "lat", "lon", "date", "year", "month", "season"], as_index=False)
        .agg(
            daily_precip=("precipitation", "sum"),
            daily_rain=("rain", "sum"),
            daily_snow=("snowfall", "sum"),
            max_hourly_precip=("precipitation", "max"),
            wet_hours=("is_wet_hour", "sum"),
            mean_dew_dep=("dew_point_depression", "mean"),
            min_pressure=("surface_pressure", "min"),
            mean_cloud=("cloud_cover", "mean"),
        )
        .sort_values(["city", "date"])
        .reset_index(drop=True)
    )
    daily["is_wet_day"] = daily["daily_precip"] >= 1.0
    daily["daily_precip_log1p"] = np.log1p(daily["daily_precip"])
    daily["dry_spell_days"] = compute_dry_spell_days(daily)

    # Havi klimatológiai csapadék-anomália (%)
    monthly_totals = daily.groupby(["city", "year", "month"], as_index=False)["daily_precip"].sum()
    monthly_clim = monthly_totals.groupby(["city", "month"])["daily_precip"].transform("mean")
    monthly_totals["precip_anomaly_pct"] = (
        (monthly_totals["daily_precip"] - monthly_clim) / monthly_clim.replace(0, np.nan) * 100
    ).fillna(0.0)

    df.to_parquet("data/weather_hourly_precip.parquet", index=False)
    daily.to_parquet("data/weather_daily_precip.parquet", index=False)
    monthly_totals.to_parquet("data/weather_monthly_precip.parquet", index=False)
    print(f"Kész! Órás sorok: {len(df):,}, Napi sorok: {len(daily):,}")


if __name__ == "__main__":
    main()