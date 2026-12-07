# Evaluación 3: responsabilidades y tareas del equipo

> Para el estado consolidado de los pendientes técnicos y de integración, consultar [pendientes_cierre.md](pendientes_cierre.md).

## Objetivo y forma de trabajo

Construir una solución BI funcional sobre los datos del proyecto anterior, documentarla y demostrarla con los niveles **Dashboard, Analysis y Reporting (DAR)**. Cada integrante es responsable de un avance vertical: sus indicadores desde los datos y las decisiones que apoyan hasta su visualización, validación y documentación.

Este reparto es una propuesta para acordar entre los tres. La carga se revisará cuando se conozca el esfuerzo real del agente y de las visualizaciones.

| Integrante | Avance vertical | Indicadores |
| --- | --- | --- |
| Xexo | Desempeño por rol y agente  | KPI 3 |
| Juan | Campeones y meta observado | KPI 1 y KPI 5 |
| joakin | Horarios y actividad | KPI 2 y KPI 4 |

El reparto considera un KPI más el agente para Xexo y dos KPI para cada uno de los demás. Las tres vistas DAR se integran en una sola aplicación de Qlik; cada persona construye los componentes correspondientes a sus indicadores.

## Criterio común para cada avance vertical

Para **cada KPI asignado**, su responsable debe:

- [ ] Identificar el perfil de usuario, la pregunta y la decisión que apoya.
- [ ] Completar su ficha: nombre, objetivo, fórmula, fuente, periodicidad, meta o umbral, usuario responsable y decisión.
- [ ] Revisar el cálculo y las transformaciones desde PostgreSQL y contrastar al menos un resultado con los datos de origen.
- [ ] Incorporar al Dashboard una representación ejecutiva pertinente y su meta o señal, cuando corresponda.
- [ ] Incorporar en Analysis filtros, comparaciones o análisis temporal apropiados para investigar el resultado.
- [ ] Incorporar en Reporting el detalle que respalda el indicador y comprobar el mecanismo común de exportación.
- [ ] Registrar una interpretación sustentada en datos, sus limitaciones y una posible acción; el equipo seleccionará al menos un hallazgo para la entrega.
- [ ] Aportar la sección correspondiente al informe, evidencias y láminas, y preparar su explicación para la presentación.

## Xexo: desempeño por rol y agente

**KPI 3: calificación de desempeño por rol.**

- [ ] Completar el avance vertical del KPI 3 siguiendo el criterio común.
- [ ] Comprobar las métricas, referencias y umbral por rol; explicar que las referencias corresponden al proyecto.
- [ ] Construir el agente conversacional con acceso a datos reales de la solución.
- [ ] Preparar al menos tres preguntas, contrastar cada respuesta con su fuente y explicar cómo se obtuvo.
- [ ] Documentar configuración, reproducción, limitaciones y manejo de credenciales del agente sin incluir secretos.
- [ ] Apoyar al equipo al integrar la capa BI y ensayar el reprocesamiento desde RAW, aprovechando el trabajo ya realizado.

El agente es **opcional** y ofrece una bonificación de hasta un punto, con nota máxima 7,0. El equipo debe asegurar primero la solución obligatoria y su demostración.

### Base que Xexo ya preparó

Según [su avance](avance_xexo.md), ya existen la normalización de roles, las vistas BI de PostgreSQL, el acceso de lectura, el script de carga para Qlik y un flujo de reprocesamiento desde RAW. Esta base debe validarse en la solución integrada; no implica que el agente ni las vistas DAR ya estén terminados.

## Juan: campeones y meta observado

**KPI 1: mejores campeones por jugador. KPI 5: meta observado por campeón, rol y parche.**

- [ ] Completar el avance vertical de ambos KPI siguiendo el criterio común.
- [ ] En KPI 1, explicar la diferencia entre muestra exploratoria y evaluación de meta, y validar el puntaje y winrate mostrados.
- [ ] En KPI 5, comprobar el alcance de la muestra, los mínimos y la clasificación por parche; evitar presentarla como representativa de todo el servidor.
- [ ] Revisar el alcance real de los filtros: la tabla del KPI 5 está planteada como isla analítica en el modelo de carga. Acordar y documentar cómo se filtra, sin asumir que recibe selecciones de jugador o tiempo.
- [ ] Preparar evidencia de ambos indicadores, su interpretación y las secciones correspondientes del informe y la presentación.

## joakin

**KPI 2: winrate por horario. KPI 4: control de actividad diaria.**

- [ ] Completar el avance vertical de ambos KPI siguiendo el criterio común.
- [x] En KPI 2, contrastar los bloques horarios locales con el winrate global y explicar el mínimo de partidas necesario.
- [x] En KPI 4, validar partidas por día y el umbral de actividad; explicar que una alerta no diagnostica fatiga.
- [x] Comprobar que las fechas y horarios usados por las vistas correspondan a la zona local definida por el proyecto.
- [ ] Preparar evidencia de ambos indicadores, su interpretación y las secciones correspondientes del informe y la presentación.

