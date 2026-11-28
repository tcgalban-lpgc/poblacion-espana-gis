import pandas as pd

# 1. Cargar el CSV completo (sin sep=";" porque pandas lo guardó separado por comas)
df = pd.read_csv("datos/poblacion_ccaa_nacionalidad.csv", encoding="utf-8-sig")

# 2. Limpiar la columna 'Total' (quitar puntos de miles y convertir a número)
df["Total"] = (
    df["Total"]
    .astype(str)
    .str.replace(".", "", regex=False)
    .str.replace(",", ".", regex=False)
)
df["Total"] = pd.to_numeric(df["Total"], errors="coerce")

# 3. Filtrar SOLO el nivel de Comunidad Autónoma (sin duplicar con provincias ni Total Nacional)
df_ccaa = df[
    df["Comunidades y Ciudades Autónomas"].notna() & 
    df["Provincias"].isna() &
    (df["Sexo"] == "Total")
].copy()

# Separar código y nombre de la CCAA (ej. "01 Andalucía" -> "01" y "Andalucía")
df_ccaa[["cod_ccaa", "nombre_ccaa"]] = df_ccaa["Comunidades y Ciudades Autónomas"].str.split(" ", n=1, expand=True)

# 4. Filtrar población de nacionalidad EXTRANJERA (País de nacimiento = Total)
extranjera = df_ccaa[
    (df_ccaa["Nacionalidad"] == "Extranjera") & 
    (df_ccaa["País de nacimiento"] == "Total")
]

# Pivotar para tener los años en columnas (2021 a 2026)
tabla_ext = extranjera.pivot(index=["cod_ccaa", "nombre_ccaa"], columns="Periodo", values="Total").reset_index()

# 5. Calcular crecimiento absoluto y porcentual (2021 vs 2026)
tabla_ext["crecimiento_abs_21_26"] = tabla_ext[2026] - tabla_ext[2021]
tabla_ext["crecimiento_pct_21_26"] = ((tabla_ext[2026] - tabla_ext[2021]) / tabla_ext[2021] * 100).round(2)

# Ordenar de mayor a menor crecimiento porcentual
tabla_ext = tabla_ext.sort_values(by="crecimiento_pct_21_26", ascending=False)

print("=== CRECIMIENTO POBLACIÓN CON NACIONALIDAD EXTRANJERA POR CCAA (2021-2026) ===")
print(tabla_ext[["cod_ccaa", "nombre_ccaa", 2021, 2026, "crecimiento_abs_21_26", "crecimiento_pct_21_26"]].to_string(index=False))

# Guardar tabla limpia lista para cruzar con mapas (GIS) o Power BI
tabla_ext.to_csv("datos/resumen_crecimiento_ccaa.csv", index=False, encoding="utf-8-sig")
