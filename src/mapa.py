"""Gera o mapa interativo (folium) e os mapas/gráficos estáticos de desmatamento por município."""
import re
from pathlib import Path

import folium
import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd

import cartografia as carto
import estilo

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "outputs"

# Subresource Integrity (SRI) dos arquivos de CDN que o Folium 1.0.0 coloca no HTML: se um CDN for
# comprometido, o navegador recusa o arquivo alterado. Ao atualizar o Folium, recalcule cada hash com
#   curl -sL URL | openssl dgst -sha384 -binary | openssl base64 -A
SRI = {
    "https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.js": "sha384-cxOPjt7s7Iz04uaHJceBmS+qpjv2JkIHNVcuOrM+YHwZOmJGBXI00mdUXEq65HTH",
    "https://code.jquery.com/jquery-3.7.1.min.js": "sha384-1H217gwSVyLSIfaLxHbE7dRb3v4mYCKbpQvzx0cegeju1MVsGrX5xXxAvs/HgeFs",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.2.2/dist/js/bootstrap.bundle.min.js": "sha384-OERcA2EqjJCMA+/3y+gxIOqMEjwtxJY7qPCqsdltbNJuaOe923+mo//f6V8Qbsw3",
    "https://cdnjs.cloudflare.com/ajax/libs/Leaflet.awesome-markers/2.0.2/leaflet.awesome-markers.js": "sha384-p96PkhiqMxDcor51hgckjZOJvsNNKl4Uy25L8da4p+suI14Ftn3sOuFs+IPN4vFm",
    "https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/leaflet.css": "sha384-sHL9NAb7lN7rfvG5lfHpm643Xkcjzp4jFvuavGOndn6pjVqS6ny56CAt3nsEVT4H",
    "https://cdn.jsdelivr.net/npm/bootstrap@5.2.2/dist/css/bootstrap.min.css": "sha384-Zenh87qX5JnK2Jl0vWa8Ck2rdkQ2Bzep5IDxbcnCeuOxjzrPF/et3URy9Bv1WTRi",
    "https://cdn.jsdelivr.net/npm/@fortawesome/fontawesome-free@6.2.0/css/all.min.css": "sha384-SOnAn/m2fVJCwnbEYgD4xzrPtvsXdElhOVvR8ND1YjB5nhGNwwf7nBQlhfAwHAZC",
    "https://cdnjs.cloudflare.com/ajax/libs/Leaflet.awesome-markers/2.0.2/leaflet.awesome-markers.css": "sha384-AHhmp36MxTYxqK8q9BF7ifcAjDEpcCT+OOmZrBb8vBP6At1I/htDyRK/M8wgzuqx",
    "https://cdn.jsdelivr.net/gh/python-visualization/folium@v1.0.0/folium/templates/leaflet.awesome.rotate.min.css": "sha384-IIzY2HIbF9a/enaFaCxyNcQApgyDSa0T+Lt/I1qH4Y2fkFMCayzZmG2Fv/J2pyQm",
    "https://cdnjs.cloudflare.com/ajax/libs/d3/3.5.5/d3.min.js": "sha384-EU1dURc8oJ/Ec2n9odZegm1iva+lUs6tS2kIQyRWJc5KjzRFvTBuix+qvrbLSQYj",
}
# O Folium referencia o branch padrão do GitHub (conteúdo mutável); fixamos a versão instalada.
CDN_MUTAVEL = ("https://cdn.jsdelivr.net/gh/python-visualization/folium/folium/",
               "https://cdn.jsdelivr.net/gh/python-visualization/folium@v1.0.0/folium/")


def aplicar_sri(html: str) -> str:
    html = html.replace(*CDN_MUTAVEL)
    for url, hash_ in SRI.items():
        for attr in ("src", "href"):
            html = html.replace(f'{attr}="{url}"', f'{attr}="{url}" integrity="{hash_}" crossorigin="anonymous"')
    sem_sri = re.findall(r'<(?:script|link)[^>]*(?:src|href)="(https://[^"]+)"(?![^>]*integrity=)[^>]*>', html)
    if sem_sri:
        raise RuntimeError(f"Recursos de CDN sem hash SRI (Folium foi atualizado?): {sem_sri}")
    return html


