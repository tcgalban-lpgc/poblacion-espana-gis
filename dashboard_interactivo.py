import json
import pandas as pd
import geopandas as gpd
import plotly.express as px
import plotly.graph_objects as go

# 1. Cargar y limpiar datos del INE
df = pd.read_csv("datos/poblacion_ccaa_nacionalidad.csv", encoding="utf-8-sig", low_memory=False)
df["Total"] = pd.to_numeric(
    df["Total"].astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
    errors="coerce"
)

# Filtrar nivel CCAA (sin provincias) y ambos sexos
df_ccaa = df[
    df["Comunidades y Ciudades Autónomas"].notna() &
    df["Provincias"].isna() &
    (df["Sexo"] == "Total") &
    (df["Nacionalidad"] == "Total")
].copy()

df_ccaa[["cod_ccaa", "nombre_ccaa"]] = df_ccaa["Comunidades y Ciudades Autónomas"].str.split(" ", n=1, expand=True)

# Excluir España y agrupaciones continentales
excluir_grupos = [
    "Total", "España", "Extranjera", "Unión Europea", "Otros países de la Unión Europea",
    "Resto de Europa", "Europa", "África", "América del Norte", "Centro América y Caribe",
    "América del Sur", "Asia", "Oceanía", "Apátridas", "No consta"
]
df_paises = df_ccaa[
    ~df_ccaa["País de nacimiento"].isin(excluir_grupos) &
    ~df_ccaa["País de nacimiento"].str.startswith(("Otros países", "Resto de"), na=False)
].copy()

# País líder en 2026 para etiqueta del mapa
pais_lider = (
    df_paises[df_paises["Periodo"] == 2026]
    .sort_values("Total", ascending=False)
    .groupby("cod_ccaa")
    .first()
    .reset_index()[["cod_ccaa", "País de nacimiento"]]
    .rename(columns={"País de nacimiento": "pais_lider_2026"})
)

# 2. Cargar GeoPackage y simplificar geometrías
gdf = gpd.read_file("datos/crecimiento_extranjeros_ccaa.gpkg").to_crs("EPSG:4326")
gdf = gdf.merge(pais_lider, on="cod_ccaa", how="left")
gdf["geometry"] = gdf["geometry"].simplify(tolerance=0.01, preserve_topology=True)
geojson_espana = json.loads(gdf.to_json())

# --- GRÁFICO 1: MAPA INTERACTIVO ---
fig_mapa = px.choropleth(
    gdf,
    geojson=geojson_espana,
    locations="cod_ccaa",
    featureidkey="properties.cod_ccaa",
    color="crec_pct_21_26",
    color_continuous_scale="YlOrRd",
    hover_name="nombre_ccaa",
    custom_data=["nombre_ccaa"],  # Guardamos el nombre exacto para conectarlo con el clic
    hover_data={
        "cod_ccaa": False,
        "nombre_ccaa": False,
        "2021": ":,.0f",
        "2026": ":,.0f",
        "crec_abs_21_26": ":+,.0f",
        "crec_pct_21_26": ":.2f",
        "pais_lider_2026": True
    },
    labels={
        "crec_pct_21_26": "Crecimiento (%)",
        "crec_abs_21_26": "Aumento neto (personas)",
        "2021": "Nacidos ext. 2021",
        "2026": "Nacidos ext. 2026",
        "pais_lider_2026": "País origen nº 1 (2026)"
    },
    title="1. Haz CLIC en cualquier Comunidad Autónoma para filtrar sus países de origen abajo"
)
fig_mapa.update_geos(fitbounds="locations", visible=False)
fig_mapa.update_layout(height=550, margin=dict(l=0, r=0, t=50, b=0))

# --- GRÁFICO 2: TOP 15 PAÍSES POR CCAA ---
ccaa_lista = sorted(df_paises["nombre_ccaa"].unique())
fig_barras = go.Figure()

for ccaa in ccaa_lista:
    sub = df_paises[(df_paises["nombre_ccaa"] == ccaa) & (df_paises["Periodo"] == 2026)].sort_values("Total", ascending=True).tail(15)
    fig_barras.add_trace(
        go.Bar(
            x=sub["Total"],
            y=sub["País de nacimiento"],
            orientation="h",
            name=ccaa,
            visible=(ccaa == "Canarias"),
            text=sub["Total"].apply(lambda x: f"{int(x):,}".replace(",", ".")),
            textposition="outside",
            marker_color="#2b5c8f"
        )
    )

