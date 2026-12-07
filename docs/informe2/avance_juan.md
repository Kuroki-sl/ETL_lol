# Avance vertical de Juan: campeones y meta observado (KPI 1 y KPI 5)

Este documento registra el avance vertical correspondiente a los indicadores **KPI 1 (mejores campeones por jugador y rol)** y **KPI 5 (meta observado por campeón, rol y parche)**: definición de usuarios y decisiones, fichas completas, diseño propuesto en estructura **Dashboard, Analysis y Reporting (DAR)** para Qlik Sense Desktop, reglas de alcance de filtros y validación con cero diferencias frente a PostgreSQL. Los perfiles y decisiones siguen alineados con la propuesta grupal en [`responsabilidades_equipo.md`](responsabilidades_equipo.md), pendientes de cierre conjunto para el informe final.

---

## Usuarios y decisiones

| Perfil / Rol | Forma de consumo | Preguntas clave (KPI 1 y KPI 5) | Decisiones que apoya | Frecuencia y nivel de detalle |
| --- | --- | --- | --- | --- |
| **Jugador competitivo** | Usuario operativo | ¿Con qué campeones y roles obtengo mejores resultados en clasificatorias? ¿Qué campeones ya superan mi meta de 55 % con muestra suficiente y cuáles siguen en muestra corta? ¿Qué opciones destacan en el parche actual de mi rol para probar en práctica? | Priorizar o depurar el *champion pool* antes de entrar a cola Solo/Duo; evitar abandonar o confirmar campeones con menos de 5 partidas; identificar campeones del parche vigente para practicar. | Después de una sesión o semanalmente; resumen ejecutivo en Dashboard y detalle completo por campeón/rol en Reporting. |
| **Entrenador o analista** | *Power User* | ¿Qué campeones explican el rendimiento de un jugador en su rol principal? ¿Existe una brecha entre el volumen jugado y el winrate (por ejemplo, insistir en un campeón bajo meta)? ¿Qué campeones muestran consistencia en varios parches consecutivos en la muestra? | Recomendar ajustes concretos al *champion pool*, contrastar resultados individuales (KPI 1) contra el comportamiento de la muestra por parche (KPI 5) y planificar sesiones de práctica por rol. | Semanalmente o al cambiar de parche; comparaciones exploratorias y segmentaciones en Analysis. |
| **Coordinador de grupo de jugadores** | Ejecutivo / consumidor pasivo | ¿Qué porcentaje de opciones del grupo cumple la meta de winrate? ¿Qué campeones concentran mayor presencia y efectividad en los parches recientes de las partidas monitoreadas? | Orientar prioridades generales de práctica del grupo y revisar reportes consolidados exportables sin ejecutar SQL manualmente. | Periódicamente o por parche; vista agregada en Dashboard y tablas exportables en Reporting. |

Estos perfiles representan roles potenciales del caso de gestión y no suponen entrevistas previas a usuarios reales. Las diferencias observadas orientan decisiones de práctica y no demuestran causalidad ni garantizan un ascenso de rango.

---

## Ficha KPI 1: rendimiento y tasa de victorias por campeón y rol del jugador