def salvar_mapa(m: folium.Map, destino: Path) -> None:
    destino.write_text(aplicar_sri(m.get_root().render()), encoding="utf-8")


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
    salvar_mapa(m, OUT / "mapa_desmatamento.html")


def _classes(ax, gdf, coluna, bordas, cores, titulo, fmt):
    """Mapa coroplético em classes fixas, com legenda em caixas (mais legível que uma barra contínua)."""
    from matplotlib.patches import Patch

    classe = pd.cut(gdf[coluna], bordas, labels=False, include_lowest=True)
    gdf.plot(color=[cores[int(c)] for c in classe], ax=ax, edgecolor="white", linewidth=0.5)
    rotulos = [f"{fmt(a)} a {fmt(b)}" for a, b in zip(bordas[:-1], bordas[1:])]
    rotulos[0], rotulos[-1] = f"até {fmt(bordas[1])}", f"acima de {fmt(bordas[-2])}"
    ax.legend(handles=[Patch(facecolor=c, edgecolor="#999", linewidth=0.3, label=r) for c, r in zip(cores, rotulos)],
              title=titulo, loc="lower right", fontsize=7.5, title_fontsize=8, frameon=True, framealpha=0.92,
              edgecolor="#ccc", alignment="left")


def mapas_estaticos(gdf: gpd.GeoDataFrame) -> None:
    estilo.aplicar()
    g = gdf.to_crs("EPSG:5880")  # SIRGAS 2000 / Brazil Polyconic: projeção oficial para mapas do Brasil
    fig, axes = plt.subplots(1, 2, figsize=(14, 7.2))
    n = estilo.numero
    _classes(axes[0], g, "total_km2", [0, 100, 200, 350, 500, 10_000],
             ["#FBEFD3", "#F3C98B", "#E39351", "#C2562B", "#7B2412"], "Desmatamento (km²)", lambda v: n(v))
    axes[0].set_title("Desmatamento acumulado 2019–2025")
    _classes(axes[1], g, "var_2025_2019", [-1_000, -50, -15, 15, 50, 10_000],
             ["#1F5E3F", "#8DB36B", "#EEEAD8", "#E39351", "#A8321C"], "Variação 2019 → 2025", lambda v: f"{n(v)}%")
    axes[1].set_title("Variação do desmatamento: 2025 contra 2019")
    for ax in axes:
        for _, r in g.nlargest(5, "total_km2").iterrows():
            c = r.geometry.representative_point()
            ax.text(c.x, c.y, r["municipio"], ha="center", va="center", fontsize=7, fontweight="bold", color=carto.TINTA,
                    path_effects=carto.HALO)
        xmin, ymin, xmax, ymax = g.total_bounds
        pad = (xmax - xmin) * 0.03
        ax.set_xlim(xmin - pad, xmax + pad)
        ax.set_ylim(ymin - pad, ymax + pad)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        ax.set_xlabel("")
        ax.set_ylabel("")
        for lado in ax.spines.values():
            lado.set_visible(True)
            lado.set_color(carto.TINTA)
        carto.barra_escala(ax)
    fig.text(0.01, 0.015, "Fonte: estilo PRODES/INPE (dados sintéticos para portfólio) · SIRGAS 2000 / Brazil Polyconic · "
             "rótulos: 5 municípios com mais desmatamento", fontsize=7.5, color="#666")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    for ax in axes:
        carto.norte(fig, ax, 0.09)
    fig.savefig(OUT / "mapa_estatico.png", dpi=150)
    plt.close(fig)

    anual = gdf[[c for c in gdf.columns if c.startswith("d20")]].sum()
    anual.index = [int(c[1:]) for c in anual.index]
    fig, ax = plt.subplots(figsize=(9, 4.5))
    cores = [estilo.TERRA if v == anual.max() else "#D9B79A" for v in anual.values]
    ax.bar(anual.index, anual.values, color=cores, width=0.7)
    for x, y in anual.items():
        ax.text(x, y, n(y), ha="center", va="bottom", fontsize=10, color=estilo.TINTA,
                fontweight="bold" if y == anual.max() else "normal")
    ax.set_title("Desmatamento anual na região (km²): pico em 2021")
    ax.spines[["left"]].set_visible(False)
    ax.set_yticks([])
    ax.grid(False)
    fig.tight_layout()
    fig.savefig(OUT / "serie_anual.png", dpi=150)
    plt.close(fig)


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
