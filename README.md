# 🌳 Mapa Interativo de Desmatamento por Município

🇧🇷 Português · [🇺🇸 English](README.en.md)

Painel geográfico do desmatamento anual (2019–2025) em **60 municípios** de uma região da Amazônia: mapa coroplético interativo, ranking dos municípios mais críticos e tendência de cada um.

🗺️ **[Abrir o mapa interativo](https://ailtoncastro22.github.io/mapas/mapa_desmatamento.html)** (passe o mouse sobre os municípios)

![Mapas](outputs/mapa_estatico.png)

## 🎯 Desafio
Órgãos ambientais precisam **priorizar fiscalização**. Olhar só o total absoluto favorece municípios grandes; por isso o painel mostra também o **% da área desmatada** e a **variação 2019→2025**, revelando onde o problema está acelerando.

## 🗂️ Dados
| Arquivo | Conteúdo |
|---|---|
| `data/municipios.geojson` | Malha municipal (polígonos, WGS84) |
| `data/desmatamento_anual.csv` | Desmatamento anual por município (km²) |

> ⚠️ Os municípios e valores são **sintéticos** (gerados por `src/gerar_dados.py`), mas seguem a estrutura dos dados oficiais. Para dados reais, substitua por:
> - Malha municipal: [IBGE – Malhas Territoriais](https://www.ibge.gov.br/geociencias/organizacao-do-territorio/malhas-territoriais.html)
> - Desmatamento: [PRODES / INPE – TerraBrasilis](https://terrabrasilis.dpi.inpe.br/)

## ⚙️ Processamento
1. Cálculo de área em projeção **equivalente** (Albers – `ESRI:102033`), não em graus
2. Pivot da série anual e *join* tabular com a malha (`cod_mun`)
3. Indicadores: acumulado, % da área e variação percentual
4. Mapa interativo com **folium** (coroplético + tooltip + marcadores dos 5 mais críticos + controle de camadas)

## 🔍 Resultados
- **14,3 mil km²** desmatados na região entre 2019 e 2025, com pico em **2021** (2.467 km²) e queda de 30% em 2023.
- **São Cumaru** tem o maior percentual da área desmatada (**9,3%**), embora não seja o maior em km².
- **Alto Mirante** (+316%) e **Porto Xingu Verde** (+228%) são os que mais aceleraram → prioridade de fiscalização.

![Série anual](outputs/serie_anual.png)

Ranking completo: [`outputs/ranking_top10.csv`](outputs/ranking_top10.csv)

## ▶️ Como rodar
```bash
pip install -r requirements.txt
python src/gerar_dados.py
python src/mapa.py
```
Abra `outputs/mapa_desmatamento.html` no navegador.

## 🛠️ Tecnologias
Python · GeoPandas · Shapely · Folium (Leaflet) · Matplotlib · Projeções cartográficas
