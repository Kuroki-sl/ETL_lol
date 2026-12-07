# Avance vertical de Joakin: horarios y actividad

Este documento registra el avance vertical de los KPI 2 y 4: definición, validación con PostgreSQL, implementación individual en Qlik y exportación de una tabla. Los perfiles y decisiones siguen siendo propuestas pendientes de acuerdo con el equipo.

## Usuarios y decisiones

El jugador competitivo consulta sus resultados después de una sesión o periódicamente para decidir qué hábitos observar y cómo organizar sus partidas. El analista revisa patrones por jugador con mayor detalle; el coordinador puede usar el resumen de actividad para conversar sobre la organización de las sesiones. Estos perfiles no suponen que se hayan entrevistado usuarios reales.

## Ficha KPI 2: winrate por bloque horario

| Campo | Definición |
| --- | --- |
| Objetivo | Comparar los resultados observados de un jugador por hora local con su winrate global. |
| Fórmula | 100 × victorias en el bloque / partidas en el bloque. La diferencia es winrate del bloque menos winrate global del jugador, en puntos porcentuales. |
| Fuente y trazabilidad | Riot Match-V5 → `raw.raw_partidas` → `staging.stg_partidas` → `dw.fact_partidas` y `dw.dim_tiempo` → `mart.kpi_02_winrate_horario` → `bi.v_kpi_02_horario`. Solo clasificatorias Solo/Duo (`queue_id = 420`). |
| Granularidad | Una fila por jugador y bloque horario de cuatro horas; fecha y hora de inicio en `America/Santiago`. |
| Periodicidad | Se recalcula cuando se ejecuta el DAG de KPI, sobre los datos disponibles; no equivale a un período móvil fijo. |
| Meta y umbral | Con menos de 10 partidas, el sistema muestra «muestra insuficiente». Con al menos 10, identifica una franja como favorable si el winrate supera el 50 % y el promedio personal. Son reglas operativas definidas para el ejercicio. |
| Usuario responsable propuesto | Jugador; analista como usuario de apoyo. |
| Decisión | Explorar cómo organizar sesiones y observar resultados posteriores; el horario no garantiza victorias. |
| Alcance de interpretación | Describe las partidas recolectadas. Las diferencias observadas sirven para orientar decisiones y no establecen una relación causal. |

## Ficha KPI 4: control de actividad diaria

| Campo | Definición |
| --- | --- |
| Objetivo | Mostrar volumen diario de partidas y tiempo acumulado para apoyar la organización de sesiones. |
| Fórmula | Partidas: conteo por jugador y fecha local de inicio. Horas: suma de duración en minutos / 60. Winrate diario: 100 × victorias / partidas, solo desde 5 partidas. |
| Fuente y trazabilidad | Riot Match-V5 → `raw.raw_partidas` → `staging.stg_partidas` → `dw.fact_partidas` y `dw.dim_tiempo` → `mart.kpi_04_control_actividad_diaria` → `bi.v_kpi_04_actividad_diaria`. Solo cola 420. |
| Granularidad | Una fila por jugador y fecha local de inicio de partida; no representa necesariamente una sesión continua. |
| Periodicidad | Se recalcula al ejecutar el DAG de KPI sobre los datos disponibles. |
| Meta y umbral | Se señala actividad elevada desde 7 partidas en un día; el winrate se muestra desde 5. Son umbrales operativos del proyecto. |
| Usuario responsable propuesto | Jugador; coordinador como usuario de apoyo. |
| Decisión | Revisar la distribución de partidas, planificar sesiones y considerar pausas. La alerta no diagnostica fatiga ni demuestra su causa. |
| Limitaciones | Solo considera partidas recolectadas; las horas suman duración de partida y no incluyen pausas ni tiempo fuera de partida. El día usa la fecha de inicio local. |

## Propuesta de implementación DAR en Qlik

