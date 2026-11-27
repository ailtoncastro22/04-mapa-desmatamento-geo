"""Gera o mapa interativo (folium) e os mapas/gráficos estáticos de desmatamento por município."""
from pathlib import Path

import folium
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "outputs"


def preparar() -> gpd.GeoDataFrame:
    mun = gpd.read_file(BASE / "data" / "municipios.geojson")
    serie = pd.read_csv(BASE / "data" / "desmatamento_anual.csv")
    largura = serie.pivot(index="cod_mun", columns="ano", values="desmatamento_km2")
    largura.columns = [f"d{a}" for a in largura.columns]
    gdf = mun.merge(largura, left_on="cod_mun", right_index=True)
    gdf["total_km2"] = largura.sum(axis=1).values
    gdf["pct_area"] = 100 * gdf.total_km2 / gdf.area_km2
    gdf["var_2025_2019"] = 100 * (gdf.d2025 - gdf.d2019) / gdf.d2019
    return gdf


def mapa_interativo(gdf: gpd.GeoDataFrame) -> None:
    centro = gdf.union_all().centroid
    m = folium.Map(location=[centro.y, centro.x], zoom_start=6, tiles="OpenStreetMap")
    folium.Choropleth(
        geo_data=gdf[["cod_mun", "geometry"]].to_json(), data=gdf, columns=["cod_mun", "total_km2"],
        key_on="feature.properties.cod_mun", fill_color="YlOrRd", fill_opacity=0.8, line_opacity=0.4,
        legend_name="Desmatamento acumulado 2019–2025 (km²)", name="Desmatamento acumulado",
    ).add_to(m)
    dados = gdf[["municipio", "total_km2", "pct_area", "d2025", "var_2025_2019", "geometry"]].round(1)
    folium.GeoJson(
        dados.to_json(), name="Detalhes",
        style_function=lambda _: {"fillOpacity": 0, "weight": 0},
        highlight_function=lambda _: {"weight": 3, "color": "#111827"},
        tooltip=folium.GeoJsonTooltip(
            fields=["municipio", "total_km2", "pct_area", "d2025", "var_2025_2019"],
            aliases=["Município", "Acumulado 2019–25 (km²)", "% da área", "2025 (km²)", "Variação 2019→2025 (%)"],
            localize=True, sticky=True),
    ).add_to(m)
    top = gdf.nlargest(5, "total_km2")
    for _, r in top.iterrows():
        p = r.geometry.representative_point()
        folium.Marker([p.y, p.x], tooltip=f"Top 5: {r.municipio}",
                      icon=folium.Icon(color="red", icon="fire", prefix="fa")).add_to(m)
    folium.LayerControl().add_to(m)
    m.save(OUT / "mapa_desmatamento.html")


def mapas_estaticos(gdf: gpd.GeoDataFrame) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14, 6.5))
    gdf.plot(column="total_km2", cmap="YlOrRd", legend=True, ax=axes[0], edgecolor="white", linewidth=0.4,
             legend_kwds={"label": "km²", "shrink": 0.7})
    axes[0].set_title("Desmatamento acumulado 2019–2025", loc="left", fontsize=13)
    gdf.plot(column="var_2025_2019", cmap="RdYlGn_r", legend=True, ax=axes[1], edgecolor="white", linewidth=0.4,
             vmin=-100, vmax=100, legend_kwds={"label": "%", "shrink": 0.7})
    axes[1].set_title("Variação 2019 → 2025", loc="left", fontsize=13)
    for ax in axes:
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(OUT / "mapa_estatico.png", dpi=150)

    anual = gdf[[c for c in gdf.columns if c.startswith("d20")]].sum()
    anual.index = [int(c[1:]) for c in anual.index]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.bar(anual.index, anual.values, color="#b45309")
    for x, y in anual.items():
        ax.text(x, y, f"{y:,.0f}".replace(",", "."), ha="center", va="bottom", fontsize=10)
    ax.set_title("Desmatamento anual na região (km²)", loc="left")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.set_yticks([])
    fig.tight_layout()
    fig.savefig(OUT / "serie_anual.png", dpi=150)


def main() -> None:
    OUT.mkdir(exist_ok=True)
    gdf = preparar()
    mapa_interativo(gdf)
    mapas_estaticos(gdf)
    ranking = gdf.nlargest(10, "total_km2")[["municipio", "area_km2", "total_km2", "pct_area", "var_2025_2019"]]
    ranking.round(1).to_csv(OUT / "ranking_top10.csv", index=False)
    print(ranking.round(1).to_string(index=False))
    anual = gdf[[c for c in gdf.columns if c.startswith("d20")]].sum()
    print(anual.round(0).to_string())


if __name__ == "__main__":
    main()
