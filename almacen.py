"""
almacen.py — Dónde se guarda el feedback (versión demo)
=======================================================

Todo vive en un archivo JSON: datos/feedback.json.
La primera vez se copia de datos/semilla_demo.json (feedback ficticio para que la
página de resultados tenga algo que mostrar).

Ojo: en Streamlit Cloud el archivo se borra cuando la app se reinicia, así que es
solo para el demo. En la versión que se mande a hacer, esto sería una base de datos.

Estructura del archivo:
{
  "feedback": [
    {"id", "tipo": "recognition" | "anecdote" | "quarterly", "de", "para", "fecha", "solicitud_id",
     # recognition:
     "competencia", "texto",
     # anecdote:
     "items": [{"competencia", "calificacion" (1-5), "bien", "mejorar"}],
     # quarterly:
     "trimestre", "respuestas": {"entrega", "impacto", "progreso", "progreso_comp", "foco", "foco_comp", "carrera"}
    }
  ],
  "solicitudes": [
    {"id", "de" (quien pide), "para" (a quien se le pide), "tipo", "trimestre", "mensaje",
     "fecha", "estado": "pendiente" | "completada", "feedback_id"}
  ],
  "planes": {correo: {Individual Career Path: rol, líder, autoevaluación, metas SMART...}},
  "proyectos": [
    {"id", "nombre", "cliente", "logo" (data URI o ""), "descripcion", "inicio" (AAAA-MM-DD),
     "fin" (AAAA-MM-DD o null si sigue), "lider" (correo), "equipo": [correos], "actualizado"}
  ],
  "solicitudes_hr": [
    {"id", "de", "fecha", "participar", "lograr", "con_quien": [correos], "mensaje",
     "estado": "Pending" | "In progress" | "Attended" | "Not attended", "nota_hr", "actualizado"}
  ]
}
"""
from __future__ import annotations

import json
import shutil
import threading
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

CARPETA = Path(__file__).parent / "datos"
ARCHIVO = CARPETA / "feedback.json"
SEMILLA = CARPETA / "semilla_demo.json"
ZONA = ZoneInfo("America/Mexico_City")
_CANDADO = threading.Lock()   # evita que dos personas escriban al mismo tiempo


def ahora() -> str:
    return datetime.now(ZONA).strftime("%Y-%m-%d %H:%M")


def cargar() -> dict:
    """Lee todo el feedback. Si todavía no existe el archivo, lo crea con la semilla."""
    if not ARCHIVO.exists():
        reiniciar_demo()
    datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
    datos.setdefault("planes", {})
    datos.setdefault("proyectos", [])
    datos.setdefault("solicitudes_hr", [])
    return datos


def _guardar(datos: dict) -> None:
    temporal = ARCHIVO.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(ARCHIVO)


def reiniciar_demo() -> None:
    """Regresa los datos al feedback de ejemplo."""
    CARPETA.mkdir(exist_ok=True)
    if SEMILLA.exists():
        shutil.copy(SEMILLA, ARCHIVO)
    else:
        ARCHIVO.write_text('{"feedback": [], "solicitudes": []}', encoding="utf-8")


def agregar_feedback(registro: dict) -> str:
    """Guarda un feedback nuevo. Si responde a una solicitud, la marca como completada."""
    with _CANDADO:
        datos = cargar()
        registro = {"id": uuid.uuid4().hex[:10], "fecha": ahora(), **registro}
        datos["feedback"].append(registro)
        sol_id = registro.get("solicitud_id")
        if sol_id:
            for s in datos["solicitudes"]:
                if s["id"] == sol_id:
                    s["estado"] = "completada"
                    s["feedback_id"] = registro["id"]
        _guardar(datos)
        return registro["id"]


def agregar_solicitudes(de: str, para: list[str], tipo: str, mensaje: str, trimestre: str | None) -> int:
    """Crea una solicitud de feedback por cada persona elegida."""
    with _CANDADO:
        datos = cargar()
        for correo in para:
            datos["solicitudes"].append({
                "id": uuid.uuid4().hex[:10], "de": de, "para": correo, "tipo": tipo,
                "trimestre": trimestre, "mensaje": mensaje.strip(), "fecha": ahora(),
                "estado": "pendiente", "feedback_id": None,
            })
        _guardar(datos)
        return len(para)


def guardar_plan(correo: str, plan: dict) -> None:
    """Guarda (o reemplaza) el Individual Career Path de una persona."""
    with _CANDADO:
        datos = cargar()
        datos["planes"][correo] = {**plan, "actualizado": ahora()}
        _guardar(datos)


def leer_plan(correo: str) -> dict:
    return cargar()["planes"].get(correo, {})


def cancelar_solicitud(sol_id: str) -> None:
    with _CANDADO:
        datos = cargar()
        datos["solicitudes"] = [s for s in datos["solicitudes"] if s["id"] != sol_id]
        _guardar(datos)


# ---------------------------------------------------------------------------
# Proyectos (los registra cada líder)
# ---------------------------------------------------------------------------
def guardar_proyecto(proyecto: dict) -> str:
    """Crea el proyecto o, si ya trae id, lo reemplaza."""
    with _CANDADO:
        datos = cargar()
        proyecto = {**proyecto, "actualizado": ahora()}
        if proyecto.get("id"):
            datos["proyectos"] = [proyecto if p["id"] == proyecto["id"] else p for p in datos["proyectos"]]
        else:
            proyecto["id"] = uuid.uuid4().hex[:10]
            datos["proyectos"].append(proyecto)
        _guardar(datos)
        return proyecto["id"]


def borrar_proyecto(proyecto_id: str) -> None:
    with _CANDADO:
        datos = cargar()
        datos["proyectos"] = [p for p in datos["proyectos"] if p["id"] != proyecto_id]
        _guardar(datos)


# ---------------------------------------------------------------------------
# Buzón de HR (solicitudes desde el Career path)
# ---------------------------------------------------------------------------
ESTADOS_HR = ["Pending", "In progress", "Attended", "Not attended"]


def agregar_solicitud_hr(de: str, participar: str, lograr: str, con_quien: list[str], mensaje: str) -> None:
    with _CANDADO:
        datos = cargar()
        datos["solicitudes_hr"].append({
            "id": uuid.uuid4().hex[:10], "de": de, "fecha": ahora(), "participar": participar.strip(),
            "lograr": lograr.strip(), "con_quien": con_quien, "mensaje": mensaje.strip(),
            "estado": "Pending", "nota_hr": "", "actualizado": ahora(),
        })
        _guardar(datos)


def actualizar_solicitud_hr(sol_id: str, estado: str, nota: str) -> None:
    with _CANDADO:
        datos = cargar()
        for s in datos["solicitudes_hr"]:
            if s["id"] == sol_id:
                s.update(estado=estado, nota_hr=nota.strip(), actualizado=ahora())
        _guardar(datos)