| Campo | Definición |
| --- | --- |
| **Nombre** | KPI 1 — Rendimiento y tasa de victorias por campeón y rol del jugador (`mejores_campeones`). |
| **Objetivo** | Identificar con qué campeones y en qué rol obtiene mejores resultados cada jugador en clasificatorias Solo/Duo, ordenando candidatos con un puntaje compuesto y protegiendo la lectura frente a muestras pequeñas. |
| **Fórmula** | **Winrate (%):** `100 × victorias / partidas`. **KDA agregado del período:** `(Σ asesinatos + Σ asistencias) / MAX(Σ muertes, 1)` (sin promediar KDA por partida). **Puntaje compuesto (0–100, calculado solo desde ≥ 3 partidas):** `0,60 × Winrate(%) + 0,25 × MIN(100, 20 × KDA) + 0,15 × MIN(100, 2 × Partidas)`. El componente de KDA satura en `5,0` y el de volumen en `50` partidas. |
| **Fuente y trazabilidad** | Riot Account-V1 y Match-V5 → `raw.raw_perfil_jugador` y `raw.raw_partidas` → `staging.stg_partidas` → `dw.fact_partidas` y `dw.dim_jugador` → `mart.kpi_01_mejores_campeones` → `bi.v_kpi_01_campeones`. Solo clasificatorias Solo/Duo (`queue_id = 420`) sin remakes (`< 5 min`) y roles canónicos (`TOP`, `JUNGLE`, `MIDDLE`, `ADC`, `SUPPORT`). |
| **Granularidad** | Una fila por combinación única `(puuid, campeon, rol)` acumulada en el histórico cargado. |
| **Periodicidad** | Se recalcula al ejecutar `dag_03_calculo_kpis` (o `dag_00_pipeline_completo`) sobre los hechos disponibles en `dw.fact_partidas`; no corresponde automáticamente a una ventana móvil fija. |
| **Meta y umbrales** | **Tres tramos explícitos de muestra:** **(1) Menos de 3 partidas (`< 3`):** `MUESTRA INSUFICIENTE`, `puntaje_compuesto = NULL`, `cumple_meta = NULL` (`Sin Evaluar (<5 part.)`); **(2) De 3 a 4 partidas (`3–4`):** `MUESTRA CORTA` (nivel exploratorio), calcula `puntaje_compuesto` para visibilidad, pero mantiene `cumple_meta = NULL` (`Sin Evaluar (<5 part.)`) sin declarar cumplimiento; **(3) Desde 5 partidas (`≥ 5`):** `MINIMO DE MUESTRA ALCANZADO`, evalúa la meta operativa **Winrate > 55,0 %** (`Cumple Meta (>55%)` vs `Bajo Meta (<=55%)`). |
| **Usuario responsable propuesto** | Jugador competitivo; entrenador/analista como usuario de apoyo. |
| **Decisión que apoya** | Priorizar campeones efectivos en el *champion pool*, mantener en observación opciones exploratorias de 3–4 partidas y revisar o reducir picks frecuentes con winrate bajo la meta. |
| **Alcance y limitaciones** | Evalúa únicamente las partidas Solo/Duo recolectadas para la muestra del proyecto. Los cortes de `3`, `5` partidas y el umbral `> 55 %` son reglas operativas del equipo, no estándares oficiales de Riot ni pruebas de significancia estadística. La tabla `mart.kpi_01_mejores_campeones` incluye a todos los participantes presentes en `dw.fact_partidas` (incluidos `Jugador_xxxxxx`), por lo que en el BI debe filtrarse por `es_cohorte_objetivo` o por un `nombre_completo` específico. No existe una fila agregada `GENERAL` por campeón sin rol: si se agrupa por campeón en Qlik, debe ponderarse `Sum(kpi1_victorias) / Sum(kpi1_partidas)` y nunca promediar `kpi1_winrate_pct`. |

---

## Ficha KPI 5: meta observado por campeón, rol y parche