Usar los campos del [script de carga](../../bi/qlik_load_script.qvs). Seleccionar **un jugador** mediante `nombre_completo` para interpretar sus resultados; mostrar un mensaje o requerir selección única si no hay exactamente uno. Mantener las otras vistas DAR del equipo en la misma aplicación.

| Nivel | KPI 2 | KPI 4 |
| --- | --- | --- |
| Dashboard | Resumen del winrate global y señal de franjas favorables con muestra suficiente; mostrar volumen y aclarar que cubre el histórico cargado. | Resumen de días con alerta y número máximo de partidas en un día; identificar el período como histórico o el período del filtro propio de KPI 4. |
| Analysis | Gráfico por `kpi2_bloque_horario`, ordenado por `kpi2_bloque_orden`, con `kpi2_winrate_pct`, promedio personal, volumen y `kpi2_recomendacion`. Distinguir muestras inferiores a 10. | Gráfico por `kpi4_fecha` de `kpi4_partidas_dia`, con referencia en 7, horas y winrate diario cuando exista. Permitir seleccionar fechas mediante el campo propio del KPI 4. |
| Reporting | Tabla con bloque, partidas, victorias, derrotas, winrate, promedio global, diferencia y recomendación. | Tabla con fecha, partidas, horas, winrate y estado de actividad. |

Los campos KPI 2 y KPI 4 son agregados precalculados asociados a las demás tablas por `puuid`. **Un filtro de fecha, campeón o rol de los hechos no recalcula estas métricas**: como máximo puede restringir los jugadores asociados. No rotularlos como indicadores del período filtrado. Para KPI 4 usar `kpi4_fecha` como filtro de sus filas. Para KPI 2, un análisis temporal real requiere un cálculo separado desde hechos y validación antes de incorporarlo.

Los valores de winrate de estas vistas están en escala 0–100; configurar el formato de porcentaje sin multiplicarlos inadvertidamente. Para varios jugadores no promediar porcentajes sin ponderar ni sumar los valores diarios como si fueran una única persona. Verificar los estados vacíos tras recargar desde una base sin datos procesados. La exportación de una tabla de Reporting se acuerda y comprueba a nivel de aplicación.

## Implementación individual realizada en Qlik Sense Desktop

**Fecha de trabajo: 6 de diciembre de 2026.** Se creó y guardó la aplicación `ETL LOL` en Qlik Sense Desktop, con conexión `PostgreSQL_GestionLol` a la base local `gestion_lol` mediante el rol de lectura `bi_reader`. Se cargó el script [`bi/qlik_load_script.qvs`](../../bi/qlik_load_script.qvs). La carga terminó correctamente: Qlik informó cero errores y cero claves sintéticas. El modelo mostró las tablas `FactPartidas`, `DimJugador`, `DimTiempo`, `KPI01_Campeones`, `KPI02_Horario`, `KPI03_CalificacionRol`, `KPI04_ActividadDiaria`, `KPI05_MetaParche` y `ETLAudit`.

Se construyeron tres hojas para los KPI 2 y 4:

| Hoja | Objetos incorporados | Comportamiento comprobado |
| --- | --- | --- |
| `Dashboard - Horarios y actividad` | Filtro de jugador; indicador de winrate global (`Avg(kpi2_winrate_global_pct)`) y máximo de partidas diarias (`Max(kpi4_partidas_dia)`). El segundo rótulo aclara el umbral de alerta de 7 o más partidas. | Con un jugador seleccionado se muestran los indicadores. Sin selección única, ambos muestran `-`. Los indicadores enlazan a Analysis y conservan la selección del jugador. |
| `Analisis - Horarios y actividad` | Filtro de jugador; gráfico de winrate por `kpi2_bloque_horario`; gráfico de partidas por `kpi4_fecha`; tabla de detalle del horario con bloque, partidas, recomendación/estado, winrate global y winrate del bloque. | Los gráficos requieren selección de un jugador: sus medidas usan `If(GetSelectedCount(nombre_completo)=1, ...)`. El horario compara la media del winrate de bloque; la serie diaria suma las partidas por fecha. La tabla permite consultar la recomendación y el volumen asociado. |
| `Reporting - Horarios y actividad` | Tabla diaria con estado, fecha, horas, jugador, partidas y winrate; tabla horaria con bloque, jugador, partidas, recomendación, victorias y winrate. | Se exportaron los datos de la tabla desde Qlik usando **Descargar como → Datos**. El archivo está en [`docs/informe2/Horarios - detalle por jugador(4f614d71-2f65-4630-a411-9669451a750c).xlsx`](Horarios%20-%20detalle%20por%20jugador%284f614d71-2f65-4630-a411-9669451a750c%29.xlsx). |

