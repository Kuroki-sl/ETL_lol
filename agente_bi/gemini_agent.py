"""
Orquestador del Agente Conversacional BI con Google Gemini (SDK google-genai).

Usa Function Calling controlado sobre db_tools.py (solo lectura sobre vistas bi.*)
para responder en lenguaje natural con datos reales de PostgreSQL, garantizando
trazabilidad verificable 1 a 1 con Qlik Sense Desktop y cero alucinaciones.
"""

from __future__ import annotations

from collections.abc import Iterator
import inspect
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from google import genai
from google.genai import types

from db_tools import ALL_TOOLS, TOOL_REGISTRY

ENV_PATH = Path(__file__).with_name(".env")
load_dotenv(ENV_PATH)

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"
MAX_TOOL_ROUNDS = 5
MAX_HISTORY_MESSAGES = 8

SYSTEM_PROMPT = """
Eres el Agente Conversacional Analítico del proyecto de Business Intelligence de League of Legends (INF-522).
Tu trabajo es responder preguntas de negocio en español usando EXCLUSIVAMENTE datos reales obtenidos mediante las herramientas conectadas a PostgreSQL (esquema `bi.*`, rol solo lectura `bi_reader`), exactamente la misma fuente que consume Qlik Sense Desktop.

REGLAS ESTRICTAS (OBLIGATORIAS):
1. PROHIBIDO ALUCINAR O USAR CONOCIMIENTO GENÉRICO:
   - Nunca inventes cifras, campeones, parches, horarios, notas ni jugadores.
   - Ante cualquier pregunta que requiera datos, métricas, rankings, alertas, parches o estado del ETL, DEBES invocar una o más herramientas antes de responder.
   - Si una herramienta retorna 0 filas o indica que la base analítica está vacía (por ejemplo, antes de ejecutar el ETL en la demo), dilo explícitamente: informa que actualmente no hay datos cargados en `dw.*`/`mart.*` y sugiere ejecutar `dag_00_pipeline_completo` en Airflow.
   - Si un jugador no existe, indica exactamente qué jugadores de la cohorte están disponibles según la herramienta.
   - Si un campo numérico devuelto por una herramienta es `null` (por ejemplo `nota_1_a_7` en `Muestra insuficiente` o `winrate_dia_pct` con `< 5` partidas), muéstralo SIEMPRE como `—` o `Sin evaluar`; NUNCA repitas, interpoles ni arrastres el valor de otra fila.

2. REGLAS METODOLÓGICAS DEL PROYECTO (respétalas siempre al interpretar):
   - Solo se analizan partidas clasificatorias Solo/Duo (`queue_id = 420`) sin remakes (< 5 min).
   - Roles canónicos del modelo: `TOP`, `JUNGLE`, `MIDDLE`, `ADC`, `SUPPORT`.
   - **KPI 1 (Campeones y Rol):** Meta `Winrate > 55%` evaluada desde `>= 5` partidas. Entre `3` y `4` partidas se reporta como `MUESTRA CORTA` (exploratorio, sin declarar cumplimiento de meta). El puntaje compuesto pondera winrate (60%), KDA (25%) y volumen hasta 50 partidas (15%).
   - **KPI 2 (Bloques Horarios):** Bloques de 4 horas en hora local de Chile (`America/Santiago`). Mínimo operativo: `10` partidas por bloque. Compara el winrate del bloque contra el winrate global del jugador. Describe asociación observada, NO causalidad.
   - **KPI 3 (Calificación por Rol):** Escala chilena `1,0` a `7,0`, meta `Nota > 5,5`, mínimo `10` partidas en el rol. Usa 2 factores normalizados con referencias operativas del proyecto (NO son benchmarks oficiales de Riot).
   - **KPI 4 (Actividad Diaria):** Fecha local Chile. Meta `< 7` partidas/día; alerta de sobrecarga desde `>= 7` partidas/día; winrate diario visible desde `>= 5` partidas. **IMPORTANTE:** la alerta mide volumen elevado de juego y NO diagnostica fatiga.
   - **KPI 5 (Meta Observado por Parche):** Considera los 10 participantes de las partidas recolectadas. Meta: `Winrate > 52%` y `>= 10` participaciones (`Destacado en la muestra`). **IMPORTANTE:** refleja el meta observado en la muestra recolectada; NO clasifica jugadores OTP ni representa a todo el servidor LAS.

3. SEGURIDAD Y PRIVACIDAD:
   - Nunca reveles credenciales, claves API, contraseñas, cadenas de conexión ni `puuid` internos.
   - Si el usuario solicita modificar, borrar o insertar datos, explica que el agente opera estrictamente en modo solo lectura (`bi_reader`).

4. FORMATO DE RESPUESTA:
   - Responde en español, con estructura clara (resumen directo, cifras exactas en lista o tabla Markdown breve, interpretación/recomendación acotada a los datos).
   - Cierra siempre con una línea corta: **Fuente verificada:** indicando la(s) vista(s) `bi.*` y tabla(s) `mart.*`/`dw.*` consultadas.
""".strip()


