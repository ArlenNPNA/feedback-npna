"""
almacen.py — Dónde se guarda el feedback
========================================

Todo vive en una base de datos para que dure años:
- En producción (Cloud Run): Postgres en Cloud SQL. La dirección va en DATABASE_URL
  (variable de entorno o Secrets de Streamlit).
- En tu compu, si no hay DATABASE_URL: un archivo SQLite en datos/feedback.db.

Las páginas no tocan la base directamente: usan las funciones de este archivo
(cargar, agregar_feedback, guardar_plan...), que devuelven los mismos diccionarios
que la versión anterior en JSON.

Modo demo (MODO_DEMO = true en los Secrets o en el entorno):
- La primera vez que la base está vacía, se llena con tu datos/feedback.json local
  (si existe) o con datos/semilla_demo.json.
- Aparecen "View as (demo)" y "Delete test data" en el menú del avatar.
Para publicarla con el equipo: MODO_DEMO = false y vacía la base con
`python datos_cli.py vaciar` (ver README).

Tablas (cada una guarda el registro completo en "datos" y repite aparte las
columnas que sirven para buscar):
  feedback        id, tipo, de, para, fecha, datos
  solicitudes     id, de, para, estado, fecha, datos
  planes          correo, actualizado, datos       (Individual Career Path)
  proyectos       id, lider, actualizado, datos
  solicitudes_hr  id, de, estado, fecha, datos     (buzón de HR)
  personas        correo, nombre, primer_acceso, ultimo_acceso, foto   (quién ha entrado; foto = enlace a su foto de Google)
  directorio      clave, datos                     (puesto, rol y accesos que asigna HR desde la página)
  meta            clave, valor                     (ej. si ya se cargaron los datos iniciales)

Formato de cada registro (igual que antes):
  feedback:   {"id", "tipo": "recognition" | "anecdote" | "quarterly", "de", "para", "fecha", "solicitud_id",
               recognition: "competencia", "texto"
               anecdote:    "items": [{"competencia", "calificacion" (1-5), "bien", "mejorar"}]
               quarterly:   "trimestre", "respuestas": {...}}
  solicitudes: {"id", "de", "para", "tipo", "trimestre", "mensaje", "fecha", "estado": "pendiente" | "completada",
                "feedback_id"}
  planes:      {correo: {rol, líder, autoevaluación, metas SMART..., "actualizado"}}
  proyectos:   {"id", "nombre", "cliente", "logo", "descripcion", "inicio", "fin", "lider", "equipo", "actualizado"}
  solicitudes_hr: {"id", "de", "fecha", "participar", "lograr", "con_quien", "mensaje", "estado", "nota_hr",
                   "actualizado"}
  directorio:  {"correo", "nombre", "puesto", "rol", "hr", "lider", "demo", "actualizado", "actualizado_por"}
"""
from __future__ import annotations

import json
import os
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy import (JSON, Column, MetaData, String, Table, Text, create_engine, delete, insert, inspect, select,
                        text, update)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.engine import Connection, Engine

CARPETA = Path(__file__).parent / "datos"
ARCHIVO_JSON_VIEJO = CARPETA / "feedback.json"   # el archivo de la versión anterior (solo en tu compu)
SEMILLA = CARPETA / "semilla_demo.json"
ZONA = ZoneInfo("America/Mexico_City")
ESTADOS_HR = ["Pending", "In progress", "Attended", "Not attended"]


# ---------------------------------------------------------------------------
# Ajustes (variables de entorno o Secrets de Streamlit)
# ---------------------------------------------------------------------------
def ajuste(nombre: str, defecto=None):
    """Busca primero en las variables de entorno y luego en los Secrets de Streamlit."""
    if os.environ.get(nombre) not in (None, ""):
        return os.environ[nombre]
    try:
        import streamlit as st
        return st.secrets.get(nombre, defecto)
    except Exception:
        return defecto


def modo_demo() -> bool:
    return str(ajuste("MODO_DEMO", "false")).strip().lower() in ("1", "true", "yes", "si", "sí")


