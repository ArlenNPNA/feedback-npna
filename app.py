"""
Feedback NPNA
=============

Plataforma de feedback de NPNA. Se entra con la cuenta de Google de NPNA
(solo @npna.com) y todo se guarda en una base de datos (ver almacen.py).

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

import almacen
import comun
import estilo_npna as npna

st.set_page_config(page_title="NPNA · Feedback", page_icon="assets/npna_n.png", layout="wide")
comun.aplicar_estilo()

CONTRASENA_DEMO = "npna-demo"


# ---------------------------------------------------------------------------
# Login con Google (solo cuentas @npna.com)
# ---------------------------------------------------------------------------
def _hero() -> None:
    with st.container(key="barra"):
        comun.html(f'<div class="fb-marca">{npna.logo_npna(30)}<span class="sep"></span>'
                   f'<span class="t">Feedback</span></div>')
    st.write("")


def _texto_hero() -> None:
    comun.html('<p class="fb-hero-eyebrow">NPNA Feedback</p>'
               '<p class="fb-hero-t">Recognize, share<br>and grow together.</p>'
               '<div class="fb-franjas"></div>'
               '<p class="fb-hero-p">Give recognition in a minute, share anecdotes rated against each role, '
               'complete quarterly check-ins and see how you are growing.</p>')


def pantalla_google() -> None:
    """Pantalla de entrada: botón de Google, o el aviso si entraron con una cuenta que no es de NPNA."""
    _hero()
    izq, der = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with izq:
        _texto_hero()
    with der, st.container(key="tarjeta_acceso"):
        comun.html(f'<p class="fb-titulo">Sign in</p>'
                   f'<p class="fb-sub">Use your NPNA Google account (@{comun.DOMINIO}).</p>')
        if st.user.is_logged_in:
            st.error(f"Only @{comun.DOMINIO} accounts can use this app. "
                     f"You signed in as {st.user.get('email', 'another account')}.")
            st.button("Use another account", on_click=st.logout, width="stretch")
        else:
            st.button("Sign in with Google", icon=":material/login:", type="primary", width="stretch",
                      on_click=st.login, args=("google",))


def sesion_google() -> None:
    """Deja en la sesión el correo de quien entró con Google, o muestra la pantalla de entrada."""
    correo = comun.correo_npna(st.user.to_dict()) if st.user.is_logged_in else None
    if not correo:
        pantalla_google()
        comun.pie()
        st.stop()
    ss = st.session_state
    if ss.get("correo_real") != correo:
        ss.clear()
        ss.correo_real = ss.correo = correo
        almacen.registrar_persona(correo, str(st.user.get("name") or ""), comun.foto_segura(st.user.get("picture")))
        comun.actualizar_directorio()   # para que su foto se vea desde la primera pantalla
    if not almacen.modo_demo():
        ss.correo = correo   # fuera del demo nadie puede actuar como otra persona


def sin_login() -> None:
    _hero()
    st.error("Sign-in isn't set up yet. Add the [auth] section to the app's secrets (see README).")
    st.stop()


# ---------------------------------------------------------------------------
# Solo para probar en tu compu (MODO_DEMO sin [auth]): correo + contraseña de demo
# ---------------------------------------------------------------------------
def contrasena_esperada() -> tuple[str, bool]:
    """Usa APP_PASSWORD de los Secrets si existe; si no, la contraseña de demo."""
    secreto = almacen.ajuste("APP_PASSWORD")
    return (str(secreto), False) if secreto else (CONTRASENA_DEMO, True)


def pantalla_acceso_demo() -> None:
    _hero()
    izq, der = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with izq:
        _texto_hero()
    with der, st.container(key="tarjeta_acceso"):
        esperada, es_demo = contrasena_esperada()
        comun.html('<p class="fb-titulo">Sign in</p><p class="fb-sub">Demo sign-in (Google sign-in is off).</p>')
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
                st.session_state.correo_real = st.session_state.correo = correo
                st.rerun()
        if es_demo:
            comun.aviso(f"Demo with fictional people: <b>arlen.martinez@{comun.DOMINIO}</b> "
                        f"and password <b>{CONTRASENA_DEMO}</b>.")


# ---------------------------------------------------------------------------
# ¿Quién entra?
#   - Si hay [auth] en los Secrets: solo con Google y solo cuentas @npna.com.
#   - Si no, y MODO_DEMO está prendido: correo + contraseña de demo (para probar en tu compu).
#   - Si no hay ninguna de las dos: nadie entra.
# ---------------------------------------------------------------------------
comun.actualizar_directorio()
if comun.login_google_activo():
    sesion_google()
elif almacen.modo_demo():
    if "correo" not in st.session_state:
        pantalla_acceso_demo()
        comun.pie()
        st.stop()
else:
    sin_login()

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
