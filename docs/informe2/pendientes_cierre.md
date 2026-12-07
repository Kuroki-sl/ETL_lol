# Pendientes de cierre — Evaluación 3

Lista consolidada a partir de los avances de Joakin, Juan y Xexo. Distingue el trabajo ya documentado de lo que aún falta coordinar o implementar.

## Estado resumido

| Área | Estado actual | Pendiente principal |
| --- | --- | --- |
| KPI 1 y KPI 5 — Juan | Fichas, consultas, hallazgos y validaciones documentados. En Qlik, KPI 1 tiene una tarjeta en Dashboard y un gráfico por campeón/rol en Reporting; KPI 5 tiene filtro de parche y tarjeta de combinaciones destacadas. | Completar el análisis y detalle en Reporting; mejorar títulos/unidades y probar exportación con la fuente común. |
| KPI 2 y KPI 4 — Joakin | Fichas, validaciones, objetos de Dashboard, Analysis y Reporting, más exportación Excel, documentados. | Reunir capturas legibles y repetir las comprobaciones con la fuente de datos acordada por el equipo. |
| KPI 3 y agente — Xexo | Ficha, capa BI, reprocesamiento desde RAW y agente implementados y probados. En Qlik, KPI 3 tiene una tarjeta de nota y otra de roles que cumplen meta en Dashboard. | Añadir análisis por rol y tabla de detalle para KPI 3; contrastar respuestas del agente contra el Reporting integrado. |
| Aplicación compartida | La app local ETL LOL contiene el modelo y las tres hojas; el Dashboard resume KPI 1, 3, 4 y 5, mientras Analysis/Reporting muestran visualizaciones de KPI 1, 2 y 4. | Completar vistas de análisis y detalle para KPI 3 y 5, revisar UX, contrastar la fuente común y conservar una versión integrada reproducible. |

## Pendientes prioritarios

### 1. Elegir una fuente de datos común

Los avances reportan capturas locales distintas: Xexo validó con `7.630` hechos, Juan con `9.070` y la validación inicial de Joakin con `9.100`. Antes de cerrar cifras o integrar resultados, el equipo debe:

- [ ] Acordar un único respaldo `.dump` y registrar su nombre y fecha.
- [ ] Restaurarlo en los entornos que usarán para integrar.
- [ ] Recalcular los KPI y volver a ejecutar las validaciones de cada avance.
- [ ] Actualizar cifras, hallazgos y tablas si difieren de las capturas anteriores.

**Responsables:** los tres. Esta decisión afecta los valores del BI, el agente y los ejemplos documentados.

### 2. Completar los objetos Qlik que faltan

- [ ] **KPI 1:** agregar tabla de detalle en Reporting para respaldar el gráfico de winrate por campeón/rol; revisar que el corte de mínimo cinco partidas quede explicado.
- [ ] **KPI 3:** crear gráfico de nota por rol en Analysis (umbral mínimo de diez partidas) y tabla con factores/estado en Reporting. El Dashboard ya tiene tarjetas de mejor nota y roles que cumplen la meta.
- [ ] **KPI 5:** agregar comparación por campeón/rol y parche en Analysis y tabla de detalle en Reporting; conservar filtro de parche y dejar claro que KPI 5 no responde al jugador.
- [ ] **Dashboard:** acortar el título del conteo KPI 5, que aparece truncado, y añadir descripciones/unidades cuando aclaren la lectura.
- [ ] **Joakin:** reunir capturas legibles de KPI 2 y KPI 4 para el informe; sus objetos ya están en Analysis y Reporting.
- [ ] **Equipo:** guardar una copia identificada como versión integrada del `.qvf` después de los cambios y conservar una copia reproducible.

**Criterios de integración:** navegación consistente entre Dashboard, Analysis y Reporting; sin claves sintéticas ni referencias circulares; nombres y formato comunes; filtros probados. KPI 5 debe mantener su filtro propio y quedar claramente separado, pues es una isla analítica y no responde a selecciones de jugador o fecha de los otros KPI.

