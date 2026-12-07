# Base de implementación Qlik para el informe

## Estado de la aplicación

La aplicación local `ETL LOL` se conecta a PostgreSQL mediante `PostgreSQL_GestionLol` y el rol de lectura `bi_reader`. La recarga realizada después de actualizar la captura terminó correctamente, con cero claves sintéticas. Se cargaron 9.100 filas en `FactPartidas` y las vistas: KPI 1, 7.936; KPI 2, 7.280; KPI 3, 7.002; KPI 4, 8.059; KPI 5, 4.001.

La app contiene tres hojas: `Dashboard - Horarios y actividad`, `Analysis - Horarios y actividad` y `Reporting - Horarios y actividad`.

| Hoja | Implementado y observado | Falta para cerrar la integración |
| --- | --- | --- |
| Dashboard | Filtros `nombre_completo` y `kpi5_parche`; tarjetas para mejor campeón, winrate global, mejor nota por rol, roles que logran la meta, máximo diario y combinaciones destacadas del parche. Con `Frikz#xoro` y parche `16.20` se observaron Ekko, 53,45 %, nota 6,8, un rol que cumple la meta, máximo diario de 7 y 3 destacados. El título corto «Destacados del parche» se visualiza completo. | Añadir descripciones/unidades donde ayuden. No agregar filtros que sugieran que KPI 5 responde al jugador: es una isla analítica con filtro propio de parche. |
| Analysis | Filtro de jugador; barras de winrate por horario, línea de partidas por día y detalle horario. Se añadieron barras de nota por rol (KPI 3) y winrate por campeón y rol (KPI 5). El primero exige un jugador seleccionado y diez partidas; el segundo exige un parche y diez partidas. El filtro de parche está en Dashboard y su selección se conserva entre hojas. | Añadir indicaciones visibles para seleccionar un jugador o parche y explicar que KPI 5 es global. Revisar las etiquetas y la navegación de campeones en el gráfico KPI 5. |
| Reporting | Tablas de actividad diaria y horario, gráfico de KPI 1 y tablas de detalle de KPI 1, KPI 3 y KPI 5. La tabla KPI 3 incluye rol, jugador, partidas, KDA, DPM, GPM, nota y estado. Se ocultó la fila de totales para evitar promedios entre roles sin interpretación válida. El gráfico KPI 1 muestra solo campeones con al menos cinco partidas. | Algunas columnas requieren desplazamiento horizontal; el intento de ampliar las tablas no modificó su tamaño. |

## Objetos propuestos para terminar KPI 3 y KPI 5

Los gráficos se configuraron con las expresiones indicadas abajo. La revisión de las cifras se limita a las selecciones y comprobaciones descritas en este documento.

### KPI 3 — Desempeño por rol

- Hoja Analysis: gráfico de barras con dimensión `kpi3_rol` y medida `If(GetSelectedCount(nombre_completo)=1, Avg({<kpi3_partidas={">=10"}>} kpi3_nota))`.
- Título: `Nota por rol (mínimo 10 partidas)`; eje: `Nota (escala 1–7)`.
- Filtro de jugador existente y subtítulo que solicita seleccionar un jugador. La dimensión excluye roles con menos de diez partidas; las notas de pocos juegos no deben interpretarse como evaluación estable.
- Reporting: tabla con jugador, rol, partidas, KDA, DPM, GPM, nota y estado de rendimiento.

### KPI 5 — Meta por parche

- Filtro `kpi5_parche` en Dashboard. En Analysis, gráfico con dimensiones `kpi5_campeon` y `kpi5_rol`, y medida `If(GetSelectedCount(kpi5_parche)=1, Avg({<kpi5_partidas_totales={">=10"}>} kpi5_winrate_pct))`.
- El gráfico usa una dimensión calculada que excluye combinaciones con menos de diez partidas, evitando categorías vacías al inicio. El eje indica `Winrate (%)` y el subtítulo aclara el umbral y que el resultado es global e independiente del jugador.
- Reporting: tabla con parche, campeón, rol, partidas, winrate, KDA global y clasificación.

### KPI 1 — Detalle para Reporting

- El gráfico existente contrasta winrate por campeón y rol, con umbral de al menos cinco partidas. Agregar o conservar una tabla de respaldo con jugador, campeón, rol, partidas, winrate y puntaje compuesto para poder revisar las filas que originan el resultado.

## Usabilidad y revisión visual

- Usar títulos cortos y explicar las unidades en títulos o ejes.
- Mantener la navegación de resumen a análisis y detalle, y colocar filtros junto al contenido que afectan.
- Distinguir un cero de un valor sin datos o de una selección requerida; no mostrar un guion sin explicar el estado.
- Revisar el orden de parches y la lectura de las tablas con valores largos; evitar encabezados recortados y columnas demasiado estrechas.
- Antes de documentar una cifra, compararla con la vista SQL correspondiente y registrar la selección activa.

## Material ya disponible para el informe

Con `Frikz#xoro` seleccionado, Qlik mostró 14 partidas y KDA 2,34 en ADC; 16 y 2,25 en JUNGLE; 78 y 2,10 en MIDDLE. Los DPM observados fueron 972,68, 833,55 y 936,27, respectivamente. Coinciden con los resultados SQL guardados en [resultados_base_joakin.md](resultados_base_joakin.md); las barras muestran notas de 6,8, 5,4 y 5,4, respectivamente. SUPPORT y TOP quedan fuera del gráfico por tener menos de diez partidas. En KPI 1 se observaron Ekko/MIDDLE con 8 partidas, 87,5 % y puntaje 74,2, y Cassiopeia/MIDDLE con 7, 57,14 % y 46,58: coinciden con [la validación SQL guardada](resultados_validacion_01_05_joakin.txt). Para el parche 16.20, la tarjeta muestra tres destacados, también coincidentes con esa salida. Estas comprobaciones no sustituyen una validación completa de todas las filas ni prueban el comportamiento de todas las selecciones.

**Capturas pendientes:** se intentó exportar la tabla KPI 3 desde Qlik como PNG, pero la generación quedó procesando sin proporcionar un archivo. Se requieren capturas del Dashboard, los gráficos de Analysis y los detalles de Reporting una vez resuelta la exportación o mediante una captura de pantalla.

Los cálculos, definiciones, supuestos y resultados de Joakin están en [avance_joakin.md](avance_joakin.md) y [resultados_base_joakin.md](resultados_base_joakin.md). Las consultas de validación se guardaron en [resultados_validacion_01_05_joakin.md](resultados_validacion_01_05_joakin.md) y [resultados_validacion_02_04_joakin.md](resultados_validacion_02_04_joakin.md), junto con sus salidas `.txt`. El Excel exportado de horarios es `Horarios - detalle por jugador(4f614d71-2f65-4630-a411-9669451a750c).xlsx`.

Las cifras obtenidas con esta fuente corresponden a la captura de Joakin. El equipo todavía debe acordar qué respaldo será el común y recalcular/contrastar los resultados en ese entorno antes de consolidar cifras de los tres avances.
