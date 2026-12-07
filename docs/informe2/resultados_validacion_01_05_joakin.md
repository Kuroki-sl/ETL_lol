# Resultados de validación: KPI 1 y 5

Base local de Joakin, después del recálculo de los cinco indicadores el 7 de diciembre de 2026.

## Consulta 1

| origen | filas |
| --- | --- |
| dw.fact_partidas (queue_id=420) | 9100 |
| mart.kpi_01_mejores_campeones | 7936 |
| bi.v_kpi_01_campeones | 7936 |
| mart.kpi_05_tierlist_meta_vs_otp | 4001 |
| bi.v_kpi_05_meta_parche | 4001 |

## Consulta 2

| rol | participaciones |
| --- | --- |
| ADC | 1820 |
| JUNGLE | 1820 |
| MIDDLE | 1820 |
| SUPPORT | 1820 |
| TOP | 1820 |

## Consulta 3

| validacion | filas_dw | filas_mart | diferencias |
| --- | --- | --- | --- |
| KPI 1 (mart.kpi_01_mejores_campeones vs dw.fact_partidas) | 7936 | 7936 | 0 |

## Consulta 4

Sin filas de diferencias.

## Consulta 5

| validacion | filas_dw_norm | filas_bi | diferencias |
| --- | --- | --- | --- |
| KPI 1 (bi.v_kpi_01_campeones vs dw.fact_partidas normalizado) | 7936 | 7936 | 0 |

## Consulta 6

| jugador | campeon | rol | partidas | victorias | derrotas | winrate_pct | kda | puntaje_compuesto | estado_muestra | estado_meta |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Frikz#xoro | Ekko | MIDDLE | 8 | 7 | 1 | 87.50 | 3.86 | 74.20 | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) |
| Frikz#xoro | Locke | MIDDLE | 7 | 5 | 2 | 71.43 | 2.92 | 59.56 | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) |
| Frikz#xoro | Ashe | ADC | 3 | 2 | 1 | 66.67 | 2.45 | 53.15 | MUESTRA CORTA | Sin Evaluar (<5 part.) |
| Frikz#xoro | Ahri | MIDDLE | 3 | 2 | 1 | 66.67 | 2.42 | 53.00 | MUESTRA CORTA | Sin Evaluar (<5 part.) |
| Frikz#xoro | Ekko | JUNGLE | 8 | 5 | 3 | 62.50 | 2.11 | 50.45 | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) |
| Frikz#xoro | Diana | MIDDLE | 5 | 3 | 2 | 60.00 | 2.15 | 48.25 | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) |
| Frikz#xoro | Cassiopeia | MIDDLE | 7 | 4 | 3 | 57.14 | 2.04 | 46.58 | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) |
| Frikz#xoro | Yone | MIDDLE | 5 | 3 | 2 | 60.00 | 1.26 | 43.80 | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) |
| Frikz#xoro | Syndra | MIDDLE | 6 | 3 | 3 | 50.00 | 2.04 | 42.00 | MINIMO DE MUESTRA ALCANZADO | Bajo Meta (<=55%) |
| Frikz#xoro | Viktor | MIDDLE | 4 | 2 | 2 | 50.00 | 1.87 | 40.55 | MUESTRA CORTA | Sin Evaluar (<5 part.) |
| Frikz#xoro | Ryze | MIDDLE | 13 | 5 | 8 | 38.46 | 2.14 | 37.68 | MINIMO DE MUESTRA ALCANZADO | Bajo Meta (<=55%) |
| Frikz#xoro | Hwei | MIDDLE | 3 | 1 | 2 | 33.33 | 1.69 | 29.35 | MUESTRA CORTA | Sin Evaluar (<5 part.) |
| Frikz#xoro | Zed | MIDDLE | 4 | 0 | 4 | 0.00 | 0.96 | 6.00 | MUESTRA CORTA | Sin Evaluar (<5 part.) |

## Consulta 7

| jugador | estado_muestra | estado_meta | combinaciones_campeon_rol | partidas_acumuladas |
| --- | --- | --- | --- | --- |
| Frikz#xoro | MINIMO DE MUESTRA ALCANZADO | Bajo Meta (<=55%) | 2 | 19 |
| Frikz#xoro | MINIMO DE MUESTRA ALCANZADO | Cumple Meta (>55%) | 6 | 40 |
| Frikz#xoro | MUESTRA CORTA | Sin Evaluar (<5 part.) | 5 | 17 |
| Frikz#xoro | MUESTRA INSUFICIENTE | Sin Evaluar (<5 part.) | 34 | 40 |

## Consulta 8

| validacion | filas_dw | filas_mart | diferencias |
| --- | --- | --- | --- |
| KPI 5 (mart.kpi_05_tierlist_meta_vs_otp vs dw.fact_partidas) | 4001 | 4001 | 0 |

## Consulta 9

Sin filas de diferencias.

## Consulta 10

| validacion | filas_dw_norm | filas_bi | diferencias |
| --- | --- | --- | --- |
| KPI 5 (bi.v_kpi_05_meta_parche vs dw.fact_partidas normalizado) | 4001 | 4001 | 0 |

## Consulta 11

