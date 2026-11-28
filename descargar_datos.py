from pathlib import Path
import requests
import pandas as pd
from io import BytesIO

url = "https://www.ine.es/jaxiT3/files/t/csv_bdsc/68525.csv"
ruta = Path("datos/poblacion_ccaa_nacionalidad.csv")
ruta.parent.mkdir(parents=True, exist_ok=True)

sesion = requests.Session()
sesion.headers.update({"User-Agent": "Mozilla/5.0"})

respuesta = sesion.get(url, timeout=60)
respuesta.raise_for_status()

if not respuesta.content:
    raise RuntimeError("El INE respondió, pero el archivo está vacío.")

df = pd.read_csv(BytesIO(respuesta.content), sep=";", encoding="utf-8-sig")
df.to_csv(ruta, index=False, encoding="utf-8-sig")

# Filtra las filas que tienen una comunidad autónoma indicada
df_ccaa = df[df["Comunidades y Ciudades Autónomas"].notna()].copy()

df_ccaa.to_csv(
    "datos/poblacion_ccaa.csv",
    index=False,
    encoding="utf-8-sig"
)

print(f"CSV completo: {ruta.resolve()}")
print("Columnas:", df.columns.tolist())
print("Primeras filas del archivo completo:")
print(df.head())

print(f"\nCSV de comunidades autónomas: {Path('datos/poblacion_ccaa.csv').resolve()}")
print("Filas de comunidades autónomas:", len(df_ccaa))
print(df_ccaa.head(10))