| Campo | Definición |
| --- | --- |
| **Nombre** | KPI 5 — Meta observado por campeón, rol y parche (`tierlist_meta_vs_otp`). |
| **Objetivo** | Identificar qué combinaciones de campeón y rol muestran mayor tasa de victorias en cada parche dentro de las partidas recolectadas, separando los resultados con volumen suficiente de las apariciones aisladas o casos extremos. |
| **Fórmula** | **Winrate observado (%):** `100 × victorias de participantes con campeón c en rol r y parche p / participaciones totales con (c, r, p)`. **KDA global agregado:** `(Σ asesinatos + Σ asistencias) / MAX(Σ muertes, 1)` sobre todas las participaciones de `(c, r, p)`. |
| **Fuente y trazabilidad** | Riot Match-V5 (`info.participants` e `info.gameVersion` truncado a `mayor.menor`) → `raw.raw_partidas` → `staging.stg_partidas` → `dw.fact_partidas` → `mart.kpi_05_tierlist_meta_vs_otp` → `bi.v_kpi_05_meta_parche`. Solo clasificatorias Solo/Duo (`queue_id = 420`) sin remakes (`< 5 min`), considerando los **10 participantes** de cada partida única (`(match_id, puuid)` deduplicado). |
| **Granularidad** | Una fila por combinación única `(campeon, rol, parche)` en la muestra global de participantes. |
| **Periodicidad** | Se recalcula al ejecutar `dag_03_calculo_kpis` sobre todo el histórico cargado en `dw.fact_partidas`, segmentado por parche (`gameVersion`). |
| **Meta y umbral** | **Mínimo operativo de 10 participaciones** por `(campeon, rol, parche)`: **(1) `< 10` participaciones:** `Muestra insuficiente` (se muestra para trazabilidad, sin declarar dominancia); **(2) `≥ 10` participaciones y Winrate > 52,0 %:** `Destacado en la muestra`; **(3) `≥ 10` participaciones y Winrate ≤ 52,0 %:** `No supera el umbral`. |
| **Usuario responsable propuesto** | Entrenador o analista de rendimiento; jugador competitivo y coordinador como usuarios de apoyo. |
| **Decisión que apoya** | Detectar campeones con desempeño consistente en parches recientes de la muestra para proponer opciones de práctica, comparar elecciones personales (KPI 1) con el contexto del parche y revisar cambios de rendimiento entre parches. |
| **Alcance, limitaciones y orden de parches** | Describe exclusivamente el **meta observado en las partidas recolectadas** (partidas de los jugadores monitoreados y los 9 participantes adicionales de cada encuentro); **no representa a todo el servidor LAS ni a todos los rangos**. Además, el mínimo de `10` participaciones reduce la influencia de muestras diminutas, pero **no clasifica jugadores OTP ni elimina el sesgo de concentración** cuando un mismo especialista aporta casi todas las participaciones de un campeón en un parche. Como `kpi5_parche` se almacena como texto (`'16.7'`, `'16.19'`, `'16.20'`), tanto en SQL como en Qlik debe aplicarse **orden numérico (`mayor.menor`)** para evitar el error lexicográfico que ubica `'16.7'` por delante de `'16.19'`. |

---

## Propuesta de implementación DAR en Qlik Sense

Utilizando el script de carga común [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs) (`KPI01_Campeones` y `KPI05_MetaParche`):

| Nivel DAR | KPI 1 (`KPI01_Campeones`) | KPI 5 (`KPI05_MetaParche`) |
| --- | --- | --- |
| **Dashboard** | Con selección única de jugador (`GetSelectedCount(nombre_completo) = 1`): tarjeta con **cantidad y % de campeones evaluables que cumplen meta** (`kpi1_cumple_meta = -1` sobre `kpi1_partidas >= 5`) y tarjeta con el **mejor campeón por `kpi1_puntaje_compuesto`** (`>= 5` partidas), aclarando que cubre el histórico cargado. Sin jugador seleccionado, mostrar mensaje guía o resumen filtrado únicamente a `es_cohorte_objetivo = -1` (nunca promediar porcentajes sin ponderar). | Tarjeta con **combinaciones «Destacado en la muestra»** (`Count({<kpi5_clasificacion_tier={'Destacado en la muestra'}>} kpi5_campeon)`) y total de combinaciones evaluables (`kpi5_partidas_totales >= 10`), acompañado del filtro de `kpi5_parche` (ordenado numéricamente) y una nota visible que indique su carácter de **muestra global (isla analítica)**. |
| **Analysis** | **Scatter plot (gráfico de dispersión):** eje X = `kpi1_partidas`, eje Y = `kpi1_winrate_pct`, tamaño = `kpi1_puntaje_compuesto` (o `kpi1_kda`), color por `kpi1_cumple_meta_label` (`Cumple Meta (>55%)` en verde, `Bajo Meta (<=55%)` en rojo, `Sin Evaluar (<5 part.)` en gris/ámbar), línea de referencia horizontal en `55` y vertical en `5` partidas. Filtros explícitos de `nombre_completo`, `kpi1_rol` y `kpi1_estado_muestra` (permitiendo ocultar `MUESTRA INSUFICIENTE` `< 3`). | **Bloque claramente separado como Isla Analítica** con filtros propios (`kpi5_parche`, `kpi5_rol`, `kpi5_clasificacion_tier`): gráfico de barras horizontales de `kpi5_winrate_pct` por `kpi5_campeon` + `kpi5_rol` (filtrado a `kpi5_partidas_totales >= 10`, línea de referencia en `52`, color por `kpi5_clasificacion_tier`) y comparativa entre parches ordenada numéricamente con `SubField(kpi5_parche, '.', 1)*100 + SubField(kpi5_parche, '.', 2)`. |
| **Reporting** | Tabla exportable a Excel con `kpi1_nombre_jugador`, `kpi1_campeon`, `kpi1_rol`, `kpi1_partidas`, `kpi1_victorias`, `kpi1_derrotas`, `kpi1_winrate_pct`, `kpi1_kda`, `kpi1_puntaje_compuesto`, `kpi1_estado_muestra` y `kpi1_cumple_meta_label`. | Tabla exportable a Excel con `kpi5_parche`, `kpi5_campeon`, `kpi5_rol`, `kpi5_partidas_totales`, `kpi5_winrate_pct`, `kpi5_kda_global` y `kpi5_clasificacion_tier`, ordenada numéricamente por parche y luego por `kpi5_winrate_pct` descendente. |