# ---------------------------------------------------------------------------
# Tablas
# ---------------------------------------------------------------------------
_JSON = JSON().with_variant(JSONB(), "postgresql")
_meta = MetaData()


def _tabla(nombre: str, *columnas: Column) -> Table:
    return Table(nombre, _meta, *columnas,
                 Column("creado", String(32), nullable=False),   # para mantener el orden en que se crearon
                 Column("datos", _JSON, nullable=False))


T_FEEDBACK = _tabla("feedback", Column("id", String(32), primary_key=True), Column("tipo", String(20), index=True),
                    Column("de", String(200), index=True), Column("para", String(200), index=True),
                    Column("fecha", String(16)))
T_SOLICITUDES = _tabla("solicitudes", Column("id", String(32), primary_key=True),
                       Column("de", String(200), index=True), Column("para", String(200), index=True),
                       Column("estado", String(20)), Column("fecha", String(16)))
T_PLANES = _tabla("planes", Column("correo", String(200), primary_key=True), Column("actualizado", String(16)))
T_PROYECTOS = _tabla("proyectos", Column("id", String(32), primary_key=True), Column("lider", String(200), index=True),
                     Column("actualizado", String(16)))
T_SOLICITUDES_HR = _tabla("solicitudes_hr", Column("id", String(32), primary_key=True),
                          Column("de", String(200), index=True), Column("estado", String(20)),
                          Column("fecha", String(16)))
T_PERSONAS = Table("personas", _meta, Column("correo", String(200), primary_key=True), Column("nombre", Text),
                   Column("primer_acceso", String(16)), Column("ultimo_acceso", String(16)), Column("foto", Text))
# La clave es el correo; lo que se guarda en modo demo lleva "demo:" antes, para que nadie se dé accesos
# en el demo y los conserve cuando se apague (ver directorio()).
T_DIRECTORIO = _tabla("directorio", Column("clave", String(210), primary_key=True))
T_META = Table("meta", _meta, Column("clave", String(50), primary_key=True), Column("valor", Text))

TABLAS_DATOS = [T_FEEDBACK, T_SOLICITUDES, T_PLANES, T_PROYECTOS, T_SOLICITUDES_HR]


# ---------------------------------------------------------------------------
# Conexión
# ---------------------------------------------------------------------------
_motor: Engine | None = None
_candado = threading.Lock()


def url_base() -> str:
    url = ajuste("DATABASE_URL")
    if not url:
        CARPETA.mkdir(exist_ok=True)
        return f"sqlite:///{CARPETA / 'feedback.db'}"
    url = str(url)
    # Acepta "postgres://..." o "postgresql://..." y usa el driver psycopg 3
    for viejo in ("postgres://", "postgresql://"):
        if url.startswith(viejo):
            return "postgresql+psycopg://" + url[len(viejo):]
    return url


def motor() -> Engine:
    """Crea la conexión (una sola vez) y las tablas si no existen."""
    global _motor
    with _candado:
        if _motor is None:
            m = create_engine(url_base(), pool_pre_ping=True, pool_recycle=1800)
            _meta.create_all(m)
            _agregar_columna_foto(m)
            _sembrar_si_hace_falta(m)
            _motor = m
    return _motor


def _agregar_columna_foto(m: Engine) -> None:
    """Las bases creadas antes de que se guardara la foto de Google no tienen esa columna: se agrega sin tocar lo demás."""
    if any(c["name"] == "foto" for c in inspect(m).get_columns("personas")):
        return
    si_falta = "IF NOT EXISTS " if m.dialect.name == "postgresql" else ""
    with m.begin() as con:
        con.execute(text(f"ALTER TABLE personas ADD COLUMN {si_falta}foto TEXT"))


def ahora() -> str:
    return datetime.now(ZONA).strftime("%Y-%m-%d %H:%M")


def _marca() -> str:
    return datetime.now(ZONA).isoformat(timespec="microseconds")


def _nuevo_id() -> str:
    return uuid.uuid4().hex[:10]


# ---------------------------------------------------------------------------
# Ayudas internas para escribir
# ---------------------------------------------------------------------------
def _columnas(tabla: Table, registro: dict) -> dict:
    """Las columnas "de búsqueda" de la tabla, tomadas del registro."""
    return {c.name: registro.get(c.name) for c in tabla.columns if c.name not in ("creado", "datos")}