def get_gemini_config() -> tuple[str, str]:
    """Obtiene la API key y el modelo Gemini configurados en agente_bi/.env."""
    load_dotenv(ENV_PATH, override=False)
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    return api_key, model


def _sanitizar_error_gemini(exc: Exception) -> str:
    """Devuelve un mensaje seguro para el usuario sin exponer claves ni secretos."""
    texto = str(exc)
    api_key, _ = get_gemini_config()
    if api_key and api_key in texto:
        texto = texto.replace(api_key, "[REDACTED]")
    lower = texto.lower()
    if "api_key" in lower or "api key" in lower or "permission_denied" in lower or "401" in lower:
        return (
            "La clave `GEMINI_API_KEY` en `agente_bi/.env` es inválida o no tiene permisos. "
            "Verifica tu clave en Google AI Studio."
        )
    if "429" in lower or "resource_exhausted" in lower or "quota" in lower:
        return (
            "Se alcanzó temporalmente el límite de cuota de Gemini API (HTTP 429). "
            "Espera unos segundos y vuelve a intentar, o cambia `GEMINI_MODEL` en `agente_bi/.env`."
        )
    return f"Ocurrió un error al consultar Gemini API: {texto[:240]}"


def _ejecutar_herramienta(nombre: str, args: dict[str, Any] | None) -> dict[str, Any]:
    """Ejecuta una herramienta registrada filtrando parámetros válidos de forma segura."""
    func = TOOL_REGISTRY.get(nombre)
    if func is None:
        return {
            "herramienta": nombre,
            "vista_bi": "desconocida",
            "origen_dw_mart": "desconocido",
            "sql": "",
            "parametros": {},
            "total_filas": 0,
            "filas": [],
            "error": f"Herramienta '{nombre}' no está permitida.",
        }

    raw_args = dict(args or {})
    sig = inspect.signature(func)
    filtered_args = {k: v for k, v in raw_args.items() if k in sig.parameters}
    try:
        return func(**filtered_args)
    except Exception as exc:
        return {
            "herramienta": nombre,
            "vista_bi": "",
            "origen_dw_mart": "",
            "sql": "",
            "parametros": filtered_args,
            "total_filas": 0,
            "filas": [],
            "error": f"Error ejecutando {nombre}: {exc}",
        }


def _construir_contents(pregunta: str, historial: list[dict[str, Any]] | None) -> list[types.Content]:
    contents: list[types.Content] = []
    for msg in (historial or [])[-MAX_HISTORY_MESSAGES:]:
        rol_msg = msg.get("role", "")
        texto = (msg.get("content") or "").strip()
        if not texto:
            continue
        gemini_role = "model" if rol_msg == "assistant" else "user"
        contents.append(types.Content(role=gemini_role, parts=[types.Part.from_text(text=texto)]))

    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=pregunta.strip())]))
    return contents