### Nota explícita sobre alcance de filtros en Qlik Sense

1. **`KPI01_Campeones` es un agregado histórico precalculado asociado únicamente por `puuid` a `DimJugador`:**
   - Seleccionar `nombre_completo` o `es_cohorte_objetivo` filtra directamente las filas de `KPI01_Campeones`.
   - **Los filtros de `fecha`, `parche`, `bloque_horario`, `campeon` o `rol` de `FactPartidas` / `DimTiempo` NO recalculan el winrate, KDA ni puntaje del KPI 1**; a lo sumo restringen qué jugadores (`puuid`) permanecen asociados. Para segmentar KPI 1 por rol, campeón o tramo de muestra deben usarse sus propios campos prefijados (`kpi1_rol`, `kpi1_campeon`, `kpi1_estado_muestra`, `kpi1_cumple_meta_label`).
   - No rotular las tarjetas del KPI 1 como «del parche seleccionado» ni «del período filtrado».
2. **`KPI05_MetaParche` es una isla analítica independiente:**
   - En [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs), `KPI05_MetaParche` no comparte ninguna llave con `DimJugador`, `DimTiempo` ni `FactPartidas` (evitando así llaves sintéticas `$Syn` y referencias circulares).
   - **En consecuencia, seleccionar un jugador (`nombre_completo`), una fecha (`fecha`) o un parche de `FactPartidas` NO afecta ni filtra `KPI05_MetaParche`.**
   - Debe presentarse en una zona visualmente diferenciada con sus **propios paneles de filtro** (`kpi5_parche`, `kpi5_rol`, `kpi5_clasificacion_tier`), explicando claramente en la interfaz y en la exposición que refleja el agregado de los 10 participantes por partida.
3. **Formato de porcentajes y estado vacío:**
   - Tanto `kpi1_winrate_pct` como `kpi5_winrate_pct` vienen en escala `0–100` (por ejemplo `87,50`), no en `0–1`. Formatear con `Num(..., '#.##0,00') & '%'` o dividir por `100` antes de aplicar formato `%`, evitando multiplicar por 100 por error.
   - Proteger las expresiones de tarjetas con `Alt(..., 0)` o `If(Count(...) = 0, '-', ...)` para que las vistas queden limpias tras ejecutar `Reset-DemoEmpty.ps1` y recargar Qlik.
4. **Orden numérico de parches en Qlik Sense:**
   - Configurar el orden de `kpi5_parche` (en filtros y gráficos) mediante la expresión numérica `Num(SubField(kpi5_parche, '.', 1)) * 100 + Num(SubField(kpi5_parche, '.', 2))` en orden descendente, garantizando que `16.21 > 16.20 > 16.19 > 16.18 > ... > 16.7`.

---

## Validación y evidencia

### Comprobación de la base local — 7 de diciembre de 2026

Se restauró localmente el respaldo `gestion_lol_20261028_231701_761.dump`, se aplicó `.\scripts\Init-BiLayer.ps1`, se reprocesó el pipeline desde la capa `raw` mediante `dag_00_pipeline_completo` con `{"solo_procesar_raw": true}` y se ejecutó [`sql/07_validacion_kpi_01_05.sql`](../../sql/07_validacion_kpi_01_05.sql).