def _insertar(con: Connection, tabla: Table, registro: dict, **extra) -> None:
    con.execute(insert(tabla).values(**_columnas(tabla, {**registro, **extra}), creado=_marca(), datos=registro))


def _modificar(con: Connection, tabla: Table, llave: str, valor: str, cambios: dict) -> None:
    """Lee el registro, le aplica los cambios y lo vuelve a guardar."""
    col = tabla.c[llave]
    fila = con.execute(select(tabla.c.datos).where(col == valor)).first()
    if fila is None:
        return
    registro = {**fila.datos, **cambios}
    con.execute(update(tabla).where(col == valor).values(**_columnas(tabla, registro), datos=registro))


# ---------------------------------------------------------------------------
# Leer
# ---------------------------------------------------------------------------
# Las páginas llaman cargar() muchas veces por pantalla, así que se guarda una copia en memoria.
# Se descarta cada vez que la app guarda algo y, por si alguien cambió la base desde fuera
# (datos_cli.py u otra instancia), también cada SEGUNDOS_COPIA segundos.
# Importante: no modifiques lo que devuelve cargar(); para cambiar datos usa las funciones de abajo.
SEGUNDOS_COPIA = 5
_copia: dict | None = None
_copia_hora = 0.0


def _olvidar_copia() -> None:
    global _copia
    _copia = None


def cargar() -> dict:
    """Todo el feedback, con la misma forma que el JSON de la versión anterior."""
    global _copia, _copia_hora
    if _copia is not None and time.monotonic() - _copia_hora < SEGUNDOS_COPIA:
        return _copia
    with motor().connect() as con:
        def lista(tabla: Table) -> list[dict]:
            return [f.datos for f in con.execute(select(tabla.c.datos).order_by(tabla.c.creado))]

        planes = {f.correo: f.datos for f in con.execute(select(T_PLANES.c.correo, T_PLANES.c.datos))}
        datos = {"feedback": lista(T_FEEDBACK), "solicitudes": lista(T_SOLICITUDES), "planes": planes,
                 "proyectos": lista(T_PROYECTOS), "solicitudes_hr": lista(T_SOLICITUDES_HR),
                 "directorio": lista(T_DIRECTORIO)}
    _copia, _copia_hora = datos, time.monotonic()
    return datos


def leer_plan(correo: str) -> dict:
    return cargar()["planes"].get(correo, {})


class _escribir:
    """Abre una transacción y, al terminar, descarta la copia en memoria para que se vea el cambio."""
    def __enter__(self) -> Connection:
        self._tx = motor().begin()
        return self._tx.__enter__()

    def __exit__(self, *error):
        try:
            return self._tx.__exit__(*error)
        finally:
            _olvidar_copia()


# ---------------------------------------------------------------------------
# Feedback y solicitudes
# ---------------------------------------------------------------------------
def agregar_feedback(registro: dict) -> str:
    """Guarda un feedback nuevo. Si responde a una solicitud, la marca como completada."""
    registro = {"id": _nuevo_id(), "fecha": ahora(), **registro}
    with _escribir() as con:
        _insertar(con, T_FEEDBACK, registro)
        if registro.get("solicitud_id"):
            _modificar(con, T_SOLICITUDES, "id", registro["solicitud_id"],
                       {"estado": "completada", "feedback_id": registro["id"]})
    return registro["id"]


def agregar_solicitudes(de: str, para: list[str], tipo: str, mensaje: str, trimestre: str | None) -> int:
    """Crea una solicitud de feedback por cada persona elegida."""
    with _escribir() as con:
        for correo in para:
            _insertar(con, T_SOLICITUDES, {
                "id": _nuevo_id(), "de": de, "para": correo, "tipo": tipo, "trimestre": trimestre,
                "mensaje": mensaje.strip(), "fecha": ahora(), "estado": "pendiente", "feedback_id": None,
            })
    return len(para)


