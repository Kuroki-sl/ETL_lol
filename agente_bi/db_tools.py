"""
Capa de acceso a datos de solo lectura para el Agente Conversacional BI (ETL_lol).

Principios de seguridad y trazabilidad (Rúbrica INF-522 E3):
- Consume exclusivamente las vistas del esquema `bi.*` con el rol `bi_reader` (solo SELECT).
- Fuerza `default_transaction_read_only=on` y `statement_timeout=8000` en cada sesión PostgreSQL.
- No permite SQL libre generado por el LLM: solo consultas parametrizadas tipadas.
- Omite `puuid` y nunca expone contraseñas ni cadenas de conexión en respuestas o errores.
"""

from __future__ import annotations

import os
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
import psycopg
from psycopg.rows import dict_row

ENV_PATH = Path(__file__).with_name(".env")
load_dotenv(ENV_PATH)

ROLES_CANONICOS = ("TOP", "JUNGLE", "MIDDLE", "ADC", "SUPPORT")
ALIAS_ROLES = {
    "TOP": "TOP",
    "TOPLANE": "TOP",
    "TOP LANE": "TOP",
    "JUNGLE": "JUNGLE",
    "JG": "JUNGLE",
    "JGL": "JUNGLE",
    "JUNGLA": "JUNGLE",
    "MIDDLE": "MIDDLE",
    "MID": "MIDDLE",
    "MIDLANE": "MIDDLE",
    "ADC": "ADC",
    "BOT": "ADC",
    "BOTTOM": "ADC",
    "TIRADOR": "ADC",
    "SUPPORT": "SUPPORT",
    "SUPP": "SUPPORT",
    "SUP": "SUPPORT",
    "SOPORTE": "SUPPORT",
    "UTILITY": "SUPPORT",
}


def get_db_config() -> dict[str, Any]:
    """Lee la configuración PostgreSQL desde variables de entorno sin exponer secretos."""
    load_dotenv(ENV_PATH, override=False)
    password = os.getenv("PGPASSWORD") or os.getenv("BI_READER_PASSWORD") or ""
    return {
        "host": os.getenv("PGHOST", "localhost").strip(),
        "port": int(os.getenv("PGPORT", "5433").strip()),
        "dbname": os.getenv("PGDATABASE", "gestion_lol").strip(),
        "user": os.getenv("PGUSER", "bi_reader").strip(),
        "password": password,
    }


def _get_connection() -> psycopg.Connection:
    """Abre una conexión PostgreSQL estrictamente en modo solo lectura con timeout."""
    cfg = get_db_config()
    if not cfg["password"]:
        raise RuntimeError(
            "Falta PGPASSWORD en agente_bi/.env (contraseña del rol solo lectura bi_reader)."
        )
    try:
        return psycopg.connect(
            host=cfg["host"],
            port=cfg["port"],
            dbname=cfg["dbname"],
            user=cfg["user"],
            password=cfg["password"],
            connect_timeout=5,
            options="-c default_transaction_read_only=on -c statement_timeout=8000",
            row_factory=dict_row,
        )
    except psycopg.OperationalError as exc:
        # Mensaje sanitizado: jamás incluye contraseña ni URI con credenciales.
        raise ConnectionError(
            f"No fue posible conectar a PostgreSQL ({cfg['host']}:{cfg['port']}/{cfg['dbname']} "
            f"como usuario '{cfg['user']}'). Verifica que Docker (lol-postgres) esté activo y "
            "que PGPORT y PGPASSWORD en agente_bi/.env sean correctos."
        ) from exc


def _serialize_value(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (datetime, date)):
        return value.isoformat(sep=" ", timespec="seconds") if isinstance(value, datetime) else value.isoformat()
    return value


def _serialize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    clean_rows: list[dict[str, Any]] = []
    for row in rows:
        clean_rows.append(
            {
                key: _serialize_value(val)
                for key, val in row.items()
                if key != "puuid"
            }
        )
    return clean_rows


def _clamp_limit(limite: int, minimo: int = 1, maximo: int = 50) -> int:
    try:
        val = int(limite)
    except (TypeError, ValueError):
        return 10
    return max(minimo, min(val, maximo))


