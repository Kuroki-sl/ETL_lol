# Resultados de referencia: base de Joakin

Consulta realizada el 7 de diciembre de 2026 sobre la base local `gestion_lol` de Joakin. Los cinco KPI se recalcularon en una transacción usando las consultas vigentes de `dags/etl_lol_utils.py` y los hechos ya cargados. Las cifras deben actualizarse si cambia la carga.

| Tabla | Filas |
| --- | ---: |
| `dw.fact_partidas` | 9.100 |
| KPI 1 | 7.936 |
| KPI 2 | 7.280 |
| KPI 3 | 7.002 |
| KPI 4 | 8.059 |
| KPI 5 | 4.001 |

## Validaciones y resultados para el informe

- **KPI 1:** La comparación de MART y vista BI con el DW devolvió cero diferencias. Para `Frikz#xoro`, Ekko en MIDDLE registra 8 partidas, 7 victorias y 87,50 %; Ryze en MIDDLE registra 13 partidas, 5 victorias y 38,46 %. El detalle está en [la salida de validación de KPI 1 y 5](resultados_validacion_01_05_joakin.md).
- **KPI 2:** La comparación de partidas, victorias y winrate de cada bloque con el DW devolvió cero diferencias. El ejemplo de `Frikz#xoro` por horario está en [el avance de Joakin](avance_joakin.md).
- **KPI 4:** La comparación de partidas diarias, horas, winrate y alerta con el DW devolvió cero diferencias. Los resultados de KPI 2 y 4 están en [la salida de validación](resultados_validacion_02_04_joakin.md).
- **KPI 5:** La clasificación consultada contiene 38 combinaciones destacadas, 40 bajo el umbral y 3.923 con muestra insuficiente. Consultar la salida completa para el detalle y los resultados de la comparación con el DW.
- **KPI 3:** Recalculado el 7 de diciembre de 2026 con la consulta vigente de `dags/etl_lol_utils.py`, en una transacción: se sustituyeron 7.002 filas por 7.002 filas. Para `Frikz#xoro`:

  | Rol | Partidas | KDA | DPM | GPM | Nota | Estado |
  | --- | ---: | ---: | ---: | ---: | ---: | --- |
  | MIDDLE | 78 | 2,10 | 936,27 | 415,99 | 5,4 | No logró la meta |
  | JUNGLE | 16 | 2,25 | 833,55 | 450,87 | 5,4 | No logró la meta |
  | ADC | 14 | 2,34 | 972,68 | 467,47 | 6,8 | Logra la meta |
  | SUPPORT | 6 | 4,50 | 439,60 | 328,33 | — | Muestra insuficiente |
  | TOP | 2 | 0,38 | 589,00 | 324,52 | — | Muestra insuficiente |

  Se contrastaron partidas, KDA, DPM y GPM del jugador con agregados independientes del DW; coinciden con la vista BI. También se comprobó que las notas de MIDDLE, JUNGLE y ADC corresponden a los factores de la fórmula vigente, y que los dos roles restantes no alcanzan el mínimo de 10 partidas. La comprobación se limita al jugador indicado, no a todas las filas del KPI 3. Las cifras anteriores a este recálculo y las de otras capturas no deben mezclarse con estas.

## Alcance de la comprobación

Se recalcularon los cinco KPI desde los hechos existentes y se repitieron las validaciones de KPI 1, 2, 4 y 5 sin diferencias. El contraste de KPI 3 se limita al jugador indicado. No se ejecutó el pipeline completo ni se recargó Qlik: debe recargarse la aplicación para mostrar los resultados actuales.

El respaldo generado después del recálculo es `backups/gestion_lol_20261207_173852_184.dump`. Para restaurarlo, cada integrante descarga el archivo y ejecuta `./scripts/Restore-GestionLol.ps1 -DumpPath "C:\ruta\al\archivo.dump"` desde el proyecto. El procedimiento reemplaza su base local; las credenciales y configuración de Airflow se mantienen por separado.