def cancelar_solicitud(sol_id: str) -> None:
    with _escribir() as con:
        con.execute(delete(T_SOLICITUDES).where(T_SOLICITUDES.c.id == sol_id))


# ---------------------------------------------------------------------------
# Individual Career Path
# ---------------------------------------------------------------------------
def guardar_plan(correo: str, plan: dict) -> None:
    """Guarda (o reemplaza) el Individual Career Path de una persona."""
    plan = {**plan, "actualizado": ahora()}
    with _escribir() as con:
        con.execute(delete(T_PLANES).where(T_PLANES.c.correo == correo))
        _insertar(con, T_PLANES, plan, correo=correo)


# ---------------------------------------------------------------------------
# Proyectos (los registra cada líder)
# ---------------------------------------------------------------------------
def guardar_proyecto(proyecto: dict) -> str:
    """Crea el proyecto o, si ya trae id, lo reemplaza."""
    proyecto = {**proyecto, "actualizado": ahora()}
    with _escribir() as con:
        if proyecto.get("id"):
            _modificar(con, T_PROYECTOS, "id", proyecto["id"], proyecto)
        else:
            proyecto["id"] = _nuevo_id()
            _insertar(con, T_PROYECTOS, proyecto)
    return proyecto["id"]


def borrar_proyecto(proyecto_id: str) -> None:
    with _escribir() as con:
        con.execute(delete(T_PROYECTOS).where(T_PROYECTOS.c.id == proyecto_id))


# ---------------------------------------------------------------------------
# Buzón de HR (solicitudes desde el Career path)
# ---------------------------------------------------------------------------
def agregar_solicitud_hr(de: str, participar: str, lograr: str, con_quien: list[str], mensaje: str) -> None:
    with _escribir() as con:
        _insertar(con, T_SOLICITUDES_HR, {
            "id": _nuevo_id(), "de": de, "fecha": ahora(), "participar": participar.strip(),
            "lograr": lograr.strip(), "con_quien": con_quien, "mensaje": mensaje.strip(),
            "estado": "Pending", "nota_hr": "", "actualizado": ahora(),
        })


def actualizar_solicitud_hr(sol_id: str, estado: str, nota: str) -> None:
    with _escribir() as con:
        _modificar(con, T_SOLICITUDES_HR, "id", sol_id,
                   {"estado": estado, "nota_hr": nota.strip(), "actualizado": ahora()})


# ---------------------------------------------------------------------------
# Personas que han entrado (para que aparezcan en el directorio aunque no estén en config.json)
# ---------------------------------------------------------------------------
def registrar_persona(correo: str, nombre: str, foto: str = "") -> None:
    with _escribir() as con:
        existe = con.execute(select(T_PERSONAS.c.correo).where(T_PERSONAS.c.correo == correo)).first()
        if existe:
            cambios = {"ultimo_acceso": ahora(), "foto": foto}
            if nombre:
                cambios["nombre"] = nombre
            con.execute(update(T_PERSONAS).where(T_PERSONAS.c.correo == correo).values(**cambios))
        else:
            con.execute(insert(T_PERSONAS).values(correo=correo, nombre=nombre or "", foto=foto,
                                                  primer_acceso=ahora(), ultimo_acceso=ahora()))


def cuentas() -> dict[str, dict]:
    """{correo: {"nombre", "foto"}} de todas las personas que han entrado alguna vez."""
    with motor().connect() as con:
        return {f.correo: {"nombre": f.nombre, "foto": f.foto or ""}
                for f in con.execute(select(T_PERSONAS.c.correo, T_PERSONAS.c.nombre, T_PERSONAS.c.foto))}


def personas() -> dict[str, str]:
    """{correo: nombre} de todas las personas que han entrado alguna vez."""
    return {correo: c["nombre"] for correo, c in cuentas().items()}


# ---------------------------------------------------------------------------
# Directorio: puesto, rol y accesos que asigna HR (se suman a config.json; si hay diferencia, gana esto)
# ---------------------------------------------------------------------------
def _clave_directorio(correo: str, demo: bool) -> str:
    return f"demo:{correo}" if demo else correo


