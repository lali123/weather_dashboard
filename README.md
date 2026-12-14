# Magyarországi Csapadékviszonyok Feltárása (2023–2025)

Interaktív, webalapú adatvizualizációs dashboard a magyarországi csapadékeloszlás, csapadékintenzitás és a légköri előrejelző változók feltárására 6 hazai mérőállomás (Debrecen, Budapest, Szeged, Pécs, Győr, Zalaegerszeg) 2023–2025 közötti órás és napi idősorai alapján.

A projekt a Debreceni Egyetem Informatikai Karának **Adatvizualizációs módszerek** kurzusára készült, szakmai fókuszában pedig kapcsolódik a *"Csapadékösszeg előrejelzések utófeldolgozása statisztikai és gépi tanuló modellek segítségével"* című diplomamunka témájához.

---

## Főbb funkciók és vizualizációk

A felület két logikai fülre bontva, összesen 7 összekapcsolt nézeten keresztül támogatja az adatok feltárását:

### 1. Tér- és időbeli feltárás
* **Összesítő mutatókártyák (KPI):** Összcsapadék (mm), WMO szerinti csapadékos napok ($\ge 1{,}0\text{ mm}$) száma és aránya, napi csapadékmaximum dátummal, valamint a leghosszabb csapadékmentes időszak hossza.
* **Interaktív térképes áttekintés (kattintásos kereszt-szűréssel):** A 6 állomás térbeli összehasonlítása rögzített színskálával és kör-méretezéssel. Bármelyik városra kattintva a teljes dashboard arra az állomásra szűr.
* **Napszakos és havi csapadékmintázat (2D hőtérkép):** A csapadék-előfordulási valószínűség (%) és az átlagos csapadékintenzitás ($\text{mm/óra}$) összevetése 24 órás és 12 hónapos bontásban (elkülönítve a nyári délutáni konvektív záporokat és a téli frontális csapadékot).
* **Esős napok hozam-eloszlása (vízszintes dobozdiagram + egyedi napi pontok):** Kizárólag a csapadékos napokra ($\ge 1{,}0\text{ mm}$) szűrve hasonlítja össze a városokat lineáris és logaritmikus ($\ln(1 + \text{mm})$) skálán, kiírva a mediánt és a 90. percentilist.
* **Csapadékhozó szélrózsa (poláris diagram):** A szélirányok gyakorisága és a csapadékintenzitási kategóriák megoszlása az összes órára vagy kizárólag a csapadékos órákra ($\ge 0{,}1\text{ mm}$) szűrve.

### 2. Éves eltérések, előrejelző változók és eseménynapló
* **Évek közötti havi összevetés:** Havi csapadékösszegek ($\text{mm}$) és a 3 éves átlagtól vett százalékos eltérések (2023–2025).
* **Légköri előrejelző változók állapottér:** Négyváltozós szórásdiagram a harmatpont-különbség ($T - T_d$), a 3 órás légnyomásváltozás ($\Delta P_{3h}$), a felhőzet (%) és a csapadékintenzitás ($\text{mm/óra}$) összefüggéséről.
* **Kereshető napi csapadéknapló (`Tabulator`):** Dátumra, évszakra és minimális napi csapadékösszegre szűrhető, rendezhető eseménytáblázat.

---

## Technológiák és adatforrás

* **Adatforrás:** [Open-Meteo Historical Weather API](https://open-meteo.com/) (ERA5 újraelemzés, 2023. 01. 01. – 2025. 12. 31., órás felbontás)
* **Vizualizáció és felület (HoloViz / PyViz):** `panel`, `plotly`, `cmocean` (perceptuálisan egyenletes tudományos színskálák), `Tabulator`
* **Adatfeldolgozás:** `pandas`, `numpy`, `pyarrow` (`.parquet` oszlopos tárolás)

---

## Projekt felépítése

```text
weather_dashboard/
├── prepare_data.py      # Adatletöltés, adattisztítás és meteorológiai jellemzők számítása
├── app.py               # Reaktív HoloViz Panel + Plotly dashboard alkalmazás
├── requirements.txt     # Szükséges Python csomagok
└── data/                # Generált Parquet állományok (futtatás után jönnek létre)
    ├── weather_hourly_precip.parquet
    ├── weather_daily_precip.parquet
    └── weather_monthly_precip.parquet
