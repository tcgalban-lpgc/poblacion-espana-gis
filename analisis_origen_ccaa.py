import pandas as pd
import geopandas as gpd
import matplotlib.pyplot as plt

# 1. Cargar y limpiar datos del INE
df = pd.read_csv("datos/poblacion_ccaa_nacionalidad.csv", encoding="utf-8-sig", low_memory=False)
df["Total"] = pd.to_numeric(
    df["Total"].astype(str).str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
    errors="coerce"
)

# Filtrar nivel CCAA, ambos sexos y Nacionalidad = Total (para incluir tanto nacionalizados como no nacionalizados)
df_ccaa = df[
    df["Comunidades y Ciudades Autónomas"].notna() &
    df["Provincias"].isna() &
    (df["Sexo"] == "Total") &
    (df["Nacionalidad"] == "Total")
].copy()

df_ccaa[["cod_ccaa", "nombre_ccaa"]] = df_ccaa["Comunidades y Ciudades Autónomas"].str.split(" ", n=1, expand=True)

# 2. Excluir España y agrupaciones continentales/regionales del INE para quedarnos SOLO con países reales
excluir_grupos = [
    "Total", "España", "Extranjera", "Unión Europea", "Otros países de la Unión Europea",
    "Resto de Europa", "Europa", "África", "América del Norte", "Centro América y Caribe",
    "América del Sur", "Asia", "Oceanía", "Apátridas", "No consta"
]
# También filtramos textos que empiecen por "Otros países de" o "Resto de"
df_paises = df_ccaa[
    ~df_ccaa["País de nacimiento"].isin(excluir_grupos) &
    ~df_ccaa["País de nacimiento"].str.startswith(("Otros países", "Resto de"), na=False)
].copy()

# Pivotar años por CCAA y País
piv = df_paises.pivot_table(
    index=["cod_ccaa", "nombre_ccaa", "País de nacimiento"],
    columns="Periodo",
    values="Total"
).reset_index()

piv["crec_21_26"] = piv[2026] - piv[2021]

# 3. Obtener el País Nº 1 en 2026 y el País que más creció (2021-2026) por cada CCAA
top_2026 = piv.sort_values(2026, ascending=False).groupby(["cod_ccaa", "nombre_ccaa"]).first().reset_index()
top_crec = piv.sort_values("crec_21_26", ascending=False).groupby(["cod_ccaa", "nombre_ccaa"]).first().reset_index()

resumen_origen = top_2026[["cod_ccaa", "nombre_ccaa", "País de nacimiento", 2026]].rename(
    columns={"País de nacimiento": "pais_lider_2026", 2026: "poblacion_lider_2026"}
).merge(
    top_crec[["cod_ccaa", "País de nacimiento", "crec_21_26"]].rename(
        columns={"País de nacimiento": "pais_mayor_crec_21_26", "crec_21_26": "aumento_abs_21_26"}
    ),
    on="cod_ccaa"
)

print("=== PAÍS DE ORIGEN LÍDER (2026) Y MAYOR IMPULSOR DEL CRECIMIENTO (2021-2026) POR CCAA ===")
print(resumen_origen.sort_values("cod_ccaa").to_string(index=False))

# Guardar tabla resumen
resumen_origen.to_csv("datos/resumen_origen_ccaa.csv", index=False, encoding="utf-8-sig")

# 4. Unir con tu GeoPackage ya creado y generar el mapa categórico
gdf = gpd.read_file("datos/crecimiento_extranjeros_ccaa.gpkg")
gdf_origen = gdf.merge(resumen_origen.drop(columns=["nombre_ccaa"]), on="cod_ccaa", how="inner")
gdf_origen.to_file("datos/analisis_completo_ccaa.gpkg", driver="GPKG")

# Pintar mapa por país predominante en 2026
fig, ax = plt.subplots(1, 1, figsize=(13, 9))
gdf_plot = gdf_origen.to_crs("EPSG:25830")
peninsula = gdf_plot[gdf_plot["cod_ccaa"] != "05"]
canarias = gdf_origen[gdf_origen["cod_ccaa"] == "05"]

peninsula.plot(
    column="pais_lider_2026",
    categorical=True,
    legend=True,
    cmap="Set2",
    linewidth=0.8,
    edgecolor="0.3",
    ax=ax,
    legend_kwds={"title": "País de nacimiento nº 1 (2026)", "loc": "lower right"}
)

for idx, row in peninsula.iterrows():
    if row["cod_ccaa"] in ["18", "19"]:
        continue
    punto = row.geometry.representative_point()
    ax.annotate(
        text=row["pais_lider_2026"],
        xy=(punto.x, punto.y),
        ha="center", va="center",
        fontsize=7.5, fontweight="bold", color="black"
    )

ax.set_title("Principal país de origen de la población nacida en el extranjero por CCAA (2026)", fontsize=13, fontweight="bold", pad=15)
ax.axis("off")

# Recuadro Canarias
ax_canarias = fig.add_axes([0.12, 0.14, 0.22, 0.16])
canarias.plot(color="#ffd92f", linewidth=0.8, ax=ax_canarias, edgecolor="0.3")
lider_can = canarias["pais_lider_2026"].iloc[0]
ax_canarias.text(0.5, 0.82, f"Canarias: {lider_can}", transform=ax_canarias.transAxes, ha="center", va="center", fontsize=8.5, fontweight="bold")
ax_canarias.set_xticks([])
ax_canarias.set_yticks([])

plt.savefig("datos/mapa_pais_lider_2026.png", dpi=300, bbox_inches="tight")
print("\n¡Mapa de país líder guardado en 'datos/mapa_pais_lider_2026.png'!")
plt.show()