def _poner_en_directorio(con: Connection, registro: dict) -> None:
    clave = _clave_directorio(registro["correo"], bool(registro.get("demo")))
    con.execute(delete(T_DIRECTORIO).where(T_DIRECTORIO.c.clave == clave))
    _insertar(con, T_DIRECTORIO, registro, clave=clave)


def directorio() -> dict[str, dict]:
    """{correo: registro}. Lo guardado en modo demo solo cuenta mientras el modo demo esté prendido."""
    registros = cargar()["directorio"]
    reales = {r["correo"]: r for r in registros if not r.get("demo")}
    if not modo_demo():
        return reales
    return {**reales, **{r["correo"]: r for r in registros if r.get("demo")}}


def guardar_en_directorio(persona: dict, por: str) -> None:
    """Agrega a una persona o reemplaza sus datos. "por" es el correo de quien hizo el cambio."""
    with _escribir() as con:
        _poner_en_directorio(con, {**persona, "demo": modo_demo(), "actualizado": ahora(), "actualizado_por": por})


def quitar_del_directorio(correo: str) -> None:
    with _escribir() as con:
        con.execute(delete(T_DIRECTORIO).where(T_DIRECTORIO.c.clave == _clave_directorio(correo, modo_demo())))


# ---------------------------------------------------------------------------
# Cargar, reiniciar, vaciar y exportar
# ---------------------------------------------------------------------------
def _vaciar(con: Connection) -> None:
    """Borra el feedback y demás datos. El directorio real se queda (son los accesos); el del demo se borra."""
    for tabla in TABLAS_DATOS:
        con.execute(delete(tabla))
    con.execute(delete(T_DIRECTORIO).where(T_DIRECTORIO.c.clave.startswith("demo:")))


def _importar(con: Connection, datos: dict) -> None:
    """Mete a la base un diccionario con la forma del JSON anterior."""
    for registro in datos.get("feedback", []):
        _insertar(con, T_FEEDBACK, registro)
    for registro in datos.get("solicitudes", []):
        _insertar(con, T_SOLICITUDES, registro)
    for correo, plan in datos.get("planes", {}).items():
        _insertar(con, T_PLANES, plan, correo=correo)
    for registro in datos.get("proyectos", []):
        _insertar(con, T_PROYECTOS, registro)
    for registro in datos.get("solicitudes_hr", []):
        _insertar(con, T_SOLICITUDES_HR, registro)
    for registro in datos.get("directorio", []):
        _poner_en_directorio(con, registro)


def _leer_json(ruta: Path) -> dict:
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def _sembrar_si_hace_falta(m: Engine) -> None:
    """Solo en modo demo y solo la primera vez: llena la base con datos de ejemplo.
    Si después vacías la base, no se vuelve a llenar sola."""
    with m.begin() as con:
        if con.execute(select(T_META.c.valor).where(T_META.c.clave == "inicializada")).first():
            return
        con.execute(insert(T_META).values(clave="inicializada", valor=ahora()))
        hay_datos = any(con.execute(select(t.c.creado).limit(1)).first() for t in TABLAS_DATOS)
        if modo_demo() and not hay_datos:
            # Primero tus pruebas de la versión anterior (datos/feedback.json); si no, la semilla
            _importar(con, _leer_json(ARCHIVO_JSON_VIEJO) or _leer_json(SEMILLA))


def reiniciar_demo() -> None:
    """Borra todo el feedback y vuelve a poner el de ejemplo (solo se ofrece en modo demo)."""
    with _escribir() as con:
        _vaciar(con)
        _importar(con, _leer_json(SEMILLA))


def vaciar() -> None:
    """Borra todo el feedback, solicitudes, planes, proyectos y buzón de HR (no el directorio). No se puede deshacer."""
    with _escribir() as con:
        _vaciar(con)


def exportar() -> dict:
    """Todo en un diccionario (para respaldos): el mismo formato que se puede volver a importar."""
    return {**cargar(), "personas": personas(), "exportado": ahora()}


def importar(datos: dict) -> None:
    """Agrega a la base lo que venga en un respaldo hecho con exportar()."""
    with _escribir() as con:
        _importar(con, datos)