botones = []
for i, ccaa in enumerate(ccaa_lista):
    visibilidad = [False] * len(ccaa_lista)
    visibilidad[i] = True
    botones.append(dict(
        label=ccaa,
        method="update",
        args=[{"visible": visibilidad}, {"title": f"2. Top 15 países de nacimiento en {ccaa} (2026)"}]
    ))

fig_barras.update_layout(
    title="2. Top 15 países de nacimiento en Canarias (2026) — Haz clic en el mapa o usa el menú",
    xaxis_title="Población residente (personas)",
    height=550,
    margin=dict(l=150, r=80, t=80, b=40),
    updatemenus=[dict(active=ccaa_lista.index("Canarias"), buttons=botones, x=0.0, y=1.13, xanchor="left", yanchor="top")]
)

# --- GRÁFICO 3: EVOLUCIÓN TEMPORAL (2021-2026) ---
paises_interes = ["Marruecos", "Colombia", "Venezuela", "Rumanía", "Reino Unido", "Alemania", "Italia", "Argentina", "Perú", "Ucrania"]
df_nac = df[
    df["Comunidades y Ciudades Autónomas"].isna() &
    (df["Sexo"] == "Total") &
    (df["Nacionalidad"] == "Total") &
    (df["País de nacimiento"].isin(paises_interes))
].copy()

fig_lineas = px.line(
    df_nac,
    x="Periodo",
    y="Total",
    color="País de nacimiento",
    markers=True,
    title="3. Evolución nacional por país de nacimiento (2021-2026) — Haz clic en la leyenda para filtrar",
    labels={"Total": "Residentes en España", "Periodo": "Año", "País de nacimiento": "País"}
)
fig_lineas.update_layout(height=500, hovermode="x unified")

# 3. Ensamblar HTML con IDs fijos y script de conexión clic-mapa -> gráfico-barras
html_mapa = fig_mapa.to_html(full_html=False, include_plotlyjs="cdn", div_id="mapa_ccaa")
html_barras = fig_barras.to_html(full_html=False, include_plotlyjs=False, div_id="barras_paises")
html_lineas = fig_lineas.to_html(full_html=False, include_plotlyjs=False, div_id="lineas_evolucion")

script_interaccion = f"""
<script>
document.addEventListener("DOMContentLoaded", function() {{
    var mapaDiv = document.getElementById("mapa_ccaa");
    var barrasDiv = document.getElementById("barras_paises");
    var ccaaLista = {json.dumps(ccaa_lista)};

    mapaDiv.on('plotly_click', function(data) {{
        if (!data.points || data.points.length === 0) return;
        var nombreCcaa = data.points[0].customdata[0];
        var idx = ccaaLista.indexOf(nombreCcaa);

        if (idx !== -1) {{
            var visibilidad = ccaaLista.map(function(_, i) {{ return i === idx; }});
            Plotly.restyle(barrasDiv, {{'visible': visibilidad}});
            Plotly.relayout(barrasDiv, {{
                'title': '2. Top 15 países de nacimiento en ' + nombreCcaa + ' (2026)',
                'updatemenus[0].active': idx
            }});
            barrasDiv.scrollIntoView({{ behavior: 'smooth', block: 'center' }});
        }}
    }});
}});
</script>
"""

with open("datos/dashboard_origenes.html", "w", encoding="utf-8") as f:
    f.write("<html><head><meta charset='utf-8'><title>Dashboard Geoespacial Población España</title></head>")
    f.write("<body style='font-family:sans-serif; max-width:1200px; margin:auto; padding:20px; background-color:#f9f9f9;'>")
    f.write("<h1 style='color:#1f2937;'>Análisis Geoespacial: Población Nacida en el Extranjero en España (2021–2026)</h1>")
    f.write("<p style='color:#4b5563;'>Fuente: INE (Censo Anual de Población) e IGN. <b>Pincha sobre cualquier Comunidad Autónoma en el mapa</b> para actualizar automáticamente su desglose por país de origen.</p>")
    f.write(html_mapa)
    f.write("<hr style='margin:30px 0;'>")
    f.write(html_barras)
    f.write("<hr style='margin:30px 0;'>")
    f.write(html_lineas)
    f.write(script_interaccion)
    f.write("</body></html>")

print("¡Dashboard interactivo vinculado guardado en 'datos/dashboard_origenes.html'!")