**Estado de implementación:** los KPI 2 y 4 ya se cargaron y visualizaron en la aplicación local `ETL LOL`, con hojas de Dashboard, Analysis y Reporting; se comprobó la selección de jugador, la navegación a Analysis y la exportación de una tabla a Excel. La validación de los agregados contra el DW no encontró diferencias. El detalle, las medidas, los filtros comprobados y las limitaciones están en [avance_joakin.md](avance_joakin.md). La aplicación aún debe integrarse con los avances de Juan y Xexo.

## Definiciones y tareas colectivas

### Antes de construir

- [ ] Confirmar si algún integrante ya tiene una aplicación Qlik o avances que no estén en el repositorio.

  **Propuesta:** Antes de comenzar, que cada integrante muestre lo que ya tiene: aplicación Qlik, capturas, consultas, respaldo de datos o código del agente. Registrar qué se puede reutilizar y dónde está guardado, sin asumir que una idea documentada ya está implementada.

- [ ] Definir al menos tres perfiles de usuario diferenciados. Para cada uno, acordar decisiones, preguntas, frecuencia de consulta y nivel de detalle.

  **Propuesta:** Diseñar para los siguientes perfiles potenciales, aclarando que no necesariamente representan usuarios reales ya entrevistados:

  | Perfil | Preguntas y decisiones | Frecuencia y detalle |
  | --- | --- | --- |
  | Jugador competitivo | ¿Con qué campeones y roles obtengo mejores resultados? ¿Cómo organizo mis sesiones? Decide qué practicar y qué opciones probar en clasificatorias. | Después de una sesión o periódicamente; necesita un resumen claro y acceso al detalle de sus partidas. |
  | Entrenador o analista | ¿En qué roles, campeones o períodos varía el rendimiento? Decide qué aspectos revisar y recomendar para el entrenamiento. | Por ejemplo, semanalmente; necesita comparaciones y filtros por jugador, rol, campeón y período cuando los datos lo permitan. |
  | Coordinador de un grupo de jugadores | ¿Qué jugadores o temas requieren seguimiento? Decide cómo distribuir el tiempo de apoyo y organizar prácticas. | Periódicamente; necesita una vista general y la posibilidad de profundizar en un jugador. |

  Un mismo integrante del grupo puede asumir más de un perfil. El equipo debe comprobar que la solución realmente permita responder las preguntas que adopte.

- [ ] Acordar el problema de gestión, las decisiones principales y la relación entre cada perfil y los KPI.

  **Propuesta:** Los jugadores que buscan mejorar en clasificatorias disponen de muchos datos de partidas, campeones, roles y horarios, pero pueden tener dificultades para interpretarlos en conjunto y orientar su entrenamiento. La solución reunirá indicadores para apoyar decisiones informadas que ayuden a mejorar el rendimiento y aspirar a subir de rango, sin prometer que el uso del dashboard produzca un ascenso.

  | KPI | Pregunta y decisión que podría apoyar | Perfiles principales |
  | --- | --- | --- |
  | KPI 1: campeones por jugador | ¿Con qué campeones hay mejores resultados? Priorizar opciones para practicar, considerando la muestra. | Jugador y analista. |
  | KPI 2: winrate por horario | ¿Cómo varían los resultados por bloque horario? Probar otra distribución de las sesiones y seguir observando. | Jugador y analista. |
  | KPI 3: desempeño por rol | ¿Cómo se comparan las métricas por rol con las referencias del proyecto? Elegir qué rol o aspecto entrenar. | Jugador y analista. |
  | KPI 4: actividad diaria | ¿Cuántas partidas y horas se acumulan por día? Revisar la organización de las sesiones y posibles pausas. | Jugador y coordinador. |
  | KPI 5: meta observado | ¿Qué campeones y roles destacan en las partidas recolectadas por parche? Explorar opciones de práctica y contrastarlas con el desempeño personal. | Jugador, analista y coordinador. |

  Las diferencias observadas no demuestran causalidad; las recomendaciones son hipótesis para probar. Se deben mostrar los tamaños mínimos de muestra y las limitaciones de cada indicador.

- [ ] Acordar la estructura común de Dashboard, Analysis y Reporting: navegación, diseño, nombres, filtros y alcance de cada selección.

  **Propuesta:** Usar una aplicación Qlik con tres hojas: **Dashboard**, para estado general, metas y alertas; **Analysis**, para explorar comparaciones y evolución; y **Reporting**, para consultar los registros que respaldan los resultados. Incluir navegación visible entre hojas y acordar nombres y formatos comunes. Cada responsable incorpora sus indicadores en las tres hojas. Probar qué filtros afectan a cada objeto y explicar el alcance del KPI 5, que actualmente se carga como isla analítica; no prometer filtros cruzados que no se hayan comprobado.