La navegación Dashboard → Analysis se comprobó desde los indicadores. Las tres hojas existen en la aplicación; la navegación restante puede realizarse con las flechas de hojas de Qlik. La exportación realizada corresponde a una tabla de Reporting, no a un PDF del informe final.

### Alcance de los filtros y lectura de los gráficos

- Seleccionar un jugador es necesario para interpretar las medidas de Dashboard y Analysis. La selección única evita mostrar un promedio simple de porcentajes de distintos jugadores.
- KPI 2 y KPI 4 son agregados precalculados por jugador. Los filtros sobre fecha, campeón o rol de `FactPartidas` no recalculan estos agregados. KPI 4 debe analizarse por su propio campo `kpi4_fecha`.
- La línea diaria conecta las fechas presentes en los datos; si faltan días entre observaciones, el segmento no representa partidas ni una tendencia continua durante esos días.
- El KPI del Dashboard `Maximo diario` muestra el máximo histórico disponible para el jugador seleccionado. Su texto incluye el umbral de 7 partidas; todavía no tiene codificación de color ni separa explícitamente días con alerta del valor máximo.
- La exportación Excel se generó desde Qlik y se guardó en la carpeta `docs/informe2`. El archivo conserva el detalle exportado de la tabla seleccionada.

### Estado del avance de Joakin

- [x] Definir fórmula, granularidad, fuente, umbrales, usuario y decisión para KPI 2 y KPI 4.
- [x] Contrastar los agregados de ambos KPI con `dw.fact_partidas`; las validaciones registradas arriba devolvieron cero diferencias.
- [x] Cargar el modelo desde Qlik y comprobar una carga exitosa, sin errores ni claves sintéticas.
- [x] Crear objetos de Dashboard, Analysis y Reporting para KPI 2 y KPI 4.
- [x] Comprobar selección única, estado sin jugador seleccionado y enlace desde Dashboard a Analysis.
- [x] Exportar una tabla de Reporting a Excel.
- [ ] Capturar evidencia organizada de las hojas y conservarla en la carpeta compartida del proyecto.
- [ ] Integrar estos objetos con los avances de Juan y Xexo en la aplicación acordada por el equipo.
- [ ] Revisar con el equipo nombres, estilo, filtros comunes y navegación final.
- [ ] Incorporar estos resultados al informe y la presentación grupal, que se prepararán después de integrar el trabajo.
- [ ] Ensayar la demostración grupal y la explicación individual de los KPI.

## Validación y evidencia

### Primera comprobación de la base local — 6 de diciembre de 2026

Se inició PostgreSQL y se ejecutó `sql/06_validacion_kpi_02_04.sql` contra la base local. En el momento de la consulta había 9.100 filas en `dw.fact_partidas`, 7.280 en `mart.kpi_02_winrate_horario` y 8.059 en `mart.kpi_04_control_actividad_diaria`. Las dos consultas devolvieron **cero diferencias** frente al DW para los conteos, victorias y winrate del KPI 2, y para los conteos, horas, winrate y alerta del KPI 4. Esta comprobación no valida las recomendaciones de texto, la conversión desde RAW, ni las visualizaciones de Qlik.

#### Ejemplo verificable: horario de Frikz#xoro

