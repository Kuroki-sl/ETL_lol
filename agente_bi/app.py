"""
Interfaz conversacional en Streamlit para el Agente BI de League of Legends (INF-522).

Ejecución local:
    streamlit run app.py
"""

from __future__ import annotations

import html
import json
import textwrap
import time
from typing import Any
from uuid import uuid4

import pandas as pd
import streamlit as st

from db_tools import obtener_resumen_sidebar
from gemini_agent import get_gemini_config, responder_pregunta_stream

st.set_page_config(
    page_title="Agente Conversacional BI — LoL Analytics",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)

PREGUNTAS_DEMO = [
    (
        "KPI 1: Campeones de Frikz en MIDDLE",
        "¿Cuáles son los mejores campeones de Frikz#xoro en MIDDLE y cuáles cumplen la meta de winrate?",
    ),
    (
        "KPI 2: Horarios de Frikz vs Global",
        "¿En qué bloque horario rinde mejor Frikz#xoro comparado con su winrate global y en cuál baja su rendimiento?",
    ),
    (
        "KPI 4: Alertas de sobrecarga (cohorte)",
        "¿Qué jugadores de la cohorte registraron alertas de sobrecarga diaria y cuántas partidas y horas jugaron esos días?",
    ),
    (
        "KPI 3 + 5: Roles de Frikz y Meta ADC/SUPP",
        "¿Qué calificación por rol obtuvo Frikz#xoro y qué campeones destacan en el meta observado en ADC y SUPPORT?",
    ),
    (
        "Estado ETL y conteos BI",
        "¿Cuál es el estado actual de carga de las vistas BI y las últimas ejecuciones del ETL?",
    ),
]

TITULO_POR_DEFECTO = "Nueva conversación"


def _limpiar_sql(sql: str) -> str:
    """Elimina la indentación heredada de strings multilínea manteniendo sangría interna."""
    lineas = (sql or "").strip().splitlines()
    if len(lineas) <= 1:
        return (sql or "").strip()

    bloques: list[str] = []
    actual: list[str] = []
    for linea in lineas:
        if not linea.strip():
            if actual:
                bloques.append(actual[0].strip() + ("\n" + textwrap.dedent("\n".join(actual[1:])) if len(actual) > 1 else ""))
                actual = []
        else:
            actual.append(linea)
    if actual:
        bloques.append(actual[0].strip() + ("\n" + textwrap.dedent("\n".join(actual[1:])) if len(actual) > 1 else ""))

    return "\n\n".join(b.strip() for b in bloques if b.strip())