- **Volumen verificado en la captura local:** `970` partidas en `raw.raw_partidas`, `907` partidas únicas Solo/Duo y **`9.070` participaciones** en `dw.fact_partidas` (entre `2024-12-13` y `2026-10-28` hora local de Chile), `6.506` jugadores totales en `dw.dim_jugador` (`13` perfiles nombrados en `bi.v_dim_jugador` con `es_cohorte_objetivo = TRUE`, correspondientes a los 10 jugadores de la cohorte activa más 3 perfiles históricos presentes en `raw.raw_perfil_jugador`).
- **Normalización de roles verificada en `dw.fact_partidas`:** exactamente `1.814` participaciones en cada uno de los 5 roles canónicos (`ADC`, `JUNGLE`, `MIDDLE`, `SUPPORT`, `TOP`), sin registros residuales `BOTTOM`, `UTILITY` ni `SIN_ROL`.
- **Validación KPI 1 (`7.910` filas en `mart.kpi_01_mejores_campeones` y `bi.v_kpi_01_campeones`):** **0 diferencias** frente a `dw.fact_partidas` en partidas, victorias, derrotas, winrate, KDA agregado, puntaje compuesto, `estado_muestra`, `cumple_meta` y `kpi1_cumple_meta_label`.
- **Validación KPI 5 (`3.994` filas en `mart.kpi_05_tierlist_meta_vs_otp` y `bi.v_kpi_05_meta_parche`):** **0 diferencias** frente a `dw.fact_partidas` en `partidas_totales`, `winrate_global_pct`, `kda_global` y `clasificacion_tier` por `(campeon, rol, parche)`.

---

### Ejemplo verificable 1 (KPI 1): champion pool de `Frikz#xoro`

En la captura local, `Frikz#xoro` registra **116 partidas Solo/Duo** entre el `13-12-2024` y el `23-10-2026` (`62` victorias, winrate global `53,45 %`), distribuidas en **47 combinaciones `(campeon, rol)`**:
- **`MINIMO DE MUESTRA ALCANZADO` (`≥ 5` partidas):** `8` combinaciones (`59` partidas acumuladas) — **`6` cumplen meta (`> 55 %`)** (`40` partidas) y **`2` bajo meta (`≤ 55 %`)** (`19` partidas).
- **`MUESTRA CORTA` (`3–4` partidas, exploratorio):** `5` combinaciones (`17` partidas), con puntaje calculado pero `Sin Evaluar (<5 part.)`.
- **`MUESTRA INSUFICIENTE` (`< 3` partidas):** `34` combinaciones (`40` partidas), sin puntaje ni evaluación de meta.

Detalle completo de las **13 combinaciones con `≥ 3` partidas** desde `bi.v_kpi_01_campeones`:

| Campeón | Rol | Partidas | Victorias | Derrotas | Winrate | KDA | Puntaje | Estado de muestra | Estado meta |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| **Ekko** | MIDDLE | 8 | 7 | 1 | 87,50 % | 3,86 | **74,20** | `MINIMO DE MUESTRA ALCANZADO` | `Cumple Meta (>55%)` |
| **Locke** | MIDDLE | 7 | 5 | 2 | 71,43 % | 2,92 | **59,56** | `MINIMO DE MUESTRA ALCANZADO` | `Cumple Meta (>55%)` |
| Ashe | ADC | 3 | 2 | 1 | 66,67 % | 2,45 | 53,15 | `MUESTRA CORTA` | `Sin Evaluar (<5 part.)` |
| Ahri | MIDDLE | 3 | 2 | 1 | 66,67 % | 2,42 | 53,00 | `MUESTRA CORTA` | `Sin Evaluar (<5 part.)` |
| **Ekko** | JUNGLE | 8 | 5 | 3 | 62,50 % | 2,11 | **50,45** | `MINIMO DE MUESTRA ALCANZADO` | `Cumple Meta (>55%)` |
| Diana | MIDDLE | 5 | 3 | 2 | 60,00 % | 2,15 | 48,25 | `MINIMO DE MUESTRA ALCANZADO` | `Cumple Meta (>55%)` |
| Cassiopeia | MIDDLE | 7 | 4 | 3 | 57,14 % | 2,04 | 46,58 | `MINIMO DE MUESTRA ALCANZADO` | `Cumple Meta (>55%)` |
| Yone | MIDDLE | 5 | 3 | 2 | 60,00 % | 1,26 | 43,80 | `MINIMO DE MUESTRA ALCANZADO` | `Cumple Meta (>55%)` |
| Syndra | MIDDLE | 6 | 3 | 3 | 50,00 % | 2,04 | 42,00 | `MINIMO DE MUESTRA ALCANZADO` | `Bajo Meta (<=55%)` |
| Viktor | MIDDLE | 4 | 2 | 2 | 50,00 % | 1,87 | 40,55 | `MUESTRA CORTA` | `Sin Evaluar (<5 part.)` |
| **Ryze** | MIDDLE | **13** | 5 | 8 | **38,46 %** | 2,14 | **37,68** | `MINIMO DE MUESTRA ALCANZADO` | `Bajo Meta (<=55%)` |
| Hwei | MIDDLE | 3 | 1 | 2 | 33,33 % | 1,69 | 29,35 | `MUESTRA CORTA` | `Sin Evaluar (<5 part.)` |
| Zed | MIDDLE | 4 | 0 | 4 | 0,00 % | 0,96 | 6,00 | `MUESTRA CORTA` | `Sin Evaluar (<5 part.)` |