En las 116 partidas disponibles del jugador, iniciadas entre el 13-12-2024 y el 23-10-2026, se registran 62 victorias y un winrate global de 53,45 %. Las partidas disponibles no son necesariamente todas las partidas jugadas durante ese período.

| Bloque local | Partidas | Victorias | Winrate | Estado registrado |
| --- | ---: | ---: | ---: | --- |
| 00–03 | 14 | 9 | 64,29 % | Franja favorable en muestra |
| 04–07 | 1 | 0 | 0,00 % | Muestra insuficiente |
| 12–15 | 2 | 1 | 50,00 % | Muestra insuficiente |
| 16–19 | 18 | 11 | 61,11 % | Franja favorable en muestra |
| 20–23 | 81 | 41 | 50,62 % | Bajo promedio personal |

**Hallazgo propuesto:** 81 de las 116 partidas disponibles se jugaron entre las 20:00 y las 23:59; en ellas el winrate fue 50,62 %, frente al 53,45 % global. Los bloques 00–03 y 16–19 superaron el promedio, con 14 y 18 partidas respectivamente.

**Acción sugerida:** el jugador podría considerar los bloques 00–03 o 16–19 al planificar sesiones de práctica y luego comparar sus resultados. La observación no establece que el horario cause mejores resultados. No se encontraron partidas en el bloque 08–11 de la captura.

#### Ejemplo verificable: actividad de Frikz#xoro

El 10-01-2026 aparecen 7 partidas iniciadas en fecha local, 4,18 horas acumuladas y winrate diario de 71,43 %. El KPI activa la alerta por alcanzar las 7 partidas; no implica que el jugador estuviera fatigado ni que el tiempo represente una sesión continua. El 10-10-2026 aparecen 4 partidas y el winrate diario queda sin mostrar por el mínimo de 5.

Estos resultados describen la captura local consultada. Deben volver a comprobarse si se restaura otra base o cambian los datos antes de la entrega.

1. Para repetir la consulta del jugador, con PostgreSQL disponible y el DAG de KPI finalizado, ejecutar [`sql/03_consulta_kpi_02_04_horario_actividad.sql`](../../sql/03_consulta_kpi_02_04_horario_actividad.sql).
2. Para repetir la validación de solo lectura, ejecutar el siguiente comando; las consultas comparativas deberían devolver cero diferencias. Un resultado vacío con tablas igualmente vacías no demuestra que haya datos, por lo que también deben comprobarse los conteos del DW y de ambos KPI.

   ```powershell
   Get-Content .\sql\06_validacion_kpi_02_04.sql -Raw |
     docker compose exec -T lol-postgres psql -v ON_ERROR_STOP=1 -U postgres -d gestion_lol
   ```

3. Al integrar, repetir en Qlik la comparación de un bloque y un día con PostgreSQL, incluyendo muestra, winrate y umbral. Se probaron la selección de jugador, el estado sin selección y la navegación; las capturas organizadas del resultado quedan pendientes.
4. Conservar una captura o registro de la integración y su fecha. La [evidencia de la evaluación anterior](../informe1/avance_hu02.md) sirve de referencia histórica; no se debe presentar como resultado actual sin volver a comprobarla.
5. Elegir al menos un hallazgo real de la carga validada y presentar observación, jugador y período, muestra, limitación y acción sugerida; ejemplos locales ya están documentados arriba.

## Pendientes

- [ ] Acordar con el equipo los perfiles, el diseño y los filtros comunes.
- [x] Implementar los objetos de KPI 2 y KPI 4 en la aplicación local de Qlik y comprobar una exportación de tabla.
- [x] Ejecutar las consultas de validación con los datos locales; volver a ejecutarlas si cambia el respaldo o la carga.
- [x] Documentar ejemplos verificables y sus límites; aportar capturas y contenido al informe y la presentación grupal cuando se integren.
- [ ] Ensayar la explicación de ambos KPI y la navegación final conjunta de Dashboard, Analysis y Reporting.
