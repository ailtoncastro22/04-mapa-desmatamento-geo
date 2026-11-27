"""Gera uma malha de municípios fictícios (polígonos de Voronoi) numa região da Amazônia
e uma série anual de desmatamento (km²) com gradiente espacial semelhante ao
"arco do desmatamento" (mais intenso no sul/sudeste da região).

Para usar dados reais: malha municipal do IBGE + PRODES/INPE (TerraBrasilis)."""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import MultiPoint, box
from shapely.ops import voronoi_diagram

RNG = np.random.default_rng(2024)
BASE = Path(__file__).resolve().parents[1] / "data"
REGIAO = box(-56.0, -9.0, -48.0, -2.0)  # lon/lat (WGS84)
ANOS = range(2019, 2026)

PREFIXOS = ["São", "Santa", "Nova", "Porto", "Vila", "Rio", "Serra", "Campo", "Bom", "Alto"]
NUCLEOS = ["Esperança", "Jordão", "Aurora", "Mirante", "Castanhal", "Tapiri", "Igarapé", "Buriti",
           "Pacajá", "Arari", "Juruti", "Ipixuna", "Cumaru", "Jatobá", "Caruana", "Itaúba", "Anajá",
           "Curuá", "Maracá", "Piriá", "Xingu Verde", "Tucumã", "Ourilândia", "Bacuri", "Murici"]


def main() -> None:
    BASE.mkdir(exist_ok=True)
    pts = MultiPoint([(RNG.uniform(-56, -48), RNG.uniform(-9, -2)) for _ in range(60)])
    celulas = [c.intersection(REGIAO) for c in voronoi_diagram(pts, envelope=REGIAO).geoms]
    nomes = set()
    while len(nomes) < len(celulas):
        nomes.add(f"{RNG.choice(PREFIXOS)} {RNG.choice(NUCLEOS)}")
    mun = gpd.GeoDataFrame({"cod_mun": range(1500001, 1500001 + len(celulas)), "municipio": sorted(nomes)},
                           geometry=celulas, crs="EPSG:4326")
    # Área em km² calculada numa projeção equivalente (Albers para o Brasil)
    mun["area_km2"] = mun.to_crs("ESRI:102033").area / 1e6

    linhas = []
    for _, m in mun.iterrows():
        c = m.geometry.centroid
        pressao = np.clip(((-2 - c.y) / 7) * 0.7 + ((c.x + 56) / 8) * 0.5, 0.05, 1.2)  # sul/leste mais pressionados
        taxa_base = m.area_km2 * 0.004 * pressao * RNG.lognormal(0, 0.4)
        tendencia = RNG.normal(0.03, 0.12)
        for i, ano in enumerate(ANOS):
            choque = 1.25 if ano in (2020, 2021) else (0.75 if ano >= 2023 else 1.0)
            linhas.append((m.cod_mun, ano, round(taxa_base * (1 + tendencia) ** i * choque * RNG.normal(1, 0.15), 2)))
    serie = pd.DataFrame(linhas, columns=["cod_mun", "ano", "desmatamento_km2"]).clip(lower=0)

    mun.to_file(BASE / "municipios.geojson", driver="GeoJSON")
    serie.to_csv(BASE / "desmatamento_anual.csv", index=False)
    print(f"{len(mun)} municípios e {len(serie)} registros anuais salvos em {BASE}")


if __name__ == "__main__":
    main()