*(Nota: a nivel de los 13 perfiles nombrados en `bi.v_kpi_01_campeones`, `28` combinaciones cumplen la meta y `20` quedan bajo meta; también destaca `Tomoko Kuroki#Kuro` con `Soraka` en `SUPPORT`: `43` partidas, `32` victorias, `74,42 %` winrate, KDA `3,32` y puntaje `74,15`, mostrando cómo el volumen alto consolida el puntaje compuesto.)*

- **Hallazgo real propuesto (KPI 1):** El campeón más jugado por `Frikz#xoro` es **`Ryze` en `MIDDLE` (`13` partidas)**, pero presenta un winrate de **`38,46 %`** (`5` victorias, `8` derrotas, puntaje `37,68`), quedando claramente en `Bajo Meta (<=55%)`. En contraste, **`Ekko` (`MIDDLE`, `8` partidas, `87,50 %`, KDA `3,86`, puntaje `74,20`)** y **`Locke` (`MIDDLE`, `7` partidas, `71,43 %`, puntaje `59,56`)** superan ampliamente la meta, y `34` combinaciones adicionales con 1–2 partidas acumulan `40` juegos (`34,5 %` del total) dispersos en `MUESTRA INSUFICIENTE`. Además, `Ashe (ADC)` y `Ahri (MIDDLE)` exhiben `66,67 %` con solo `3` partidas, quedando correctamente protegidos en `MUESTRA CORTA` sin afirmarse cumplimiento de meta.
- **Limitaciones:** Las muestras individuales de `5` a `13` partidas siguen siendo acotadas (un cambio de 1–2 partidas modifica sustancialmente el porcentaje) y el agregado histórico mezcla distintos parches del período `2024-12-13` a `2026-10-23`. Además, el nombre `Locke` proviene literalmente del campo `championName` almacenado en el payload Match-V5 del respaldo.
- **Acción recomendada:** Concentrar las sesiones clasificatorias en un *champion pool* más acotado en `MIDDLE` priorizando las opciones ya validadas sobre la meta (`Ekko`, `Locke`, `Cassiopeia`/`Diana`), reducir la dispersión de selecciones ocasionales de 1–2 partidas y pausar temporalmente `Ryze` en Solo/Duo hasta revisar sus partidas o practicarlo fuera de clasificatorias. Para `Ashe` y `Ahri`, acumular al menos `5` partidas antes de decidir su incorporación definitiva.

---

### Ejemplo verificable 2 (KPI 5): consistencia multi-parche vs sesgo de concentración en el meta observado

Sobre las **`3.994` combinaciones `(campeon, rol, parche)`** (en `40` parches desde `14.24` hasta `16.21`, `9.070` participaciones totales):
- **`Destacado en la muestra` (`≥ 10` participaciones y `> 52 %`):** `38` combinaciones (`490` participaciones).
- **`No supera el umbral` (`≥ 10` participaciones y `≤ 52 %`):** `40` combinaciones (`550` participaciones).
- **`Muestra insuficiente` (`< 10` participaciones):** `3.916` combinaciones (`8.030` participaciones — `98,05 %` de las combinaciones), lo que evidencia por qué es indispensable filtrar y visibilizar el umbral de muestra mínima.

