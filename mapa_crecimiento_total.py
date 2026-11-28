import glob
import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt

# 1. Cargar y limpiar datos del INE
df = pd.read_csv("datos/poblacion_ccaa_nacionalidad.csv", encoding="utf-8-sig", low_memory=False)
df["Total"] = pd.to_numeric(
    df["Total"].astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
    errors="coerce"
)

df_ccaa = df[
    df["Comunidades y Ciudades Autónomas"].notna() &
    df["Provincias"].isna() &
    (df["Sexo"] == "Total")
].copy()
df_ccaa[["cod_ccaa", "nombre_ccaa"]] = df_ccaa["Comunidades y Ciudades Autónomas"].str.split(" ", n=1, expand=True)

totales = df_ccaa[(df_ccaa["Nacionalidad"] == "Total") & (df_ccaa["País de nacimiento"] == "Total")]
espana = df_ccaa[(df_ccaa["Nacionalidad"] == "Total") & (df_ccaa["País de nacimiento"] == "España")]

piv_tot = totales.pivot(index=["cod_ccaa", "nombre_ccaa"], columns="Periodo", values="Total")
piv_esp = espana.pivot(index=["cod_ccaa", "nombre_ccaa"], columns="Periodo", values="Total")

nacidos_ext = (piv_tot - piv_esp).reset_index()
nacidos_ext["crec_abs_21_26"] = nacidos_ext[2026] - nacidos_ext[2021]
nacidos_ext["crec_pct_21_26"] = ((nacidos_ext[2026] - nacidos_ext[2021]) / nacidos_ext[2021] * 100).round(2)

# 2. Buscar los Shapefiles dentro de las subcarpetas de 'datos/' y unirlos
archivos_shp = glob.glob("datos/**/*autonomicas*.shp", recursive=True)
print("Shapefiles detectados:", archivos_shp)

gdfs = [gpd.read_file(f).to_crs("EPSG:4326") for f in archivos_shp]
gdf = pd.concat(gdfs, ignore_index=True)

# Extraer código INE de 2 dígitos desde NATCODE (caracteres en posición 2:4)
gdf["cod_ccaa"] = gdf["NATCODE"].astype(str).str[2:4]

# Unir geometrías + datos estadísticos
gdf_final = gdf.merge(nacidos_ext, on="cod_ccaa", how="inner")

# Exportar a GeoPackage listo para QGIS, PostGIS o Power BI
gdf_final.columns = [str(c) for c in gdf_final.columns]
gdf_final.to_file("datos/crecimiento_extranjeros_ccaa.gpkg", driver="GPKG")
print("¡GeoPackage guardado en 'datos/crecimiento_extranjeros_ccaa.gpkg'!")

# 3. Pintar el mapa con recuadro para Canarias y ETIQUETAS DE PORCENTAJE
fig, ax = plt.subplots(1, 1, figsize=(13, 9))

# Proyectar a metros (EPSG:25830) solo para calcular los puntos de etiqueta con precisión y dibujar bonito
gdf_plot = gdf_final.to_crs("EPSG:25830")
peninsula = gdf_plot[gdf_plot["cod_ccaa"] != "05"].copy()
canarias = gdf_final[gdf_final["cod_ccaa"] == "05"].copy()

vmin, vmax = gdf_final["crec_pct_21_26"].min(), gdf_final["crec_pct_21_26"].max()

# Mapa principal
peninsula.plot(
    column="crec_pct_21_26", cmap="YlOrRd", vmin=vmin, vmax=vmax,
    linewidth=0.8, ax=ax, edgecolor="0.4", legend=True,
    legend_kwds={"label": "Crecimiento nacidos en el extranjero 2021-2026 (%)", "shrink": 0.6}
)

# Añadir etiquetas con el porcentaje en cada Comunidad de la Península y Baleares
for idx, row in peninsula.iterrows():
    # Saltamos Ceuta (18) y Melilla (19) en la etiqueta de texto para que no se solapen en el estrecho
    if row["cod_ccaa"] in ["18", "19"]:
        continue
    punto = row.geometry.representative_point()
    valor = row["crec_pct_21_26"]
    color_texto = "white" if valor > 42 else "black"
    ax.annotate(
        text=f"{valor:.1f}%",
        xy=(punto.x, punto.y),
        ha="center", va="center",
        fontsize=8.5, fontweight="bold",
        color=color_texto
    )

ax.set_title("Crecimiento de la población nacida en el extranjero por CCAA (2021-2026)", fontsize=14, fontweight="bold", pad=15)
ax.axis("off")

# Recuadro (inset) limpio para Canarias con su porcentaje
ax_canarias = fig.add_axes([0.12, 0.14, 0.22, 0.16])
canarias.plot(column="crec_pct_21_26", cmap="YlOrRd", vmin=vmin, vmax=vmax, linewidth=0.8, ax=ax_canarias, edgecolor="0.4")

valor_can = canarias["crec_pct_21_26"].iloc[0]
ax_canarias.text(
    0.5, 0.82, f"Canarias: +{valor_can:.1f}%",
    transform=ax_canarias.transAxes,
    ha="center", va="center", fontsize=9, fontweight="bold"
)

ax_canarias.set_xticks([])
ax_canarias.set_yticks([])
ax_canarias.set_xlabel("")
ax_canarias.set_ylabel("")

plt.savefig("datos/mapa_crecimiento_total.png", dpi=300, bbox_inches="tight")
print("¡Mapa etiquetado guardado en 'datos/mapa_crecimiento_total.png'!")
plt.show()