def _normalizar_rol(rol: str | None) -> tuple[str | None, str | None]:
    if rol is None or not str(rol).strip():
        return None, None
    clave = str(rol).strip().upper()
    canonico = ALIAS_ROLES.get(clave)
    if not canonico:
        return None, (
            f"Rol '{rol}' no reconocido. Roles canónicos válidos: {', '.join(ROLES_CANONICOS)}."
        )
    return canonico, None


def _obtener_cohorte(conn: psycopg.Connection) -> list[str]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT nombre_completo
            FROM bi.v_dim_jugador
            WHERE es_cohorte_objetivo IS TRUE
            ORDER BY nombre_completo;
            """
        )
        return [r["nombre_completo"] for r in cur.fetchall()]


def _resolver_jugador(conn: psycopg.Connection, jugador: str) -> tuple[str | None, dict[str, Any] | None]:
    """
    Resuelve un nombre de jugador tolerando mayúsculas, espacios o ausencia de #tagLine.
    Prioriza jugadores de la cohorte objetivo.
    """
    texto = (jugador or "").strip()
    if not texto:
        cohorte = _obtener_cohorte(conn)
        return None, {
            "error": "Debes indicar el nombre de un jugador.",
            "jugadores_cohorte_disponibles": cohorte,
        }

    with conn.cursor() as cur:
        # 1. Coincidencia exacta (case-insensitive)
        cur.execute(
            """
            SELECT nombre_completo, es_cohorte_objetivo
            FROM bi.v_dim_jugador
            WHERE LOWER(nombre_completo) = LOWER(%s)
            ORDER BY es_cohorte_objetivo DESC
            LIMIT 5;
            """,
            (texto,),
        )
        exact = cur.fetchall()
        if exact:
            return exact[0]["nombre_completo"], None

        # 2. Coincidencia por gameName antes del '#'
        cur.execute(
            """
            SELECT nombre_completo, es_cohorte_objetivo
            FROM bi.v_dim_jugador
            WHERE LOWER(SPLIT_PART(nombre_completo, '#', 1)) = LOWER(%s)
            ORDER BY es_cohorte_objetivo DESC, nombre_completo
            LIMIT 5;
            """,
            (texto,),
        )
        by_name = cur.fetchall()
        if len(by_name) == 1:
            return by_name[0]["nombre_completo"], None
        if len(by_name) > 1:
            cohorte_hits = [r["nombre_completo"] for r in by_name if r["es_cohorte_objetivo"]]
            if len(cohorte_hits) == 1:
                return cohorte_hits[0], None
            return None, {
                "error": f"El nombre '{jugador}' coincide con varios jugadores.",
                "coincidencias": [r["nombre_completo"] for r in by_name],
            }

        # 3. Coincidencia parcial (ILIKE) priorizando cohorte objetivo
        cur.execute(
            """
            SELECT nombre_completo, es_cohorte_objetivo
            FROM bi.v_dim_jugador
            WHERE nombre_completo ILIKE %s
            ORDER BY es_cohorte_objetivo DESC, nombre_completo
            LIMIT 5;
            """,
            (f"%{texto}%",),
        )
        partial = cur.fetchall()
        if len(partial) == 1:
            return partial[0]["nombre_completo"], None
        if len(partial) > 1:
            cohorte_hits = [r["nombre_completo"] for r in partial if r["es_cohorte_objetivo"]]
            if len(cohorte_hits) == 1:
                return cohorte_hits[0], None
            return None, {
                "error": f"El texto '{jugador}' coincide con varios jugadores.",
                "coincidencias": [r["nombre_completo"] for r in partial],
            }

    cohorte = _obtener_cohorte(conn)
    if not cohorte:
        return None, {
            "error": (
                "No existen jugadores cargados en bi.v_dim_jugador (la base analítica está vacía). "
                "Ejecuta primero dag_00_pipeline_completo en Airflow."
            ),
            "jugadores_cohorte_disponibles": [],
        }
    return None, {
        "error": f"No se encontró al jugador '{jugador}' en la base de datos.",
        "jugadores_cohorte_disponibles": cohorte,
    }


def _respuesta_error(herramienta: str, vista_bi: str, origen: str, detalle: str) -> dict[str, Any]:
    return {
        "herramienta": herramienta,
        "vista_bi": vista_bi,
        "origen_dw_mart": origen,
        "sql": "",
        "parametros": {},
        "total_filas": 0,
        "filas": [],
        "error": detalle,
    }


# ============================================================================
# Herramientas tipadas para Gemini Function Calling (solo lectura sobre bi.*)
# ============================================================================

def listar_jugadores_cohorte() -> dict[str, Any]:
    """
    Lista los jugadores de la cohorte objetivo monitoreada en el proyecto con su liga,
    nivel, LP actuales y fecha de última actualización desde bi.v_dim_jugador.
    """
    sql = """
        SELECT
            nombre_completo,
            liga,
            nivel,
            lp_actuales,
            tipo_jugador,
            jugador_fecha_actualizacion
        FROM bi.v_dim_jugador
        WHERE es_cohorte_objetivo IS TRUE
        ORDER BY nombre_completo;
    """.strip()
    try:
        with _get_connection() as conn, conn.cursor() as cur:
            cur.execute(sql)
            rows = _serialize_rows(cur.fetchall())
        return {
            "herramienta": "listar_jugadores_cohorte",
            "vista_bi": "bi.v_dim_jugador",
            "origen_dw_mart": "dw.dim_jugador",
            "sql": sql,
            "parametros": {},
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error("listar_jugadores_cohorte", "bi.v_dim_jugador", "dw.dim_jugador", str(exc))


def consultar_resumen_cohorte() -> dict[str, Any]:
    """
    Obtiene un resumen ejecutivo de la cohorte objetivo: partidas Solo/Duo jugadas,
    victorias, winrate global, KDA agregado, rango de fechas locales (Chile) y
    parches presentes en bi.v_fact_partidas.
    """
    sql = """
        SELECT
            j.nombre_completo AS jugador,
            j.liga,
            COUNT(*)::INT AS partidas_soloq,
            SUM(f.victoria_num)::INT AS victorias,
            ROUND((SUM(f.victoria_num)::NUMERIC / NULLIF(COUNT(*), 0)) * 100, 2) AS winrate_global_pct,
            ROUND(((SUM(f.asesinatos) + SUM(f.asistencias))::NUMERIC / GREATEST(SUM(f.muertes), 1)), 2) AS kda_global,
            MIN(t.fecha) AS fecha_inicio_chile,
            MAX(t.fecha) AS fecha_fin_chile,
            COUNT(DISTINCT f.parche)::INT AS parches_distintos
        FROM bi.v_fact_partidas f
        JOIN bi.v_dim_jugador j ON j.puuid = f.puuid
        JOIN bi.v_dim_tiempo t ON t.id_tiempo = f.id_tiempo
        WHERE j.es_cohorte_objetivo IS TRUE
        GROUP BY j.nombre_completo, j.liga
        ORDER BY partidas_soloq DESC, jugador;
    """.strip()
    try:
        with _get_connection() as conn, conn.cursor() as cur:
            cur.execute(sql)
            rows = _serialize_rows(cur.fetchall())
            total_partidas = sum(r["partidas_soloq"] for r in rows)
            total_victorias = sum(r["victorias"] for r in rows)
            winrate_cohorte = round((total_victorias / total_partidas) * 100, 2) if total_partidas else 0.0
        return {
            "herramienta": "consultar_resumen_cohorte",
            "vista_bi": "bi.v_fact_partidas, bi.v_dim_jugador, bi.v_dim_tiempo",
            "origen_dw_mart": "dw.fact_partidas, dw.dim_jugador, dw.dim_tiempo",
            "sql": sql,
            "parametros": {},
            "resumen_global": {
                "jugadores_con_partidas": len(rows),
                "participaciones_cohorte": total_partidas,
                "victorias_cohorte": total_victorias,
                "winrate_cohorte_pct": winrate_cohorte,
            },
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error(
            "consultar_resumen_cohorte",
            "bi.v_fact_partidas",
            "dw.fact_partidas",
            str(exc),
        )


def consultar_kpi1_campeones(
    jugador: str | None = None,
    rol: str | None = None,
    solo_cumple_meta: bool = False,
    incluir_muestra_corta: bool = True,
    limite: int = 10,
) -> dict[str, Any]:
    """
    Consulta KPI 1 (Rendimiento y Winrate por Campeón y Rol) para un jugador o toda la cohorte objetivo.
    Meta: Winrate > 55% con al menos 5 partidas (3 a 4 partidas se muestran como MUESTRA CORTA).
    Parámetros:
    - jugador: nombre o Riot ID del jugador (ej. 'Frikz#xoro' o 'Frikz'). Si es None, consulta toda la cohorte objetivo.
    - rol: rol opcional (TOP, JUNGLE, MIDDLE, ADC, SUPPORT).
    - solo_cumple_meta: si es True, filtra solo campeones con kpi1_cumple_meta = True.
    - incluir_muestra_corta: si es True incluye desde 3 partidas; si es False exige >= 5 partidas.
    - limite: cantidad máxima de filas (1 a 50).
    """
    rol_canonico, err_rol = _normalizar_rol(rol)
    if err_rol:
        return _respuesta_error("consultar_kpi1_campeones", "bi.v_kpi_01_campeones", "mart.kpi_01_mejores_campeones", err_rol)

    lim = _clamp_limit(limite)
    min_partidas = 5 if (solo_cumple_meta or not incluir_muestra_corta) else 3

    try:
        with _get_connection() as conn:
            condiciones = ["k.kpi1_partidas >= %(min_partidas)s"]
            params: dict[str, Any] = {
                "min_partidas": min_partidas,
                "limite": lim,
            }

            if jugador and jugador.strip():
                nombre_resuelto, err_jug = _resolver_jugador(conn, jugador)
                if err_jug:
                    return {
                        **_respuesta_error(
                            "consultar_kpi1_campeones",
                            "bi.v_kpi_01_campeones",
                            "mart.kpi_01_mejores_campeones",
                            err_jug["error"],
                        ),
                        **{k: v for k, v in err_jug.items() if k != "error"},
                    }
                condiciones.append("k.kpi1_nombre_jugador = %(jugador)s")
                params["jugador"] = nombre_resuelto
            else:
                condiciones.append("j.es_cohorte_objetivo IS TRUE")

            if rol_canonico:
                condiciones.append("k.kpi1_rol = %(rol)s")
                params["rol"] = rol_canonico
            if solo_cumple_meta:
                condiciones.append("k.kpi1_cumple_meta IS TRUE")

            where_sql = " AND ".join(condiciones)
            sql = f"""
                SELECT
                    k.kpi1_nombre_jugador AS jugador,
                    k.kpi1_campeon AS campeon,
                    k.kpi1_rol AS rol,
                    k.kpi1_partidas AS partidas,
                    k.kpi1_victorias AS victorias,
                    k.kpi1_derrotas AS derrotas,
                    k.kpi1_winrate_pct AS winrate_pct,
                    k.kpi1_kda AS kda,
                    k.kpi1_puntaje_compuesto AS puntaje_compuesto,
                    k.kpi1_estado_muestra AS estado_muestra,
                    k.kpi1_cumple_meta AS cumple_meta,
                    k.kpi1_cumple_meta_label AS estado_meta
                FROM bi.v_kpi_01_campeones k
                JOIN bi.v_dim_jugador j ON j.puuid = k.puuid
                WHERE {where_sql}
                ORDER BY k.kpi1_puntaje_compuesto DESC NULLS LAST, k.kpi1_winrate_pct DESC, k.kpi1_partidas DESC
                LIMIT %(limite)s;
            """.strip()

            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = _serialize_rows(cur.fetchall())

        return {
            "herramienta": "consultar_kpi1_campeones",
            "vista_bi": "bi.v_kpi_01_campeones",
            "origen_dw_mart": "mart.kpi_01_mejores_campeones",
            "sql": sql,
            "parametros": params,
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error("consultar_kpi1_campeones", "bi.v_kpi_01_campeones", "mart.kpi_01_mejores_campeones", str(exc))


def consultar_kpi2_horarios(
    jugador: str | None = None,
    solo_muestra_suficiente: bool = False,
    limite: int = 30,
) -> dict[str, Any]:
    """
    Consulta KPI 2 (Tasa de Victorias por Bloque Horario en zona America/Santiago)
    comparando cada bloque de 4 horas frente al winrate global del jugador.
    Mínimo operativo: 10 partidas por bloque.
    Si jugador es None, consulta toda la cohorte objetivo monitoreada.
    """
    lim = _clamp_limit(limite)
    try:
        with _get_connection() as conn:
            condiciones: list[str] = []
            params: dict[str, Any] = {"limite": lim}

            if jugador and jugador.strip():
                nombre_resuelto, err_jug = _resolver_jugador(conn, jugador)
                if err_jug:
                    return {
                        **_respuesta_error(
                            "consultar_kpi2_horarios",
                            "bi.v_kpi_02_horario",
                            "mart.kpi_02_winrate_horario",
                            err_jug["error"],
                        ),
                        **{k: v for k, v in err_jug.items() if k != "error"},
                    }
                condiciones.append("k.kpi2_nombre_jugador = %(jugador)s")
                params["jugador"] = nombre_resuelto
                order_sql = "k.kpi2_bloque_orden ASC"
            else:
                condiciones.append("j.es_cohorte_objetivo IS TRUE")
                order_sql = "k.kpi2_dif_vs_global_pct DESC NULLS LAST, k.kpi2_winrate_pct DESC, k.kpi2_partidas DESC"

            if solo_muestra_suficiente:
                condiciones.append("k.kpi2_partidas >= 10")

            where_sql = " AND ".join(condiciones)
            sql = f"""
                SELECT
                    k.kpi2_nombre_jugador AS jugador,
                    k.kpi2_bloque_horario AS bloque_horario,
                    k.kpi2_bloque_desc AS franja_chile,
                    k.kpi2_partidas AS partidas,
                    k.kpi2_victorias AS victorias,
                    k.kpi2_derrotas AS derrotas,
                    k.kpi2_winrate_pct AS winrate_bloque_pct,
                    k.kpi2_winrate_global_pct AS winrate_global_pct,
                    k.kpi2_dif_vs_global_pct AS diferencia_vs_global_pct,
                    k.kpi2_recomendacion AS recomendacion
                FROM bi.v_kpi_02_horario k
                JOIN bi.v_dim_jugador j ON j.puuid = k.puuid
                WHERE {where_sql}
                ORDER BY {order_sql}
                LIMIT %(limite)s;
            """.strip()

            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = _serialize_rows(cur.fetchall())

        return {
            "herramienta": "consultar_kpi2_horarios",
            "vista_bi": "bi.v_kpi_02_horario",
            "origen_dw_mart": "mart.kpi_02_winrate_horario + dw.fact_partidas",
            "sql": sql,
            "parametros": params,
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error("consultar_kpi2_horarios", "bi.v_kpi_02_horario", "mart.kpi_02_winrate_horario", str(exc))


def consultar_kpi3_calificacion_rol(
    jugador: str | None = None,
    rol: str | None = None,
    limite: int = 25,
) -> dict[str, Any]:
    """
    Consulta KPI 3 (Calificación Integral de Desempeño por Rol en escala 1,0 a 7,0).
    Meta: Nota > 5,5 con mínimo 10 partidas en el rol. Incluye promedios de los 6 factores
    normalizados y las referencias operativas por rol.
    Si jugador es None, consulta toda la cohorte objetivo monitoreada.
    """
    rol_canonico, err_rol = _normalizar_rol(rol)
    if err_rol:
        return _respuesta_error("consultar_kpi3_calificacion_rol", "bi.v_kpi_03_calificacion_rol", "mart.kpi_03_calificacion_rol", err_rol)

    lim = _clamp_limit(limite)
    try:
        with _get_connection() as conn:
            condiciones: list[str] = []
            params: dict[str, Any] = {"limite": lim}

            if jugador and jugador.strip():
                nombre_resuelto, err_jug = _resolver_jugador(conn, jugador)
                if err_jug:
                    return {
                        **_respuesta_error(
                            "consultar_kpi3_calificacion_rol",
                            "bi.v_kpi_03_calificacion_rol",
                            "mart.kpi_03_calificacion_rol",
                            err_jug["error"],
                        ),
                        **{k: v for k, v in err_jug.items() if k != "error"},
                    }
                condiciones.append("k.kpi3_nombre_jugador = %(jugador)s")
                params["jugador"] = nombre_resuelto
            else:
                condiciones.append("j.es_cohorte_objetivo IS TRUE")

            if rol_canonico:
                condiciones.append("k.kpi3_rol = %(rol)s")
                params["rol"] = rol_canonico

            where_sql = " AND ".join(condiciones)
            sql = f"""
                SELECT
                    k.kpi3_nombre_jugador AS jugador,
                    k.kpi3_rol AS rol,
                    k.kpi3_partidas AS partidas,
                    k.kpi3_kda AS kda,
                    k.kpi3_dpm AS dpm,
                    k.kpi3_gpm AS gpm,
                    k.kpi3_vspm AS vision_min,
                    k.kpi3_torres_min AS torres_min,
                    k.kpi3_obj_jg AS objetivos_jg_partida,
                    k.kpi3_nota AS nota_1_a_7,
                    k.kpi3_estado_rendimiento AS estado_rendimiento,
                    k.kpi3_factores_referencia AS factores_referencia
                FROM bi.v_kpi_03_calificacion_rol k
                JOIN bi.v_dim_jugador j ON j.puuid = k.puuid
                WHERE {where_sql}
                ORDER BY k.kpi3_nota DESC NULLS LAST, k.kpi3_partidas DESC
                LIMIT %(limite)s;
            """.strip()

            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = _serialize_rows(cur.fetchall())

        return {
            "herramienta": "consultar_kpi3_calificacion_rol",
            "vista_bi": "bi.v_kpi_03_calificacion_rol",
            "origen_dw_mart": "mart.kpi_03_calificacion_rol",
            "sql": sql,
            "parametros": params,
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error("consultar_kpi3_calificacion_rol", "bi.v_kpi_03_calificacion_rol", "mart.kpi_03_calificacion_rol", str(exc))


def consultar_kpi4_actividad_diaria(
    jugador: str | None = None,
    solo_alertas: bool = False,
    limite: int = 15,
) -> dict[str, Any]:
    """
    Consulta KPI 4 (Control de Actividad Diaria y Alertas de Sobrecarga) en fecha local Chile.
    Meta: < 7 partidas/día (alerta si >= 7; winrate diario visible desde >= 5 partidas).
    La alerta mide volumen elevado y NO diagnostica fatiga.
    Si jugador es None, consulta toda la cohorte objetivo monitoreada.
    """
    lim = _clamp_limit(limite)
    try:
        with _get_connection() as conn:
            condiciones: list[str] = []
            params: dict[str, Any] = {"limite": lim}

            if jugador and jugador.strip():
                nombre_resuelto, err_jug = _resolver_jugador(conn, jugador)
                if err_jug:
                    return {
                        **_respuesta_error(
                            "consultar_kpi4_actividad_diaria",
                            "bi.v_kpi_04_actividad_diaria",
                            "mart.kpi_04_control_actividad_diaria",
                            err_jug["error"],
                        ),
                        **{k: v for k, v in err_jug.items() if k != "error"},
                    }
                condiciones.append("k.kpi4_nombre_jugador = %(jugador)s")
                params["jugador"] = nombre_resuelto
            else:
                condiciones.append("j.es_cohorte_objetivo IS TRUE")

            if solo_alertas:
                condiciones.append("k.kpi4_alerta_sobrecarga IS TRUE")

            where_sql = " AND ".join(condiciones)
            order_sql = (
                "k.kpi4_partidas_dia DESC, k.kpi4_horas_dia DESC, k.kpi4_fecha DESC"
                if solo_alertas
                else "k.kpi4_fecha DESC, k.kpi4_partidas_dia DESC"
            )
            sql = f"""
                SELECT
                    k.kpi4_nombre_jugador AS jugador,
                    k.kpi4_fecha AS fecha_chile,
                    k.kpi4_partidas_dia AS partidas_dia,
                    k.kpi4_horas_dia AS horas_dia,
                    k.kpi4_winrate_dia AS winrate_dia_pct,
                    k.kpi4_alerta_sobrecarga AS alerta_sobrecarga,
                    k.kpi4_estado_actividad AS estado_actividad
                FROM bi.v_kpi_04_actividad_diaria k
                JOIN bi.v_dim_jugador j ON j.puuid = k.puuid
                WHERE {where_sql}
                ORDER BY {order_sql}
                LIMIT %(limite)s;
            """.strip()

            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = _serialize_rows(cur.fetchall())

        return {
            "herramienta": "consultar_kpi4_actividad_diaria",
            "vista_bi": "bi.v_kpi_04_actividad_diaria",
            "origen_dw_mart": "mart.kpi_04_control_actividad_diaria",
            "sql": sql,
            "parametros": params,
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error(
            "consultar_kpi4_actividad_diaria",
            "bi.v_kpi_04_actividad_diaria",
            "mart.kpi_04_control_actividad_diaria",
            str(exc),
        )


def consultar_kpi5_meta_parche(
    parche: str | None = None,
    rol: str | None = None,
    solo_destacados: bool = True,
    limite: int = 15,
) -> dict[str, Any]:
    """
    Consulta KPI 5 (Meta Observado por Campeón, Rol y Parche) considerando a los 10
    participantes de las partidas recolectadas.
    Meta: Winrate > 52% con >= 10 participaciones ('Destacado en la muestra').
    No clasifica jugadores OTP ni representa todo el servidor LAS.
    """
    rol_canonico, err_rol = _normalizar_rol(rol)
    if err_rol:
        return _respuesta_error("consultar_kpi5_meta_parche", "bi.v_kpi_05_meta_parche", "mart.kpi_05_tierlist_meta_vs_otp", err_rol)

    lim = _clamp_limit(limite)
    try:
        with _get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT DISTINCT kpi5_parche
                    FROM bi.v_kpi_05_meta_parche
                    WHERE kpi5_partidas_totales >= 10
                    ORDER BY kpi5_parche DESC;
                    """
                )
                parches_disponibles = [r["kpi5_parche"] for r in cur.fetchall()]

            condiciones = ["kpi5_partidas_totales >= 10"]
            params: dict[str, Any] = {"limite": lim}

            if solo_destacados:
                condiciones.append("kpi5_clasificacion_tier = 'Destacado en la muestra'")
            if rol_canonico:
                condiciones.append("kpi5_rol = %(rol)s")
                params["rol"] = rol_canonico
            if parche and parche.strip():
                condiciones.append("kpi5_parche = %(parche)s")
                params["parche"] = parche.strip()

            where_sql = " AND ".join(condiciones)
            sql = f"""
                SELECT
                    kpi5_parche AS parche,
                    kpi5_campeon AS campeon,
                    kpi5_rol AS rol,
                    kpi5_partidas_totales AS participaciones,
                    kpi5_winrate_pct AS winrate_pct,
                    kpi5_kda_global AS kda_global,
                    kpi5_clasificacion_tier AS clasificacion
                FROM bi.v_kpi_05_meta_parche
                WHERE {where_sql}
                ORDER BY kpi5_winrate_pct DESC, kpi5_partidas_totales DESC
                LIMIT %(limite)s;
            """.strip()

            with conn.cursor() as cur:
                cur.execute(sql, params)
                rows = _serialize_rows(cur.fetchall())

        return {
            "herramienta": "consultar_kpi5_meta_parche",
            "vista_bi": "bi.v_kpi_05_meta_parche",
            "origen_dw_mart": "mart.kpi_05_tierlist_meta_vs_otp",
            "sql": sql,
            "parametros": params,
            "parches_con_muestra_suficiente": parches_disponibles,
            "total_filas": len(rows),
            "filas": rows,
        }
    except Exception as exc:
        return _respuesta_error(
            "consultar_kpi5_meta_parche",
            "bi.v_kpi_05_meta_parche",
            "mart.kpi_05_tierlist_meta_vs_otp",
            str(exc),
        )