Resultados verificables seleccionados desde `bi.v_kpi_05_meta_parche` (ordenados **numéricamente** por parche descendente, más verificación de jugadores distintos en `dw.fact_partidas`):

| Parche | Campeón | Rol | Participaciones | Jugadores distintos (DW) | Winrate | KDA global | Clasificación tier |
| --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| `16.20` | **Caitlyn** | ADC | 11 | 11 | **63,64 %** | 2,62 | `Destacado en la muestra` |
| `16.19` | **Caitlyn** | ADC | 11 | 11 | **63,64 %** | 2,10 | `Destacado en la muestra` |
| `16.18` | **Caitlyn** | ADC | 20 | 20 | **65,00 %** | 2,75 | `Destacado en la muestra` |
| `16.17` | Caitlyn | ADC | 10 | 7 | 50,00 % | 1,84 | `No supera el umbral` |
| `16.20` | **Lulu** | SUPPORT | 20 | 14 | 50,00 % | 3,25 | `No supera el umbral` |
| `16.19` | **Lulu** | SUPPORT | 11 | 8 | **72,73 %** | 4,15 | `Destacado en la muestra` |
| `16.18` | **Lulu** | SUPPORT | 27 | 16 | 37,04 % | 3,46 | `No supera el umbral` |
| `15.15` | **Soraka** | SUPPORT | 14 | **2** | **85,71 %** | 3,72 | `Destacado en la muestra` |
| `15.14` | **Soraka** | SUPPORT | 19 | **1** | **84,21 %** | 3,76 | `Destacado en la muestra` |

*(También destacan en los parches más recientes con orden numérico correcto: en `16.20`, `Viktor MIDDLE` con `14` participaciones y `57,14 %` y `Yone MIDDLE` con `11` y `54,55 %`; en `16.18`, `Akali MIDDLE` con `11` y `81,82 %` y `Thresh SUPPORT` con `15` y `73,33 %`. El parche más nuevo, `16.21`, suma `290` participaciones y `0` combinaciones con `≥ 10`, quedando 100 % en `Muestra insuficiente`.)*

- **Hallazgo real propuesto (KPI 5):** **`Caitlyn` en `ADC`** es la opción más consistente en la ventana reciente de la muestra: clasifica como **`Destacado en la muestra` en tres parches consecutivos (`16.18`: `65,00 %` en 20 participaciones; `16.19`: `63,64 %` en 11; `16.20`: `63,64 %` en 11)**, con todas las participaciones aportadas por **jugadores distintos** (`20/20`, `11/11` y `11/11`), tras haber estado en `50,00 %` en `16.17`. En cambio, **`Lulu` (`SUPPORT`)** muestra fuerte volatilidad entre parches (`37,04 %` en `16.18`, `72,73 %` en `16.19` y `50,00 %` en `16.20`), y **`Soraka` (`SUPPORT`)** en `15.14` (`84,21 %`, `19` participaciones) y `15.15` (`85,71 %`, `14` participaciones) ilustra empíricamente el **sesgo de concentración**: en `15.14` las `19` participaciones corresponden a **un único jugador** (`Tomoko Kuroki#Kuro`).
- **Limitaciones:** La muestra proviene únicamente de las `907` partidas asociadas a los jugadores monitoreados (no representa el meta oficial de todo LAS ni de otros rangos). Además, el `98,05 %` de las combinaciones `(campeon, rol, parche)` no alcanza el piso de `10` participaciones (incluyendo todo el parche `16.21`), y el umbral `≥ 10` mitiga muestras diminutas pero no impide que un especialista frecuente concentre una combinación (como ocurre con `Soraka` en `15.14`/`15.15`).
- **Acción recomendada:** Para jugadores de rol `ADC` y analistas del equipo, considerar **`Caitlyn`** como candidata prioritaria de prueba y preparación de enfrentamientos en la ventana `16.18`–`16.20` (por su consistencia multi-parche sin concentración en un solo jugador), monitorear antes de concluir sobre `16.21` hasta reunir `≥ 10` participaciones, y verificar siempre si un campeón destacado en KPI 5 responde a múltiples jugadores o a un caso concentrado antes de recomendarlo al grupo.

