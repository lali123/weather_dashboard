# Magyarországi Csapadékviszonyok Feltárása (2023–2025)

Interaktív adatvizualizációs dashboard 6 magyarországi állomás (Debrecen, Budapest, Szeged, Pécs, Győr, Zalaegerszeg) 2023–2025 közötti csapadék- és légköri adatainak elemzéséhez. Készült a Debreceni Egyetem **Adatvizualizációs módszerek** kurzusára.

## Vizualizációk

* **1. Tér- és időbeli feltárás:**
  * Összesítő mutatókártyák (összcsapadék, csapadékos napok aránya, napi maximum, leghosszabb száraz időszak)
  * Interaktív térkép kattintásos városszűréssel
  * Napszakos és havi hőtérkép (csapadék-valószínűség és átlagos intenzitás)
  * Esős napok ($\ge 1\text{ mm}$) eloszlása városonként (lineáris és logaritmikus skálán)
  * Csapadékhozó szélrózsa intenzitás-kategóriákkal
* **2. Éves eltérések, előrejelző változók és eseménynapló:**
  * Havi csapadékösszegek és a 3 éves átlagtól vett eltérések (2023–2025)
  * Légköri előrejelző változók állapottér ($T - T_d$, 3 órás légnyomásváltozás, felhőzet, csapadék)
  * Kereshető és rendezhető napi csapadéknapló (`Tabulator`)

## Technológiák és adatforrás

* **Adatforrás:** Open-Meteo Historical Weather API (ERA5, 2023–2025)
* **Eszközök:** Python, HoloViz Panel, Plotly, cmocean, Tabulator, Pandas, Parquet

1. **Virtuális környezet létrehozása, aktiválása és a függőségek telepítése:**
     ```bash
     pip install -r requirements.txt
     ```

2. **Adatok letöltése és előfeldolgozása** *(ha a `data/` mappa még nem tartalmazza a `.parquet` fájlokat)*:
   ```bash
   python prepare_data.py
   ```

3. **Dashboard elindítása:**
   ```bash
   panel serve app.py --show
   ```
   *(Alternatív indítás: `python -m panel serve app.py --show`)*  
   Az alkalmazás a `http://localhost:5006/app` címen nyílik meg a böngészőben.


   
## Projekt felépítése

```text
weather_dashboard/
├── prepare_data.py      # Adatletöltés és előfeldolgozás
├── app.py               # Panel + Plotly dashboard
├── requirements.txt     # Függőségek
└── data/                # Generált Parquet fájlok