def _inject_gemini_styles(mostrar_glow_vacio: bool) -> None:
    glow_css = (
        """
        [data-testid="stAppViewContainer"] {
            background: radial-gradient(circle at 52% 48%, rgba(30, 52, 115, 0.34) 0%, rgba(15, 16, 20, 1) 54%);
        }
        """
        if mostrar_glow_vacio
        else """
        [data-testid="stAppViewContainer"] {
            background: #0f1014;
        }
        """
    )

    st.markdown(
        f"""
        <style>
        {glow_css}

        /* Transiciones y animaciones suaves al cambiar o crear conversaciones */
        @keyframes chatViewEnter {{
            from {{
                opacity: 0;
                transform: translateY(10px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        @keyframes messageGlideIn {{
            from {{
                opacity: 0;
                transform: translateY(8px);
            }}
            to {{
                opacity: 1;
                transform: translateY(0);
            }}
        }}

        @keyframes caretPulse {{
            0%, 100% {{
                opacity: 1;
                transform: scaleY(1);
            }}
            50% {{
                opacity: 0.25;
                transform: scaleY(0.85);
            }}
        }}

        @keyframes starSpinPulse {{
            0%, 100% {{
                opacity: 1;
                transform: scale(1) rotate(0deg);
            }}
            50% {{
                opacity: 0.55;
                transform: scale(1.16) rotate(45deg);
            }}
        }}

        [data-testid="stAppViewContainer"],
        [data-testid="stMain"],
        section.main {{
            scroll-behavior: smooth;
        }}

        [class*="st-key-chat_view_"] {{
            animation: chatViewEnter 0.3s cubic-bezier(0.22, 1, 0.36, 1) both;
        }}

        [data-testid="stChatMessage"] {{
            animation: messageGlideIn 0.26s cubic-bezier(0.22, 1, 0.36, 1) both;
            transition: opacity 0.2s ease, transform 0.2s ease;
        }}

        [data-testid="stBottom"],
        [data-testid="stBottom"] > div {{
            background: linear-gradient(180deg, rgba(15, 16, 20, 0) 0%, rgba(15, 16, 20, 0.94) 30%, #0f1014 100%) !important;
        }}

        /* Indicadores visuales de generación en streaming */
        .streaming-status {{
            display: inline-flex;
            align-items: center;
            gap: 0.5rem;
            padding: 0.32rem 0.72rem;
            border-radius: 999px;
            background-color: rgba(138, 180, 248, 0.1);
            border: 1px solid rgba(138, 180, 248, 0.22);
            color: #c2d7fa;
            font-size: 0.84rem;
            margin: 0.2rem 0 0.4rem 0;
            animation: messageGlideIn 0.2s ease both;
        }}

        .streaming-star {{
            display: inline-block;
            color: #8ab4f8;
            font-size: 0.95rem;
            animation: starSpinPulse 1.4s ease-in-out infinite;
        }}

        .streaming-caret {{
            display: inline-block;
            width: 0.48rem;
            height: 1.05em;
            margin-left: 0.16rem;
            vertical-align: -0.15em;
            border-radius: 999px;
            background: linear-gradient(180deg, #8ab4f8 0%, #c58af9 100%);
            box-shadow: 0 0 8px rgba(138, 180, 248, 0.55);
            animation: caretPulse 0.85s ease-in-out infinite;
        }}

        /* Ocultar chrome de Streamlit (Deploy y menú ⋮) conservando el control del sidebar */
        [data-testid="stAppDeployButton"],
        [data-testid="stMainMenu"],
        #MainMenu {{
            display: none !important;
        }}

        [data-testid="stHeader"] {{
            background: transparent !important;
        }}

        /* Sidebar estilo Gemini */
        [data-testid="stSidebar"] {{
            background-color: #1b1c1f;
            border-right: 1px solid rgba(255, 255, 255, 0.06);
        }}

        [data-testid="stSidebar"] [data-testid="stSidebarContent"] {{
            padding: 0.75rem 0.65rem 1.25rem 0.65rem;
        }}

        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
            gap: 0.22rem !important;
        }}

        .gemini-brand {{
            display: flex;
            align-items: center;
            gap: 0.5rem;
            font-size: 1.05rem;
            font-weight: 600;
            color: #e3e3e3;
            padding: 0.1rem 0.65rem 0.75rem 0.65rem;
            letter-spacing: -0.01em;
        }}

        .gemini-brand-star {{
            color: #8ab4f8;
            font-size: 1.22rem;
            line-height: 1;
        }}

        .sidebar-section-label {{
            display: block;
            font-size: 0.76rem;
            font-weight: 500;
            color: #9aa0a6;
            padding: 0.95rem 0.7rem 0.45rem 0.7rem;
            margin: 0 0 0.2rem 0;
            line-height: 1.35;
            letter-spacing: 0.01em;
        }}

        /* Todos los botones del sidebar planos y alineados a la izquierda */
        [data-testid="stSidebar"] [data-testid="stButton"] button,
        [data-testid="stSidebar"] button[data-testid^="stBaseButton"] {{
            display: flex !important;
            width: 100% !important;
            justify-content: flex-start !important;
            align-items: center !important;
            text-align: left !important;
            border: none !important;
            border-radius: 999px !important;
            padding: 0.44rem 0.78rem !important;
            min-height: 2.2rem !important;
            height: auto !important;
            font-size: 0.87rem !important;
            font-weight: 400 !important;
            color: #e3e3e3 !important;
            background-color: transparent !important;
            box-shadow: none !important;
            transition: background-color 0.2s ease, transform 0.16s cubic-bezier(0.22, 1, 0.36, 1), color 0.18s ease !important;
        }}

        [data-testid="stSidebar"] [data-testid="stButton"] button:active,
        [data-testid="stSidebar"] button[data-testid^="stBaseButton"]:active {{
            transform: scale(0.985) !important;
        }}

        [data-testid="stSidebar"] [data-testid="stButton"] button > div,
        [data-testid="stSidebar"] button[data-testid^="stBaseButton"] > div,
        [data-testid="stSidebar"] button[data-testid^="stBaseButton"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] button[data-testid^="stBaseButton"] p {{
            flex: 1 1 auto !important;
            width: 100% !important;
            display: flex !important;
            justify-content: flex-start !important;
            text-align: left !important;
            margin: 0 !important;
            line-height: 1.32 !important;
        }}

        [data-testid="stSidebar"] button[data-testid^="stBaseButton"]:hover {{
            background-color: rgba(255, 255, 255, 0.08) !important;
            color: #ffffff !important;
        }}

        [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"] {{
            background-color: #282a2f !important;
            color: #ffffff !important;
            font-weight: 500 !important;
        }}

        [data-testid="stSidebar"] button[data-testid="stBaseButton-primary"]:hover {{
            background-color: #32353c !important;
        }}

        /* Botón compacto ✕ de eliminar conversación (sin recorte ni borde) */
        [data-testid="stSidebar"] .st-key-sidebar_chats {{
            margin-top: 0.18rem;
        }}

        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] {{
            gap: 0.2rem !important;
            align-items: center !important;
        }}

        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child [data-testid="stButton"] button,
        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child button[data-testid^="stBaseButton"] {{
            justify-content: center !important;
            text-align: center !important;
            padding: 0 !important;
            width: 30px !important;
            min-width: 30px !important;
            max-width: 30px !important;
            height: 30px !important;
            min-height: 30px !important;
            border-radius: 50% !important;
            color: #8e9196 !important;
            font-size: 0.82rem !important;
            margin-left: auto !important;
        }}

        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child button[data-testid^="stBaseButton"] > div,
        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child button[data-testid^="stBaseButton"] [data-testid="stMarkdownContainer"],
        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child button[data-testid^="stBaseButton"] p {{
            flex: 0 0 auto !important;
            width: auto !important;
            justify-content: center !important;
            text-align: center !important;
            line-height: 1 !important;
        }}

        [data-testid="stSidebar"] .st-key-sidebar_chats [data-testid="stHorizontalBlock"] [data-testid="stColumn"]:last-child button[data-testid^="stBaseButton"]:hover {{
            color: #f28b82 !important;
            background-color: rgba(242, 139, 130, 0.14) !important;
        }}

        /* Expanders del sidebar integrados como ítems de menú planos */
        [data-testid="stSidebar"] [data-testid="stExpander"] {{
            border: none !important;
            background-color: transparent !important;
            margin: 0 !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] details {{
            border: none !important;
            background-color: transparent !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] summary {{
            border-radius: 999px !important;
            padding: 0.44rem 0.78rem !important;
            min-height: 2.2rem !important;
            font-size: 0.87rem !important;
            font-weight: 400 !important;
            color: #e3e3e3 !important;
            background-color: transparent !important;
            transition: background-color 0.15s ease !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] summary:hover {{
            background-color: rgba(255, 255, 255, 0.08) !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] details[open] > summary {{
            background-color: rgba(255, 255, 255, 0.06) !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stExpanderDetails"] {{
            padding: 0.6rem 0.6rem 0.95rem 0.6rem !important;
            margin-top: 0.25rem !important;
            border-radius: 12px !important;
            background-color: rgba(255, 255, 255, 0.035) !important;
            border: 1px solid rgba(255, 255, 255, 0.07) !important;
            overflow: visible !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] [data-testid="stVerticalBlock"] {{
            gap: 0.35rem !important;
        }}

        /* Botones dentro de los desplegables del sidebar */
        [data-testid="stSidebar"] [data-testid="stExpander"] button[data-testid^="stBaseButton"] {{
            border-radius: 9px !important;
            font-size: 0.82rem !important;
            padding: 0.42rem 0.65rem !important;
            min-height: 2rem !important;
            background-color: rgba(255, 255, 255, 0.045) !important;
        }}

        [data-testid="stSidebar"] [data-testid="stExpander"] button[data-testid^="stBaseButton"]:hover {{
            background-color: rgba(138, 180, 248, 0.16) !important;
        }}

        /* Tarjeta compacta de Estado BD dentro del sidebar */
        .db-card {{
            font-size: 0.78rem;
            color: #c4c7c5;
            line-height: 1.4;
            padding-bottom: 0.25rem;
        }}

        .db-conn-line {{
            display: flex;
            align-items: center;
            gap: 0.4rem;
            margin: 0.25rem 0 0.5rem 0;
            font-size: 0.76rem;
            color: #d2e3fc;
            word-break: break-word;
        }}

        .db-dot-ok {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: #34a853;
            flex-shrink: 0;
        }}

        .db-dot-err {{
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: #ea4335;
            flex-shrink: 0;
        }}

        .db-metrics-grid {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.35rem;
            margin-bottom: 0.5rem;
        }}

        .db-metric-box {{
            background-color: rgba(255, 255, 255, 0.045);
            border: 1px solid rgba(255, 255, 255, 0.07);
            border-radius: 8px;
            padding: 0.38rem 0.3rem;
            text-align: center;
        }}

        .db-metric-label {{
            font-size: 0.66rem;
            color: #9aa0a6;
            margin-bottom: 0.12rem;
            white-space: nowrap;
        }}

        .db-metric-value {{
            font-size: 0.92rem;
            font-weight: 600;
            color: #f1f3f4;
        }}

        .db-meta-line {{
            font-size: 0.73rem;
            color: #9aa0a6;
            margin-top: 0.28rem;
            line-height: 1.38;
            word-break: break-word;
        }}

        .db-warn-box {{
            margin-top: 0.35rem;
            padding: 0.4rem 0.5rem;
            border-radius: 8px;
            background-color: rgba(251, 188, 4, 0.12);
            border: 1px solid rgba(251, 188, 4, 0.3);
            color: #fde293;
            font-size: 0.74rem;
            line-height: 1.35;
        }}

        .demo-hint {{
            font-size: 0.75rem;
            color: #9aa0a6;
            margin: 0 0 0.5rem 0.15rem;
            padding-bottom: 0.15rem;
            line-height: 1.38;
        }}

        /* Pantalla de bienvenida centrada estilo Gemini */
        .welcome-hero {{
            text-align: center;
            padding: 15vh 1rem 2rem 1rem;
            max-width: 720px;
            margin: 0 auto;
        }}

        .welcome-hero h1 {{
            font-size: 2.25rem;
            font-weight: 500;
            color: #f1f3f4;
            margin-bottom: 0.55rem;
            letter-spacing: -0.02em;
            animation: chatViewEnter 0.34s cubic-bezier(0.22, 1, 0.36, 1) both;
        }}

        .welcome-hero p {{
            font-size: 0.95rem;
            color: #9aa0a6;
            margin: 0 auto;
            line-height: 1.55;
            animation: chatViewEnter 0.42s cubic-bezier(0.22, 1, 0.36, 1) 0.04s both;
        }}

        .welcome-pill {{
            display: inline-block;
            margin-top: 1.1rem;
            padding: 0.3rem 0.85rem;
            border-radius: 999px;
            background-color: rgba(138, 180, 248, 0.12);
            border: 1px solid rgba(138, 180, 248, 0.25);
            color: #aecbfa;
            font-size: 0.8rem;
            animation: chatViewEnter 0.48s cubic-bezier(0.22, 1, 0.36, 1) 0.08s both;
        }}

        /* Tablas Markdown en respuestas: scroll interno limpio y filas compactas */
        [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] table {{
            display: block;
            overflow-x: auto;
            max-width: 100%;
            width: max-content;
            border-collapse: collapse;
            font-size: 0.86rem;
            line-height: 1.35;
            margin: 0.65rem 0;
        }}

        [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] th,
        [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] td {{
            padding: 0.42rem 0.68rem !important;
            border-bottom: 1px solid rgba(255, 255, 255, 0.08);
            white-space: nowrap;
        }}

        [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] th {{
            background-color: rgba(255, 255, 255, 0.05);
            font-weight: 600;
            color: #f1f3f4;
        }}

        /* Evitar scroll horizontal en el contenedor principal */
        [data-testid="stMainBlockContainer"] {{
            max-width: 920px;
            padding-top: 2rem;
            overflow-x: hidden;
        }}

        [data-testid="stChatInput"] {{
            max-width: 820px;
            margin: 0 auto;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _resumir_titulo(texto: str, max_len: int = 28) -> str:
    limpio = " ".join((texto or "").strip().split())
    if not limpio:
        return TITULO_POR_DEFECTO
    return limpio if len(limpio) <= max_len else f"{limpio[: max_len - 1].rstrip()}…"


def _crear_chat(titulo: str = TITULO_POR_DEFECTO) -> dict[str, Any]:
    return {
        "id": uuid4().hex[:8],
        "title": titulo,
        "messages": [],
    }


def _init_session_state() -> None:
    if "conversations" not in st.session_state or not st.session_state.conversations:
        inicial = _crear_chat()
        st.session_state.conversations = [inicial]
        st.session_state.active_chat_id = inicial["id"]
    if "active_chat_id" not in st.session_state:
        st.session_state.active_chat_id = st.session_state.conversations[0]["id"]
    if "pending_prompt" not in st.session_state:
        st.session_state.pending_prompt = None


def _get_active_chat() -> dict[str, Any]:
    for chat in st.session_state.conversations:
        if chat["id"] == st.session_state.active_chat_id:
            return chat
    primero = st.session_state.conversations[0]
    st.session_state.active_chat_id = primero["id"]
    return primero


def _nuevo_chat_activo(titulo: str = TITULO_POR_DEFECTO, reutilizar_si_vacio: bool = True) -> dict[str, Any]:
    actual = _get_active_chat()
    if reutilizar_si_vacio and not actual["messages"]:
        actual["title"] = titulo
        return actual

    nuevo = _crear_chat(titulo=titulo)
    st.session_state.conversations.insert(0, nuevo)
    st.session_state.active_chat_id = nuevo["id"]
    return nuevo


def _eliminar_chat(chat_id: str) -> None:
    restantes = [c for c in st.session_state.conversations if c["id"] != chat_id]
    if not restantes:
        nuevo = _crear_chat()
        st.session_state.conversations = [nuevo]
        st.session_state.active_chat_id = nuevo["id"]
    else:
        st.session_state.conversations = restantes
        if st.session_state.active_chat_id == chat_id:
            st.session_state.active_chat_id = restantes[0]["id"]


def _render_trazas(trazas: list[dict[str, Any]]) -> None:
    if not trazas:
        return

    with st.expander(f"Origen de datos y consulta SQL ejecutada ({len(trazas)} consulta(s))", expanded=False):
        for idx, traza in enumerate(trazas, start=1):
            herramienta = traza.get("herramienta", "herramienta")
            vista_bi = traza.get("vista_bi", "N/A")
            origen = traza.get("origen_dw_mart", "N/A")
            total = traza.get("total_filas", 0)
            st.markdown(
                f"**{idx}. `{herramienta}`** — Vista BI: `{vista_bi}` | Origen DW/Mart: `{origen}` | Filas devueltas: **{total}**"
            )

            if traza.get("error"):
                st.warning(f"Observación: {traza['error']}")

            params = traza.get("parametros") or {}
            if params:
                st.caption(f"Parámetros: `{json.dumps(params, ensure_ascii=False)}`")

            sql = traza.get("sql")
            if sql:
                st.code(_limpiar_sql(sql), language="sql")

            conteos_bi = traza.get("conteos_vistas_bi")
            if conteos_bi:
                st.caption("Conteos actuales por vista BI:")
                st.dataframe(pd.DataFrame(conteos_bi), width="stretch", hide_index=True)

            filas = traza.get("filas") or []
            if filas:
                st.dataframe(pd.DataFrame(filas), width="stretch", hide_index=True)
            elif not traza.get("error"):
                st.info("La consulta no devolvió registros (0 filas).")

            if idx < len(trazas):
                st.divider()


def _render_estado_bd_html(resumen: dict[str, Any], api_key: str, modelo: str) -> str:
    if resumen["conectado"]:
        hechos = f"{resumen['hechos_dw']:,}".replace(",", ".")
        kpi_rows = f"{resumen['filas_mart_total']:,}".replace(",", ".")
        cohorte = str(resumen["jugadores_cohorte"])
        conn_label = html.escape(f"{resumen['user']} · {resumen['host']}:{resumen['port']}/{resumen['dbname']}")

        extra_html = ""
        if resumen["hechos_dw"] == 0:
            extra_html = (
                '<div class="db-warn-box">'
                "Base analítica vacía (0 hechos). Lista para ejecutar <code>dag_00_pipeline_completo</code>."
                "</div>"
            )
        elif resumen["ultimo_etl"]:
            ult = resumen["ultimo_etl"]
            dag = html.escape(str(ult["audit_dag"]))
            fecha = html.escape(str(ult["audit_fecha"]))
            filas = html.escape(str(ult["audit_filas_cargadas"]))
            extra_html = f'<div class="db-meta-line">Último ETL OK: <code>{dag}</code> ({fecha} · {filas} filas)</div>'

        body_html = f"""
        <div class="db-conn-line"><span class="db-dot-ok"></span><span>{conn_label}</span></div>
        <div class="db-metrics-grid">
            <div class="db-metric-box"><div class="db-metric-label">Hechos DW</div><div class="db-metric-value">{hechos}</div></div>
            <div class="db-metric-box"><div class="db-metric-label">Filas KPI</div><div class="db-metric-value">{kpi_rows}</div></div>
            <div class="db-metric-box"><div class="db-metric-label">Cohorte</div><div class="db-metric-value">{cohorte}</div></div>
        </div>
        {extra_html}
        """
    else:
        err = html.escape(resumen.get("error") or "Sin conexión a PostgreSQL.")
        body_html = f'<div class="db-conn-line"><span class="db-dot-err"></span><span>{err}</span></div>'

    if api_key:
        llm_html = f'<div class="db-meta-line">🤖 LLM: <code>{html.escape(modelo)}</code> · solo lectura</div>'
    else:
        llm_html = '<div class="db-warn-box">Falta <code>GEMINI_API_KEY</code> en <code>agente_bi/.env</code>.</div>'

    return f'<div class="db-card">{body_html}{llm_html}</div>'


def _render_sidebar() -> None:
    with st.sidebar:
        st.markdown(
            '<div class="gemini-brand"><span class="gemini-brand-star">✦</span><span>Agente BI — LoL</span></div>',
            unsafe_allow_html=True,
        )

        # 1. En el lugar de "Nuevo chat"
        if st.button("Nueva conversación", key="btn_new_chat", width="stretch"):
            _nuevo_chat_activo(reutilizar_si_vacio=True)
            st.rerun()

        # 2. En el lugar de "Biblioteca": desplegable Estado de BD
        resumen = obtener_resumen_sidebar()
        api_key, modelo = get_gemini_config()

        if resumen["conectado"]:
            hechos_fmt = f"{resumen['hechos_dw']:,}".replace(",", ".")
            etiqueta_bd = (
                "Estado de BD (0 hechos)"
                if resumen["hechos_dw"] == 0
                else f"Estado de BD ({hechos_fmt})"
            )
        else:
            etiqueta_bd = "🗄️  Estado de BD (Sin conexión)"

        with st.expander(etiqueta_bd, expanded=False):
            if st.button("Actualizar estado BD", key="btn_refresh_db", width="stretch"):
                st.rerun()
            st.markdown(_render_estado_bd_html(resumen, api_key, modelo), unsafe_allow_html=True)

        # 3. En el lugar de "Imágenes": desplegable Preguntas demo (abre nuevo chat y ejecuta)
        with st.expander("Preguntas demo", expanded=False):
            st.markdown(
                '<div class="demo-hint">Abre un nuevo chat y ejecuta la consulta al instante.</div>',
                unsafe_allow_html=True,
            )
            for idx, (etiqueta, pregunta) in enumerate(PREGUNTAS_DEMO):
                if st.button(etiqueta, key=f"demo_btn_{idx}", width="stretch"):
                    _nuevo_chat_activo(titulo=_resumir_titulo(etiqueta), reutilizar_si_vacio=True)
                    st.session_state.pending_prompt = pregunta
                    st.rerun()

        # 4. Sección inferior de conversaciones listadas hacia abajo (como "Todas")
        st.markdown('<div class="sidebar-section-label">Conversaciones</div>', unsafe_allow_html=True)

        with st.container(key="sidebar_chats"):
            for chat in st.session_state.conversations:
                es_activo = chat["id"] == st.session_state.active_chat_id
                col_chat, col_del = st.columns([5.2, 1.15], gap="small", vertical_alignment="center")
                with col_chat:
                    if st.button(
                        chat["title"],
                        key=f"select_chat_{chat['id']}",
                        width="stretch",
                        type="primary" if es_activo else "secondary",
                    ):
                        st.session_state.active_chat_id = chat["id"]
                        st.rerun()
                with col_del:
                    if st.button("✕", key=f"del_chat_{chat['id']}", help="Eliminar conversación"):
                        _eliminar_chat(chat["id"])
                        st.rerun()


def _inject_auto_scroll_engine(force_tail: bool = False) -> None:
    """Instala un observador nativo en el documento para deslizar suavemente el scroll al generar respuestas."""
    force_js = "true" if force_tail else "false"
    st.html(
        f"""
        <script>
        (function () {{
            const win = window;
            const doc = document;
            const forceTail = {force_js};

            if (win.__agenteBiScrollEngine) {{
                win.__agenteBiScrollEngine.resetForTurn(forceTail);
                return;
            }}

            let userPausedScroll = false;
            let rafId = null;
            let tailUntil = 0;
            let lastScrollEl = null;

            function getActiveAnchor() {{
                return doc.querySelector('.streaming-caret, .streaming-status');
            }}

            function getLastChatAnchor() {{
                const msgs = doc.querySelectorAll('[data-testid="stChatMessage"]');
                return msgs.length ? msgs[msgs.length - 1] : null;
            }}

            function findScrollableContainer(anchor) {{
                const startNode = anchor || getLastChatAnchor();
                let cur = startNode ? startNode.parentElement : null;
                while (cur && cur !== doc.body && cur !== doc.documentElement) {{
                    const oy = win.getComputedStyle(cur).overflowY;
                    if ((oy === 'auto' || oy === 'scroll' || oy === 'overlay') && cur.scrollHeight > cur.clientHeight + 4) {{
                        lastScrollEl = cur;
                        return cur;
                    }}
                    cur = cur.parentElement;
                }}
                if (lastScrollEl && doc.contains(lastScrollEl) && lastScrollEl.scrollHeight > lastScrollEl.clientHeight + 4) {{
                    return lastScrollEl;
                }}
                const fallbacks = [
                    doc.querySelector('[data-testid="stMain"]'),
                    doc.querySelector('section.main'),
                    doc.querySelector('[data-testid="stAppViewContainer"]'),
                    doc.scrollingElement,
                    doc.documentElement,
                ];
                for (const el of fallbacks) {{
                    if (el && el.scrollHeight > el.clientHeight + 4) {{
                        lastScrollEl = el;
                        return el;
                    }}
                }}
                return fallbacks.find(Boolean) || doc.documentElement;
            }}

            function stepSmoothScroll() {{
                rafId = null;
                if (userPausedScroll) return;

                const anchor = getActiveAnchor();
                const now = Date.now();
                if (anchor) {{
                    tailUntil = now + 1200;
                }}

                const el = findScrollableContainer(anchor);
                if (!el) return;

                const maxTop = el.scrollHeight - el.clientHeight;
                const distance = maxTop - el.scrollTop;

                if (distance > 1.0 && (anchor || now < tailUntil)) {{
                    const delta = Math.max(4, distance * 0.22);
                    el.scrollTop = Math.min(maxTop, el.scrollTop + delta);
                    rafId = win.requestAnimationFrame(stepSmoothScroll);
                }} else if (anchor || now < tailUntil) {{
                    rafId = win.requestAnimationFrame(stepSmoothScroll);
                }}
            }}

            function kickScroll() {{
                if (userPausedScroll) return;
                if (!rafId) {{
                    rafId = win.requestAnimationFrame(stepSmoothScroll);
                }}
            }}

            doc.addEventListener('wheel', function (e) {{
                if (!getActiveAnchor() && Date.now() >= tailUntil) return;
                if (e.deltaY < -4) {{
                    userPausedScroll = true;
                }} else if (e.deltaY > 4) {{
                    const el = findScrollableContainer(getActiveAnchor());
                    if (el && (el.scrollHeight - el.clientHeight - el.scrollTop) < 90) {{
                        userPausedScroll = false;
                        kickScroll();
                    }}
                }}
            }}, {{ passive: true }});

            doc.addEventListener('touchstart', function () {{
                if (!getActiveAnchor()) return;
                const el = findScrollableContainer(getActiveAnchor());
                if (el && (el.scrollHeight - el.clientHeight - el.scrollTop) > 120) {{
                    userPausedScroll = true;
                }}
            }}, {{ passive: true }});

            const observer = new MutationObserver(function () {{
                if (getActiveAnchor() || Date.now() < tailUntil) {{
                    kickScroll();
                }}
            }});

            observer.observe(doc.body, {{
                childList: true,
                subtree: true,
                characterData: true,
            }});

            win.__agenteBiScrollEngine = {{
                resetForTurn: function (shouldTail) {{
                    userPausedScroll = false;
                    if (shouldTail || getActiveAnchor()) {{
                        tailUntil = Date.now() + 1200;
                        kickScroll();
                    }}
                }},
            }};

            if (forceTail) {{
                tailUntil = Date.now() + 1200;
                kickScroll();
            }}
        }})();
        </script>
        """,
        unsafe_allow_javascript=True,
    )


def _fragmentar_para_fluidez(texto: str, tamano: int = 24) -> list[str]:
    """Divide ráfagas largas de streaming en micro-fragmentos para una escritura visual fluida."""
    if len(texto) <= tamano:
        return [texto]
    partes: list[str] = []
    idx = 0
    total = len(texto)
    while idx < total:
        fin = min(idx + tamano, total)
        if fin < total:
            corte_espacio = texto.rfind(" ", idx, fin)
            corte_salto = texto.rfind("\n", idx, fin)
            corte = max(corte_espacio, corte_salto)
            if corte > idx + 4:
                fin = corte + 1
        partes.append(texto[idx:fin])
        idx = fin
    return partes


def _formatear_con_cursor(texto: str) -> str:
    """Agrega el cursor animado al final sin romper la última fila de una tabla Markdown."""
    if not texto:
        return '<span class="streaming-caret"></span>'
    ultima_linea = texto.splitlines()[-1] if texto.splitlines() else ""
    separador = "\n\n" if ultima_linea.lstrip().startswith("|") else ""
    return f"{texto}{separador}<span class=\"streaming-caret\"></span>"


def main() -> None:
    _init_session_state()
    chat_activo = _get_active_chat()
    prompt_pendiente = st.session_state.pop("pending_prompt", None)

    esta_vacio = (not chat_activo["messages"]) and (not prompt_pendiente)
    force_tail_scroll = bool(st.session_state.pop("scroll_to_end_once", False))
    _inject_gemini_styles(mostrar_glow_vacio=esta_vacio)
    _inject_auto_scroll_engine(force_tail=force_tail_scroll)
    _render_sidebar()

    prompt_chat = st.chat_input("Pregúntale al Agente BI sobre los 5 KPIs...")
    prompt = prompt_pendiente or prompt_chat

    with st.container(key=f"chat_view_{chat_activo['id']}"):
        if esta_vacio and not prompt:
            st.markdown(
                """
                <div class="welcome-hero">
                    <h1>¿Por dónde empezamos?</h1>
                    <p>
                        Consulta cualquier cosa, las respuestas se haran sobre la Base de Datos en tiempo real.
                    </p>
                    <span class="welcome-pill">Solo lectura · bi_reader · INF-522</span>
                </div>
                """,
                unsafe_allow_html=True,
            )
        else:
            for msg in chat_activo["messages"]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    if msg["role"] == "assistant" and msg.get("trazas"):
                        _render_trazas(msg["trazas"])

        if prompt:
            historial_previo = [
                {"role": m["role"], "content": m["content"]}
                for m in chat_activo["messages"]
            ]

            titulo_actualizado = False
            if chat_activo["title"] == TITULO_POR_DEFECTO:
                chat_activo["title"] = _resumir_titulo(prompt)
                titulo_actualizado = True

            chat_activo["messages"].append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            with st.chat_message("assistant"):
                status_placeholder = st.empty()
                response_placeholder = st.empty()

                acumulado = ""
                resultado_final: dict[str, Any] = {
                    "respuesta": "",
                    "trazas": [],
                    "modelo": "",
                    "error": None,
                }

                status_placeholder.markdown(
                    '<div class="streaming-status"><span class="streaming-star">✦</span>'
                    "<span>Consultando vistas BI en PostgreSQL…</span></div>",
                    unsafe_allow_html=True,
                )

                for evento in responder_pregunta_stream(prompt, historial=historial_previo):
                    tipo = evento.get("tipo")
                    if tipo == "estado" and not acumulado:
                        texto_estado = html.escape(str(evento.get("texto", "Procesando…")))
                        status_placeholder.markdown(
                            '<div class="streaming-status"><span class="streaming-star">✦</span>'
                            f"<span>{texto_estado}</span></div>",
                            unsafe_allow_html=True,
                        )
                    elif tipo == "delta":
                        if not acumulado:
                            status_placeholder.empty()
                        fragmentos = _fragmentar_para_fluidez(evento.get("texto", ""))
                        pausa = 0.011 if len(fragmentos) > 1 else 0.0
                        for frag in fragmentos:
                            acumulado += frag
                            response_placeholder.markdown(
                                _formatear_con_cursor(acumulado),
                                unsafe_allow_html=True,
                            )
                            if pausa:
                                time.sleep(pausa)
                    elif tipo == "final":
                        resultado_final = evento

                status_placeholder.empty()
                texto_final = resultado_final.get("respuesta") or acumulado
                response_placeholder.markdown(texto_final)
                if resultado_final.get("trazas"):
                    _render_trazas(resultado_final["trazas"])

            chat_activo["messages"].append(
                {
                    "role": "assistant",
                    "content": texto_final,
                    "trazas": resultado_final.get("trazas", []),
                }
            )

            if titulo_actualizado:
                st.session_state.scroll_to_end_once = True
                st.rerun()


if __name__ == "__main__":
    main()