---

### Comandos de reproducción y validación

Con PostgreSQL levantado, la capa BI inicializada (`.\scripts\Init-BiLayer.ps1`) y los KPI recalculados:

```powershell
# 1. Validación completa de solo lectura para KPI 1 y KPI 5 (esperado: 0 diferencias)
Get-Content .\sql\07_validacion_kpi_01_05.sql -Raw |
  docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol

# 2. Consultas analíticas originales de E2 (KPI 1 y KPI 5)
Get-Content .\sql\02_consulta_kpi_01_jugador.sql -Raw |
  docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol

Get-Content .\sql\04_consulta_kpi_03_05_rol_meta.sql -Raw |
  docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol
```

Estos resultados corresponden a la captura local validada el `7 de diciembre de 2026` (`9.070` participaciones en `dw.fact_partidas`). Deben volver a comprobarse si el equipo adopta un respaldo `.dump` diferente antes del cierre final.

---

## Estado del avance y pendientes de Juan

**Estado actual (7 de diciembre de 2026):**
- Entorno local Docker (PostgreSQL expuesto en puerto `5433`) y reproceso desde la capa `raw` (`{"solo_procesar_raw": true}`) operativos y validados con **0 diferencias** mediante [`sql/07_validacion_kpi_01_05.sql`](../../sql/07_validacion_kpi_01_05.sql) y roles normalizados (`ADC`/`SUPPORT`).
- **Qlik Sense Desktop** instalado, autenticado y conectado a `localhost:5433` (`gestion_lol`, usuario solo lectura `bi_reader`), con [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs) cargado limpiamente (**0 tablas `$Syn` y 0 referencias circulares**).
- Creadas las **3 hojas base DAR** (`Dashboard`, `Analysis`, `Reporting`) listas para poblar con los gráficos y tablas en la siguiente sesión (el archivo `.qvf` aún no se sube al repositorio hasta poblar las vistas).

**Checklist:**
- [x] Levantar entorno local Docker (PostgreSQL puerto `5433`), aplicar `Init-BiLayer.ps1`, reprocesar desde `raw` (`solo_procesar_raw: true`) y validar **0 diferencias** con [`sql/07_validacion_kpi_01_05.sql`](../../sql/07_validacion_kpi_01_05.sql).
- [x] Definir perfiles de usuario, preguntas clave y decisiones para KPI 1 y KPI 5.
- [x] Completar fichas de 8 campos para KPI 1 (tramos `< 3`, `3–4`, `≥ 5`) y KPI 5 (10 participantes, umbral `≥ 10`, orden numérico de parches).
- [x] Documentar hallazgos reales verificables, limitaciones y acciones recomendadas para KPI 1 y KPI 5, además del alcance de filtros en Qlik Sense.
- [x] Instalar, autenticar y conectar Qlik Sense Desktop a `localhost:5433` (`gestion_lol`, `bi_reader`), cargar [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs) con **0 `$Syn` y 0 referencias circulares** y crear las 3 hojas base DAR (`Dashboard`, `Analysis`, `Reporting`).
- [ ] Poblar las 3 hojas DAR (`Dashboard`, `Analysis`, `Reporting`) con los gráficos y tablas de KPI 1 y KPI 5, comprobar exportación a Excel y versionar el `.qvf` integrado.
- [ ] Verificar estado vacío en Qlik Sense tras `.\scripts\Reset-DemoEmpty.ps1` y repoblación con `{"solo_procesar_raw": true}`.
- [ ] Alinear con Joaquín y Sergio un único respaldo `.dump` vigente y la aplicación `.qvf` integrada del equipo.
- [ ] Contrastar capturas 1:1 de KPI 1 y KPI 5 entre Qlik *Reporting* y el Agente Conversacional (`agente_bi/`).
- [ ] Incorporar capturas, fichas y hallazgos al informe PDF y a la presentación de 8–12 láminas, y ensayar la defensa grupal e individual.
