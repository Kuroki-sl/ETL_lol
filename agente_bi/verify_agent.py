"""
Script de verificación del Agente Conversacional BI (`ETL_lol/agente_bi/`).

Comprueba:
1. Conexión a PostgreSQL con el rol solo lectura `bi_reader`.
2. Protección real de solo lectura (bloqueo de DELETE/CREATE TABLE).
3. Ejecución de las 8 herramientas SQL sobre datos reales en `bi.*`.
4. (Opcional con --test-llm) Prueba extremo a extremo con Gemini API sobre 3 preguntas verificables.
"""

from __future__ import annotations

import argparse
import sys

import psycopg

from db_tools import (
    _get_connection,
    consultar_estado_etl,
    consultar_kpi1_campeones,
    consultar_kpi2_horarios,
    consultar_kpi3_calificacion_rol,
    consultar_kpi4_actividad_diaria,
    consultar_kpi5_meta_parche,
    consultar_resumen_cohorte,
    listar_jugadores_cohorte,
    obtener_resumen_sidebar,
)


def _verificar_solo_lectura() -> bool:
    """Confirma que la sesión de `bi_reader` rechaza operaciones de escritura."""
    pruebas_escritura = [
        ("DELETE en mart", "DELETE FROM mart.kpi_01_mejores_campeones WHERE FALSE;"),
        ("CREATE TABLE en bi", "CREATE TABLE bi._prueba_seguridad_no_permitida (id INT);"),
    ]
    todo_ok = True
    for nombre, sql in pruebas_escritura:
        try:
            with _get_connection() as conn, conn.cursor() as cur:
                cur.execute(sql)
            print(f"  [FAIL] {nombre}: la operación NO fue bloqueada.")
            todo_ok = False
        except psycopg.Error as exc:
            print(f"  [OK]   {nombre} bloqueado correctamente ({type(exc).__name__}).")
    return todo_ok


def _verificar_herramientas() -> tuple[bool, str]:
    res_cohorte = listar_jugadores_cohorte()
    if res_cohorte.get("error"):
        print(f"  [FAIL] listar_jugadores_cohorte: {res_cohorte['error']}")
        return False, "Frikz#xoro"

    jugadores = [r["nombre_completo"] for r in res_cohorte["filas"]]
    jugador_demo = "Frikz#xoro" if "Frikz#xoro" in jugadores else (jugadores[0] if jugadores else "Frikz#xoro")
    print(f"  [OK]   listar_jugadores_cohorte: {len(jugadores)} jugadores. Demo: {jugador_demo}")

    pruebas = [
        ("consultar_resumen_cohorte", consultar_resumen_cohorte()),
        ("consultar_kpi1_campeones", consultar_kpi1_campeones(jugador_demo, rol="MID")),
        ("consultar_kpi2_horarios", consultar_kpi2_horarios(jugador_demo)),
        ("consultar_kpi3_calificacion_rol", consultar_kpi3_calificacion_rol(jugador_demo)),
        ("consultar_kpi4_actividad_diaria (alertas)", consultar_kpi4_actividad_diaria(solo_alertas=True, limite=10)),
        ("consultar_kpi5_meta_parche (ADC)", consultar_kpi5_meta_parche(rol="ADC", solo_destacados=True, limite=10)),
        ("consultar_estado_etl", consultar_estado_etl()),
    ]

    todo_ok = True
    for nombre, res in pruebas:
        if res.get("error"):
            print(f"  [FAIL] {nombre}: {res['error']}")
            todo_ok = False
        else:
            muestra = res["filas"][0] if res["filas"] else "(0 filas)"
            print(f"  [OK]   {nombre}: {res['total_filas']} fila(s) | ejemplo: {muestra}")
    return todo_ok, jugador_demo


def _verificar_llm(jugador_demo: str) -> bool:
    from gemini_agent import responder_pregunta

    preguntas = [
        f"¿Cuáles son los mejores campeones de {jugador_demo} en MIDDLE que cumplen la meta de winrate?",
        f"¿En qué bloque horario rinde mejor {jugador_demo} comparado con su winrate global?",
        "¿Qué jugadores de la cohorte registraron alertas de sobrecarga diaria?",
    ]
    todo_ok = True
    for i, pregunta in enumerate(preguntas, start=1):
        print(f"\n--- Prueba LLM #{i}: {pregunta}")
        res = responder_pregunta(pregunta)
        if res.get("error"):
            print(f"  [FAIL] Error LLM: {res['error']}")
            todo_ok = False
            continue
        herramientas = [t["herramienta"] for t in res.get("trazas", [])]
        if not herramientas:
            print("  [WARN] El modelo respondió sin invocar herramientas SQL.")
            todo_ok = False
        else:
            print(f"  [OK]   Herramientas invocadas: {herramientas}")
        print(f"  Respuesta (primeros 320 chars):\n  {res['respuesta'][:320]}...")
    return todo_ok


def main() -> int:
    parser = argparse.ArgumentParser(description="Verifica conectividad, seguridad y consultas del Agente BI.")
    parser.add_argument(
        "--test-llm",
        action="store_true",
        help="Ejecuta además 3 preguntas reales usando GEMINI_API_KEY.",
    )
    args = parser.parse_args()

    print("=== 1. Estado de conexión PostgreSQL (bi_reader) ===")
    resumen = obtener_resumen_sidebar()
    if not resumen["conectado"]:
        print(f"  [FAIL] {resumen['error']}")
        return 1
    print(
        f"  [OK]   Conectado a {resumen['host']}:{resumen['port']}/{resumen['dbname']} como {resumen['user']} | "
        f"Hechos DW: {resumen['hechos_dw']} | Filas KPI: {resumen['filas_mart_total']} | "
        f"Cohorte: {resumen['jugadores_cohorte']}"
    )

    print("\n=== 2. Verificación de mínimo privilegio (solo lectura) ===")
    ok_ro = _verificar_solo_lectura()

    print("\n=== 3. Verificación de las 8 herramientas SQL sobre vistas bi.* ===")
    ok_tools, jugador_demo = _verificar_herramientas()

    ok_llm = True
    if args.test_llm:
        print("\n=== 4. Verificación extremo a extremo con Gemini API ===")
        ok_llm = _verificar_llm(jugador_demo)

    if ok_ro and ok_tools and ok_llm:
        print("\n[RESULTADO FINAL] Todas las verificaciones pasaron correctamente.")
        return 0

    print("\n[RESULTADO FINAL] Algunas verificaciones fallaron; revisa el detalle arriba.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