- [ ] Definir cómo compartir e integrar la aplicación Qlik, el respaldo de datos, archivos y cambios, evitando sobrescribir el trabajo de otro integrante.

  **Propuesta:** Trabajar con una copia identificada como versión de integración y acordar quién la actualiza en cada momento. Cada integrante entrega sus objetos o una copia identificada de su avance y coordina su incorporación. Compartir un respaldo de base de datos fechado mediante la carpeta común, siguiendo la guía del proyecto; registrar cuál es la versión vigente. Mantener consultas, instrucciones y código en el repositorio, sin subir credenciales ni respaldos sensibles.

- [ ] Definir el mecanismo de exportación y comprobar que esté disponible en el entorno elegido.

  **Propuesta:** Probar la exportación de al menos una tabla de Reporting desde la aplicación Qlik en el computador de la presentación. Registrar el formato disponible y los pasos para hacerlo; si la opción no está disponible en ese entorno, acordar y probar otra forma de descarga antes de cerrar el diseño.

- [ ] Confirmar con el docente si la demostración del ETL con RAW precargado, sin extracción en vivo desde la API, satisface la pauta. Si no, acordar cómo demostrar la extracción.

  **Propuesta:** Explicar al docente que el flujo propuesto parte con RAW precargado, vacía las capas procesadas y vuelve a poblar el BI al ejecutar el pipeline. Preguntar expresamente si esto cumple la ejecución del ETL en tiempo real. Si exige extracción en vivo, preparar y probar esa modalidad con antelación; conservar el flujo desde RAW como alternativa solo si el docente lo acepta.

- [ ] Definir responsables y plazos internos de integración, y revisar que la carga de trabajo sea equilibrada.

  **Propuesta:** Mantener a Xexo en KPI 3 y agente, a Juan en KPI 1 y 5, y a joakin en KPI 2 y 4. Cada uno entrega su avance vertical con documentación y evidencia. Acordar una fecha interna para integrar los primeros resultados, otra para pruebas y otra para el ensayo final, todas anteriores a la entrega. En la primera integración revisar el esfuerzo efectivo del agente y de cada KPI y redistribuir apoyo si alguno queda descompensado. Asignar entonces quién compila el informe, integra las láminas y prepara el entorno.

### Integración y validación

- [ ] Unir los avances en una aplicación Qlik con conexión directa o actualización automatizada y reproducible desde PostgreSQL.
- [ ] Comprobar filtros, asociaciones y navegación para cada KPI; contrastar los valores con PostgreSQL.
- [ ] Seleccionar al menos un hallazgo real verificable, documentar sus limitaciones y proponer una acción.
- [ ] Revisar las fichas de los cinco KPI y la coherencia entre fórmulas, visualizaciones y resultados.
- [ ] Ensayar la demostración desde las vistas vacías: ejecutar el ETL, actualizar Qlik y comprobar que se muestran los indicadores.
- [ ] Ensayar con un KPI elegido al azar: explicar usuario, decisión, fórmula y fuente; navegar por los tres niveles e interpretar un hallazgo con una acción.
- [ ] Si se presenta el agente, verificar sus tres preguntas y contrastar las respuestas con los datos.
- [ ] Revisar que la solución y sus archivos de configuración no incluyan credenciales.

### Entrega y presentación

- [ ] Integrar el informe PDF: problema, usuarios, fichas de KPI, herramienta, arquitectura, DAR, hallazgos, limitaciones y conclusiones.
- [ ] Preparar la solución BI y sus archivos para revisión o reproducción: aplicación, consultas, instrucciones y configuración sin secretos.
- [ ] Preparar una presentación de 8 a 12 láminas; cada integrante aporta y explica su avance.
- [ ] Acordar quién compila el informe, quién integra las láminas y quién prepara el entorno de demostración; quienes compilan no redactan por los demás.
- [ ] Revisar la entrega final en conjunto y practicar preguntas individuales sobre todo el proyecto.

La pauta indica entrega el **8 de diciembre a las 23:59** y presentaciones los días **10 y 11 de diciembre**; confirmar el día correspondiente al grupo. La presentación es obligatoria para todos. Las preguntas individuales representan el 35 % de la evaluación y la presentación grupal el 25 %.

## Referencias

- [Pauta de evaluación 3](PAUTA_E3_INF-522_Dashboard_DAR.pdf)
- [Avance de Xexo](avance_xexo.md)
- [Guía de conexión y demostración BI](../../bi/README_BI.md)
- [Documentación del proyecto y definiciones de KPI](../../README.md)
