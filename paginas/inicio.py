"""Inicio: bienvenida, ¿qué tipo de feedback quieres dar?, lo que te han pedido y tu resumen."""
from html import escape

import streamlit as st

import comun
import estilo_npna as npna

comun.barra_superior("inicio")
yo = st.session_state.correo
comun.aviso_exito()

anecdotas = comun.recibido(yo, "anecdote")
general = comun.promedio_general(anecdotas)

# --- Hero: banda blanca a lo ancho, como la portada de una página web -------
with st.container(key="hero"):
    a, b = st.columns([1.35, 1], gap="large", vertical_alignment="center")
    with a:
        comun.html(f'<p class="fb-hero-eyebrow">Welcome, {escape(comun.primer_nombre(yo))}</p>'
                   '<p class="fb-hero-t">Feedback that helps<br>all of us grow.</p>'
                   '<div class="fb-franjas"></div>'
                   '<p class="fb-hero-p">Recognize a moment, share an anecdote or complete the quarterly '
                   'check-in. It takes a few minutes and makes a real difference.</p>')
    with b:
        npna.kpis([
            (f"{general:.1f}" if general else "–", "Your overall rating (1–5)"),
            (str(len(comun.recibido(yo, "recognition"))), "Recognitions received"),
        ])
        with st.container(horizontal=True, vertical_alignment="center"):
            st.page_link(comun.PAGINAS["resultados"], label="See my results", icon=":material/bar_chart:")
            comun.ayuda_valores("ayuda_inicio")

st.write("")

comun.html('<p class="fb-titulo" style="margin:6px 0 2px">What type of feedback do you want to give?</p>'
           '<p class="fb-sub" style="margin-bottom:14px">Pick one. You can choose the person on the next screen.</p>')

botones = {"recognition": "Give recognition", "anecdote": "Share an anecdote", "quarterly": "Start check-in"}
for i, (col, (clave, tipo)) in enumerate(zip(st.columns(3, gap="medium"), comun.TIPOS.items()), start=1):
    with col, st.container(key=f"tarjeta_tipo_{clave}"):
        comun.html(f'<div class="fb-tipo-n">{i}</div>'
                   f'<p class="fb-tipo-t">{tipo["nombre"]}</p>'
                   f'<p class="fb-tipo-d">{tipo["corto"]}</p>')
        if st.button(botones[clave], key=f"ir_{clave}", width="stretch"):
            comun.ir_a_dar_feedback(clave)

st.write("")

# --- Lo que te han pedido -------------------------------------------------
with st.container(key="tarjeta_pendientes"):
    pendientes = comun.solicitudes_para(yo)
    comun.html('<div class="fb-etiqueta">Requests for you</div>'
               f'<p class="fb-titulo chico">'
               f'{len(pendientes) or "No"} pending request{"s" if len(pendientes) != 1 else ""}</p>')
    if not pendientes:
        st.caption("When someone asks you for feedback, it will show up here.")
    for s in pendientes:
        a, b = st.columns([4, 1], vertical_alignment="center")
        with a:
            detalle = comun.TIPOS[s["tipo"]]["nombre"] + (f" · {s['trimestre']}" if s.get("trimestre") else "")
            msg = f'<div class="m" style="margin-top:2px">“{escape(s["mensaje"])}”</div>' if s["mensaje"] else ""
            comun.html(f'<div style="padding:8px 0"><span class="q" style="font-weight:700">'
                       f'{escape(comun.nombre(s["de"]))}</span> asked for '
                       f'<span class="fb-chip">{detalle}</span>'
                       f'<div class="m" style="font-size:13px;color:#595959">{comun.fecha_bonita(s["fecha"])}</div>{msg}</div>')
        with b:
            if st.button("Respond", key=f"resp_{s['id']}", width="stretch"):
                comun.ir_a_dar_feedback(s["tipo"], para=s["de"], solicitud=s)
    st.page_link(comun.PAGINAS["pedir"], label="Ask someone for feedback", icon=":material/send:")
