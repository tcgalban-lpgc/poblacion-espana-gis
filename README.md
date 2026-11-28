# Geospatial & Demographic Analysis: Foreign-Born Population in Spain (2021–2026)

Data analytics and geospatial visualization project exploring the territorial evolution of the foreign-born resident population across Spain's Autonomous Communities and countries of birth between 2021 and 2026.

## 📊 Interactive Dashboard
Explore the interactive choropleth map and country-of-origin charts directly in your browser (desktop & mobile):
👉 **[Open Interactive Dashboard](https://tcgalban-lpgc.github.io/poblacion-espana-gis/)**

## 🔍 Key Insights
* **Relative growth vs. absolute volume:** Regions like Asturias (+54.9%) and Castilla y León (+54.0%) lead in percentage growth due to a smaller baseline, while Catalonia (+575,480), Comunitat Valenciana (+493,086), and Madrid (+471,041) absorb the largest absolute population increase.
* **Demographic share (2026):** Illes Balears (29.6%), Catalonia (26.2%), Comunitat Valenciana (25.7%), Madrid (25.7%), and Canary Islands (24.3%) record the highest share of foreign-born residents relative to total population.
* **Regional diversity by origin:** Strong presence of European origins (UK, Germany, Italy) in island and Mediterranean regions alongside Latin American (Colombia, Venezuela, Peru) and North African (Morocco) communities across the mainland.

## 🛠️ Tech Stack & ETL Pipeline
* **Data Extraction & Cleaning:** `Python` (`Pandas`, `Requests`) automated from Spain's National Statistics Institute (**INE - Annual Population Census**).
* **Geospatial Processing:** `GeoPandas`, CRS reprojection (`EPSG:4326` / `EPSG:25830`), and spatial join with official administrative boundaries from Spain's National Geographic Institute (**IGN - BDDAE**).
* **Visualization & Web Mapping:** `Plotly` (cross-filtered interactive map and charts) and `Matplotlib`.

## 📁 Project Structure
* `descargar_datos.py`: Automated data extraction from INE.
* `analizar_crecimiento.py`: Data cleaning, hierarchical filtering, and growth metrics (2021–2026).
* `mapa_crecimiento_total.py`: GeoPackage export and static choropleth map with Canary Islands inset.
* `analisis_origen_ccaa.py`: Identification of leading and fastest-growing countries of birth per region.
* `dashboard_interactivo.py`: Generation of the interactive cross-filtered web dashboard (`index.html`).