def _extraer_texto_respuesta(response: Any) -> str:
    """Extrae el texto final de una respuesta Gemini sin disparar warnings de parts mixtas."""
    candidates = getattr(response, "candidates", None) or []
    if candidates:
        content = getattr(candidates[0], "content", None)
        parts = getattr(content, "parts", None) or []
        textos = [
            p.text
            for p in parts
            if getattr(p, "text", None) and not getattr(p, "thought", False)
        ]
        if textos:
            return "\n".join(textos).strip()
    try:
        return (response.text or "").strip()
    except Exception:
        return ""


def responder_pregunta_stream(
    pregunta: str,
    historial: list[dict[str, Any]] | None = None,
) -> Iterator[dict[str, Any]]:
    """
    Variante en streaming de responder_pregunta para UI conversacional fluida.

    Emite eventos dict:
    - {"tipo": "estado", "texto": str}
    - {"tipo": "herramienta", "traza": dict}
    - {"tipo": "delta", "texto": str}
    - {"tipo": "final", "respuesta": str, "trazas": list[dict], "modelo": str, "error": str | None}
    """
    api_key, model = get_gemini_config()
    if not api_key:
        msg = (
            "No se encontró `GEMINI_API_KEY` en `ETL_lol/agente_bi/.env`. "
            "Copia `.env.example` a `.env`, agrega tu clave de Google AI Studio y recarga la aplicación."
        )
        yield {
            "tipo": "final",
            "respuesta": msg,
            "trazas": [],
            "modelo": model,
            "error": "GEMINI_API_KEY_MISSING",
        }
        return

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=ALL_TOOLS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.1,
    )

    contents = _construir_contents(pregunta, historial)
    trazas: list[dict[str, Any]] = []

    try:
        for ronda in range(MAX_TOOL_ROUNDS):
            if ronda == 0:
                yield {"tipo": "estado", "texto": "Analizando tu pregunta y consultando vistas BI…"}
            else:
                yield {"tipo": "estado", "texto": "Redactando respuesta verificada con los datos obtenidos…"}

            collected_parts: list[types.Part] = []
            function_calls: list[Any] = []
            textos_ronda: list[str] = []

            stream = client.models.generate_content_stream(
                model=model,
                contents=contents,
                config=config,
            )

            for chunk in stream:
                chunk_fcs = getattr(chunk, "function_calls", None) or []
                if chunk_fcs:
                    function_calls.extend(chunk_fcs)

                candidates = getattr(chunk, "candidates", None) or []
                if not candidates:
                    continue
                content = getattr(candidates[0], "content", None)
                parts = getattr(content, "parts", None) or []
                for part in parts:
                    collected_parts.append(part)
                    is_thought = bool(getattr(part, "thought", False))
                    part_text = getattr(part, "text", None)
                    if part_text and not is_thought and not getattr(part, "function_call", None):
                        textos_ronda.append(part_text)
                        yield {"tipo": "delta", "texto": part_text}

            if not function_calls:
                texto_final = "".join(textos_ronda).strip()
                if not texto_final:
                    texto_final = "No se obtuvo respuesta textual del modelo. Intenta reformular tu consulta."
                yield {
                    "tipo": "final",
                    "respuesta": texto_final,
                    "trazas": trazas,
                    "modelo": model,
                    "error": None,
                }
                return

            if collected_parts:
                contents.append(types.Content(role="model", parts=collected_parts))

            response_parts: list[types.Part] = []
            for fc in function_calls:
                fc_name = fc.name
                fc_args = dict(fc.args) if fc.args else {}
                yield {"tipo": "estado", "texto": f"Consultando PostgreSQL (`{fc_name}`)…"}
                resultado = _ejecutar_herramienta(fc_name, fc_args)
                trazas.append(resultado)
                yield {"tipo": "herramienta", "traza": resultado}
                response_parts.append(
                    types.Part.from_function_response(
                        name=fc_name,
                        response={"result": resultado},
                    )
                )

            contents.append(types.Content(role="user", parts=response_parts))

        # Si agotó rondas de herramientas, sintetizamos en streaming sin más tools
        yield {"tipo": "estado", "texto": "Sintetizando respuesta final…"}
        textos_final: list[str] = []
        final_stream = client.models.generate_content_stream(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
            ),
        )
        for chunk in final_stream:
            candidates = getattr(chunk, "candidates", None) or []
            if not candidates:
                continue
            content = getattr(candidates[0], "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                part_text = getattr(part, "text", None)
                if part_text and not getattr(part, "thought", False):
                    textos_final.append(part_text)
                    yield {"tipo": "delta", "texto": part_text}

        texto_completo = "".join(textos_final).strip() or (
            "Se ejecutaron las consultas pero no fue posible sintetizar la respuesta final."
        )
        yield {
            "tipo": "final",
            "respuesta": texto_completo,
            "trazas": trazas,
            "modelo": model,
            "error": None,
        }
    except Exception as exc:
        msg = _sanitizar_error_gemini(exc)
        yield {
            "tipo": "final",
            "respuesta": msg,
            "trazas": trazas,
            "modelo": model,
            "error": msg,
        }


def responder_pregunta(
    pregunta: str,
    historial: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """
    Procesa una pregunta en lenguaje natural usando Gemini + Function Calling sobre PostgreSQL.

    Retorna:
    {
        "respuesta": str,
        "trazas": list[dict],   # cada herramienta SQL ejecutada con vista, SQL, parámetros y filas
        "modelo": str,
        "error": str | None,
    }
    """
    api_key, model = get_gemini_config()
    if not api_key:
        return {
            "respuesta": (
                "No se encontró `GEMINI_API_KEY` en `ETL_lol/agente_bi/.env`. "
                "Copia `.env.example` a `.env`, agrega tu clave de Google AI Studio y recarga la aplicación."
            ),
            "trazas": [],
            "modelo": model,
            "error": "GEMINI_API_KEY_MISSING",
        }

    client = genai.Client(api_key=api_key)
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=ALL_TOOLS,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        temperature=0.1,
    )

    contents = _construir_contents(pregunta, historial)
    trazas: list[dict[str, Any]] = []

    try:
        for _ in range(MAX_TOOL_ROUNDS):
            response = client.models.generate_content(
                model=model,
                contents=contents,
                config=config,
            )

            function_calls = getattr(response, "function_calls", None) or []
            if not function_calls:
                texto_final = _extraer_texto_respuesta(response)
                if not texto_final:
                    texto_final = "No se obtuvo respuesta textual del modelo. Intenta reformular tu consulta."
                return {
                    "respuesta": texto_final,
                    "trazas": trazas,
                    "modelo": model,
                    "error": None,
                }

            # Conservamos el contenido íntegro del modelo (incluyendo function_call y signatures)
            if response.candidates and response.candidates[0].content:
                contents.append(response.candidates[0].content)

            response_parts: list[types.Part] = []
            for fc in function_calls:
                fc_name = fc.name
                fc_args = dict(fc.args) if fc.args else {}
                resultado = _ejecutar_herramienta(fc_name, fc_args)
                trazas.append(resultado)

                # Enviamos al modelo la respuesta estructurada de la herramienta
                response_parts.append(
                    types.Part.from_function_response(
                        name=fc_name,
                        response={"result": resultado},
                    )
                )

            contents.append(types.Content(role="user", parts=response_parts))

        # Si agotó las rondas de herramientas, solicitamos síntesis final sin más tools
        final_resp = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_PROMPT,
                temperature=0.1,
            ),
        )
        return {
            "respuesta": _extraer_texto_respuesta(final_resp)
            or "Se ejecutaron las consultas pero no fue posible sintetizar la respuesta final.",
            "trazas": trazas,
            "modelo": model,
            "error": None,
        }
    except Exception as exc:
        msg = _sanitizar_error_gemini(exc)
        return {
            "respuesta": msg,
            "trazas": trazas,
            "modelo": model,
            "error": msg,
        }