| parche | combinaciones_totales | destacados | no_supera_umbral | muestra_insuficiente | participaciones_totales |
| --- | --- | --- | --- | --- | --- |
| 16.21 | 160 | 0 | 0 | 160 | 320 |
| 16.20 | 238 | 3 | 5 | 230 | 750 |
| 16.19 | 234 | 5 | 6 | 223 | 780 |
| 16.18 | 279 | 11 | 13 | 255 | 1130 |
| 16.17 | 230 | 5 | 6 | 219 | 760 |
| 16.16 | 166 | 1 | 0 | 165 | 330 |
| 16.15 | 134 | 1 | 0 | 133 | 220 |
| 16.14 | 66 | 0 | 0 | 66 | 90 |
| 16.13 | 42 | 0 | 0 | 42 | 50 |
| 16.12 | 10 | 0 | 0 | 10 | 10 |
| 16.11 | 58 | 0 | 0 | 58 | 70 |
| 16.10 | 60 | 0 | 0 | 60 | 80 |
| 16.9 | 157 | 0 | 0 | 157 | 340 |
| 16.8 | 130 | 0 | 0 | 130 | 220 |
| 16.7 | 195 | 4 | 2 | 189 | 530 |
| 16.6 | 132 | 0 | 0 | 132 | 220 |
| 16.5 | 97 | 1 | 0 | 96 | 160 |
| 16.4 | 61 | 0 | 0 | 61 | 80 |
| 16.3 | 194 | 2 | 5 | 187 | 570 |
| 16.2 | 174 | 2 | 2 | 170 | 480 |
| 16.1 | 180 | 1 | 1 | 178 | 460 |
| 15.24 | 74 | 0 | 0 | 74 | 90 |
| 15.23 | 51 | 0 | 0 | 51 | 60 |
| 15.22 | 89 | 0 | 0 | 89 | 120 |
| 15.21 | 10 | 0 | 0 | 10 | 10 |
| 15.20 | 19 | 0 | 0 | 19 | 20 |
| 15.19 | 77 | 0 | 0 | 77 | 110 |
| 15.18 | 33 | 0 | 0 | 33 | 40 |
| 15.17 | 87 | 0 | 0 | 87 | 120 |
| 15.15 | 110 | 1 | 0 | 109 | 200 |
| 15.14 | 142 | 1 | 0 | 141 | 300 |
| 15.13 | 55 | 0 | 0 | 55 | 70 |
| 15.12 | 69 | 0 | 0 | 69 | 90 |
| 15.11 | 43 | 0 | 0 | 43 | 50 |
| 15.10 | 53 | 0 | 0 | 53 | 60 |
| 15.9 | 52 | 0 | 0 | 52 | 70 |
| 15.8 | 10 | 0 | 0 | 10 | 10 |
| 15.7 | 10 | 0 | 0 | 10 | 10 |
| 15.5 | 10 | 0 | 0 | 10 | 10 |
| 14.24 | 10 | 0 | 0 | 10 | 10 |

## Consulta 12

| parche | campeon | rol | participaciones | winrate_pct | kda_global | clasificacion_tier |
| --- | --- | --- | --- | --- | --- | --- |
| 16.20 | Caitlyn | ADC | 11 | 63.64 | 2.62 | Destacado en la muestra |
| 16.20 | Viktor | MIDDLE | 14 | 57.14 | 2.71 | Destacado en la muestra |
| 16.20 | Yone | MIDDLE | 11 | 54.55 | 2.00 | Destacado en la muestra |
| 16.20 | Lulu | SUPPORT | 20 | 50.00 | 3.25 | No supera el umbral |
| 16.20 | Jinx | ADC | 15 | 46.67 | 2.07 | No supera el umbral |
| 16.20 | Camille | TOP | 11 | 45.45 | 2.16 | No supera el umbral |
| 16.20 | MonkeyKing | JUNGLE | 12 | 33.33 | 2.63 | No supera el umbral |
| 16.20 | Tristana | ADC | 11 | 27.27 | 2.07 | No supera el umbral |
| 16.19 | Lulu | SUPPORT | 11 | 72.73 | 4.15 | Destacado en la muestra |
| 16.19 | Caitlyn | ADC | 11 | 63.64 | 2.10 | Destacado en la muestra |
| 16.19 | Chogath | JUNGLE | 11 | 63.64 | 2.60 | Destacado en la muestra |
| 16.19 | Jinx | ADC | 11 | 63.64 | 1.97 | Destacado en la muestra |
| 16.19 | Zeri | ADC | 10 | 60.00 | 3.28 | Destacado en la muestra |
| 16.19 | LeeSin | JUNGLE | 14 | 50.00 | 3.44 | No supera el umbral |
| 16.19 | Ahri | MIDDLE | 10 | 50.00 | 2.44 | No supera el umbral |
| 16.19 | Jhin | ADC | 10 | 40.00 | 2.05 | No supera el umbral |
| 16.19 | Ryze | MIDDLE | 13 | 38.46 | 2.22 | No supera el umbral |
| 16.19 | Nami | SUPPORT | 15 | 33.33 | 3.21 | No supera el umbral |
| 16.19 | Graves | JUNGLE | 10 | 30.00 | 1.66 | No supera el umbral |
| 16.18 | Akali | MIDDLE | 11 | 81.82 | 3.06 | Destacado en la muestra |
| 16.18 | Thresh | SUPPORT | 15 | 73.33 | 3.71 | Destacado en la muestra |
| 16.18 | Jhin | ADC | 13 | 69.23 | 3.60 | Destacado en la muestra |
| 16.18 | Caitlyn | ADC | 20 | 65.00 | 2.75 | Destacado en la muestra |
| 16.18 | Jinx | ADC | 17 | 64.71 | 3.01 | Destacado en la muestra |
| 16.18 | Kayn | JUNGLE | 11 | 63.64 | 2.28 | Destacado en la muestra |