def consultar_estado_etl() -> dict[str, Any]:
    """
    Consulta la frescura y estado del pipeline ETL: conteos actuales en las vistas BI
    (dimensión jugador, hechos DW y los 5 KPIs) más las últimas ejecuciones en bi.v_etl_audit.
    Útil para verificar si la base está vacía antes del ETL o actualizada tras la recarga.
    """
    sql_conteos = """
        SELECT 'bi.v_dim_jugador (cohorte)' AS vista, COUNT(*)::INT AS filas
        FROM bi.v_dim_jugador WHERE es_cohorte_objetivo IS TRUE
        UNION ALL SELECT 'bi.v_fact_partidas', COUNT(*)::INT FROM bi.v_fact_partidas
        UNION ALL SELECT 'bi.v_kpi_01_campeones', COUNT(*)::INT FROM bi.v_kpi_01_campeones
        UNION ALL SELECT 'bi.v_kpi_02_horario', COUNT(*)::INT FROM bi.v_kpi_02_horario
        UNION ALL SELECT 'bi.v_kpi_03_calificacion_rol', COUNT(*)::INT FROM bi.v_kpi_03_calificacion_rol
        UNION ALL SELECT 'bi.v_kpi_04_actividad_diaria', COUNT(*)::INT FROM bi.v_kpi_04_actividad_diaria
        UNION ALL SELECT 'bi.v_kpi_05_meta_parche', COUNT(*)::INT FROM bi.v_kpi_05_meta_parche;
    """.strip()
    sql_audit = """
        SELECT
            audit_id,
            audit_dag,
            audit_fecha,
            audit_filas_leidas,
            audit_filas_cargadas,
            audit_pct_nulos,
            audit_duracion_seg,
            audit_estado
        FROM bi.v_etl_audit
        ORDER BY audit_id DESC
        LIMIT 6;
    """.strip()
    try:
        with _get_connection() as conn, conn.cursor() as cur:
            cur.execute(sql_conteos)
            conteos = _serialize_rows(cur.fetchall())
            cur.execute(sql_audit)
            auditoria = _serialize_rows(cur.fetchall())

        hechos_dw = next((r["filas"] for r in conteos if r["vista"] == "bi.v_fact_partidas"), 0)
        return {
            "herramienta": "consultar_estado_etl",
            "vista_bi": "bi.v_etl_audit + vistas bi.*",
            "origen_dw_mart": "public.etl_audit + dw.* + mart.*",
            "sql": f"{sql_conteos}\n\n{sql_audit}",
            "parametros": {},
            "base_vacia": hechos_dw == 0,
            "conteos_vistas_bi": conteos,
            "total_filas": len(auditoria),
            "filas": auditoria,
        }
    except Exception as exc:
        return _respuesta_error("consultar_estado_etl", "bi.v_etl_audit", "public.etl_audit", str(exc))