### 3. Verificar las vistas integradas

- [ ] Seleccionar un jugador y comprobar qué objetos responden a esa selección.
- [ ] Revisar los filtros de rol, campeón, fecha, bloque y parche según correspondan a cada KPI; no presentar filtros como aplicables si no recalculan el agregado.
- [ ] Confirmar el orden numérico de parches en KPI 5.
- [ ] Contrastar al menos un resultado de cada KPI con PostgreSQL usando la misma captura acordada.
- [ ] Comprobar la exportación de una tabla de Reporting de Juan y Xexo, además del Excel ya exportado por Joakin.
- [ ] Revisar que estados sin datos o sin selección se entiendan y no muestren valores engañosos.

**Responsables:** cada responsable valida sus indicadores; el equipo revisa el modelo y la navegación completa.

### 4. Ensayar el reprocesamiento desde RAW

- [ ] Acordar el procedimiento reproducible para dejar vacías las capas procesadas y conservar `raw.*`.
- [ ] Pausar los schedules automáticos de `dag_01` y `dag_02` antes de ejecutar el procedimiento, para evitar ejecuciones con una clave de Riot expirada.
- [ ] Ejecutar `Reset-DemoEmpty.ps1` y luego `dag_00_pipeline_completo` con `{"solo_procesar_raw": true}`.
- [ ] Confirmar que las vistas comienzan vacías, que el pipeline termina y que Qlik refleja los KPI actualizados.
- [ ] Comprobar la conexión y el rol de solo lectura `bi_reader`; revisar que no haya credenciales en los archivos versionados.

**Responsable principal:** Xexo, con apoyo de Juan y Joakin para validar sus KPI en Qlik.

### 5. Contrastar el agente con la aplicación BI

El agente es opcional y puede aportar bonificación; la solución BI y su integración siguen siendo la prioridad.

- [ ] Ejecutar al menos tres consultas representativas del agente sobre los KPI acordados.
- [ ] Contrastar cada respuesta, cifra y fuente SQL con la versión integrada de Reporting.
- [ ] Registrar ejemplos y límites de las respuestas; no revelar credenciales ni identificadores sensibles.

**Responsable principal:** Xexo. El resto del equipo aporta las consultas de sus indicadores.

### 6. Cerrar las definiciones comunes y organizar los materiales

- [ ] Acordar los tres perfiles de usuario, sus decisiones, preguntas y frecuencia de uso; dejar una versión única en el informe.
- [ ] Acordar la descripción del problema de gestión y cómo cada KPI apoya una decisión.
- [ ] Elegir hallazgos coherentes con la fuente común, con muestra, período, limitaciones y acción sugerida.
- [ ] Reunir capturas legibles de las hojas DAR y de la trazabilidad de los resultados.
- [ ] Integrar los aportes de cada integrante en el informe y las láminas, evitando usar cifras de respaldos distintos.
- [ ] Revisar que la aplicación, las consultas y las instrucciones permitan reproducir la solución sin incluir secretos.

**Responsables:** trabajo conjunto; cada integrante entrega su sección y evidencias de sus KPI. La distribución de quién compila cada material debe acordarse entre los tres.

## Orden recomendado

1. Acordar y restaurar el respaldo común.
2. Recalcular y validar los cinco KPI; corregir sus cifras y hallazgos si corresponde.
3. Terminar KPI 1, 3 y 5 en Qlik e integrar los cinco KPI en el `.qvf`.
4. Comprobar filtros, navegación, Reporting, exportación y estados vacíos.
5. Probar el reprocesamiento desde RAW y contrastar el agente si el equipo lo incluirá.
6. Reunir evidencias e integrar el informe y las láminas.

## Fuentes de seguimiento

- [Avance de Joakin](avance_joakin.md)
- [Avance de Juan](avance_juan.md)
- [Avance de Xexo](avance_xexo.md)
- [Responsabilidades y acuerdos colectivos](responsabilidades_equipo.md)
- [Pauta de Evaluación 3](PAUTA_E3_INF-522_Dashboard_DAR.pdf)
