"""
Feedback NPNA · Borrador (demo)
===============================

Prototipo para mostrar cómo funcionaría la plataforma de feedback antes de
mandarla a hacer. Todo el contenido es ficticio.

Correr en local (desde esta carpeta):
    streamlit run app.py

Páginas (carpeta paginas/):
    inicio.py          Bienvenida + "¿Qué tipo de feedback quieres dar?"
    dar_feedback.py    Recognition / Anecdote / Quarterly
    pedir_feedback.py  Pedir feedback y responder lo que te piden
    mis_resultados.py  Promedios 1-5 por competencia y detalle por feedback
    carrera.py         Individual Career Path (plan de carrera con el Progression Framework) + buzón a HR
    proyectos.py       Los líderes registran sus proyectos (logo, fechas, equipo)
    hr.py              Solo HR: buzón con estatus y progreso de cada persona

Para cambiar competencias, escala, preguntas o el directorio: config.json
Para cambiar colores y tipografía: estilo_npna.py (el mismo del quiz de diseño)
"""
import hmac

import streamlit as st

import comun
import estilo_npna as npna

st.set_page_config(page_title="NPNA · Feedback", page_icon="assets/npna_n.png", layout="wide")
comun.aplicar_estilo()

CONTRASENA_DEMO = "npna-demo"


def contrasena_esperada() -> tuple[str, bool]:
    """Usa APP_PASSWORD de los Secrets si existe; si no, la contraseña de demo."""
    try:
        secreto = st.secrets.get("APP_PASSWORD")
    except Exception:
        secreto = None
    return (str(secreto), False) if secreto else (CONTRASENA_DEMO, True)


def pantalla_acceso() -> None:
    with st.container(key="barra"):
        comun.html(f'<div class="fb-marca">{npna.logo_npna(30)}<span class="sep"></span>'
                   f'<span class="t">Feedback</span></div>')
    st.write("")
    izq, der = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with izq:
        comun.html('<p class="fb-hero-eyebrow">NPNA Feedback</p>'
                   '<p class="fb-hero-t">Recognize, share<br>and grow together.</p>'
                   '<div class="fb-franjas"></div>'
                   '<p class="fb-hero-p">Give recognition in a minute, share anecdotes rated against each role, '
                   'complete quarterly check-ins and see how you are growing.</p>')
    with der, st.container(key="tarjeta_acceso"):
        esperada, es_demo = contrasena_esperada()
        comun.html('<p class="fb-titulo">Sign in</p><p class="fb-sub">Use your NPNA work email.</p>')
        with st.form("acceso", border=False):
            correo = st.text_input("Work email", placeholder=f"name@{comun.DOMINIO}")
            contrasena = st.text_input("Password", type="password")
            entrar = st.form_submit_button("Sign in", width="stretch")
        if entrar:
            correo = correo.strip().lower()
            if comun.DOMINIO and not correo.endswith("@" + comun.DOMINIO):
                st.error(f"Use your @{comun.DOMINIO} email.")
            elif correo not in comun.EMPLEADOS:
                st.error("We couldn't find that email in the directory.")
            elif not hmac.compare_digest(contrasena.encode(), esperada.encode()):
                st.error("Wrong password.")
            else:
                st.session_state.correo = correo
                st.rerun()
        if es_demo:
            comun.aviso(f"Demo with fictional people: <b>arlen.martinez@{comun.DOMINIO}</b> "
                        f"and password <b>{CONTRASENA_DEMO}</b>.")


if "correo" not in st.session_state:
    pantalla_acceso()
    comun.pie()
    st.stop()

pagina = st.navigation(
    [
        st.Page(comun.PAGINAS["inicio"], title="Home", default=True),
        st.Page(comun.PAGINAS["dar"], title="Give feedback"),
        st.Page(comun.PAGINAS["pedir"], title="Requests"),
        st.Page(comun.PAGINAS["resultados"], title="My results"),
        st.Page(comun.PAGINAS["carrera"], title="Career path"),
        st.Page(comun.PAGINAS["proyectos"], title="Projects"),
        st.Page(comun.PAGINAS["hr"], title="HR"),
    ],
    position="hidden",   # usamos nuestra propia barra de navegación (comun.barra_superior)
)
pagina.run()
comun.pie()