def obtener_resumen_sidebar() -> dict[str, Any]:
    """
    Resumen rápido para el panel lateral de Streamlit (no consume tokens de Gemini).
    Nunca devuelve secretos de conexión.
    """
    cfg = get_db_config()
    base_info = {
        "conectado": False,
        "host": cfg["host"],
        "port": cfg["port"],
        "dbname": cfg["dbname"],
        "user": cfg["user"],
        "hechos_dw": 0,
        "filas_mart_total": 0,
        "jugadores_cohorte": 0,
        "ultimo_etl": None,
        "error": None,
    }
    try:
        with _get_connection() as conn, conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    (SELECT COUNT(*)::INT FROM bi.v_dim_jugador WHERE es_cohorte_objetivo IS TRUE) AS jugadores_cohorte,
                    (SELECT COUNT(*)::INT FROM bi.v_fact_partidas) AS hechos_dw,
                    (
                        (SELECT COUNT(*)::INT FROM bi.v_kpi_01_campeones)
                        + (SELECT COUNT(*)::INT FROM bi.v_kpi_02_horario)
                        + (SELECT COUNT(*)::INT FROM bi.v_kpi_03_calificacion_rol)
                        + (SELECT COUNT(*)::INT FROM bi.v_kpi_04_actividad_diaria)
                        + (SELECT COUNT(*)::INT FROM bi.v_kpi_05_meta_parche)
                    ) AS filas_mart_total;
                """
            )
            counts = cur.fetchone() or {}
            cur.execute(
                """
                SELECT audit_dag, audit_fecha, audit_estado, audit_filas_cargadas
                FROM bi.v_etl_audit
                WHERE audit_estado = 'SUCCESS'
                ORDER BY audit_id DESC
                LIMIT 1;
                """
            )
            last_ok = cur.fetchone()

        base_info.update(
            {
                "conectado": True,
                "jugadores_cohorte": int(counts.get("jugadores_cohorte", 0)),
                "hechos_dw": int(counts.get("hechos_dw", 0)),
                "filas_mart_total": int(counts.get("filas_mart_total", 0)),
                "ultimo_etl": _serialize_rows([last_ok])[0] if last_ok else None,
            }
        )
    except Exception as exc:
        base_info["error"] = str(exc)
    return base_info


TOOL_REGISTRY = {
    "listar_jugadores_cohorte": listar_jugadores_cohorte,
    "consultar_resumen_cohorte": consultar_resumen_cohorte,
    "consultar_kpi1_campeones": consultar_kpi1_campeones,
    "consultar_kpi2_horarios": consultar_kpi2_horarios,
    "consultar_kpi3_calificacion_rol": consultar_kpi3_calificacion_rol,
    "consultar_kpi4_actividad_diaria": consultar_kpi4_actividad_diaria,
    "consultar_kpi5_meta_parche": consultar_kpi5_meta_parche,
    "consultar_estado_etl": consultar_estado_etl,
}

ALL_TOOLS = list(TOOL_REGISTRY.values())
