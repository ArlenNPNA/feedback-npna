"""Inicio: bienvenida, ¿qué tipo de feedback quieres dar?, lo que te han pedido y tu resumen."""
from html import escape

import streamlit as st

import comun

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
        n_calif = sum(1 for f in anecdotas for it in f.get("items", []) if it.get("calificacion"))
        k1, k2 = st.columns(2, gap="small")
        with k1, st.container(key="kpi_rating"):
            comun.html(f'<div class="v">{f"{general:.1f}" if general else "–"}</div>')
            with st.container(horizontal=True, vertical_alignment="center", gap="small", key="kpi_etiqueta"):
                comun.html('<div class="k" style="margin:0">Your overall rating (1–5)</div>')
                with st.popover("", icon=":material/help:", type="tertiary", key="ayuda_rating",
                                help="What is this number?"):
                    st.markdown("**What is your overall rating?**")
                    st.markdown(
                        "It's the **average of every 1–5 rating you've received** in anecdotes, "
                        "across all competencies and all time"
                        + (f" (**{n_calif} rating{'s' if n_calif != 1 else ''}** from "
                           f"**{len(anecdotas)} anecdote{'s' if len(anecdotas) != 1 else ''}**)."
                           if n_calif else ". You don't have ratings yet."))
                    st.markdown("Each rating compares you with what's expected **for your role and level**. "
                                "**3 means you meet it**; above 3, you're going beyond it.")
                    st.markdown(comun.texto_escala())
                    st.caption("Recognitions and quarterly check-ins don't have a rating, so they don't count here.")
        with k2, st.container(key="kpi_rec"):
            comun.html(f'<div class="v">{len(comun.recibido(yo, "recognition"))}</div>'
                       '<div class="k">Recognitions received</div>')

st.write("")

comun.html('<p class="fb-titulo" style="margin:6px 0 14px">Types of feedback</p>')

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
    cuenta = (f'<span class="fb-chip pend">{len(pendientes)} pending</span>' if pendientes
              else '<span class="fb-chip ok">All done</span>')
    comun.html(f'<p class="fb-titulo chico" style="display:flex;align-items:center;gap:10px">'
               f'Requests for you {cuenta}</p>')
    if not pendientes:
        st.caption("When someone asks you for feedback, it will show up here.")
    for s in pendientes:
        with st.container(key=f"solicitud_{s['id']}"):
            a, b = st.columns([4, 1], vertical_alignment="center")
            with a:
                detalle = comun.TIPOS[s["tipo"]]["nombre"] + (f" · {s['trimestre']}" if s.get("trimestre") else "")
                msg = f'<div class="msg">“{escape(s["mensaje"])}”</div>' if s["mensaje"] else ""
                comun.html(f'<div class="fb-sol"><div class="tipo">{escape(detalle)}</div>'
                           f'<div class="de"><b>{escape(comun.nombre(s["de"]))}</b> · '
                           f'{comun.fecha_bonita(s["fecha"])}</div>{msg}</div>')
            with b:
                if st.button("Respond", key=f"resp_{s['id']}", width="stretch"):
                    comun.ir_a_dar_feedback(s["tipo"], para=s["de"], solicitud=s)
    st.write("")
    st.page_link(comun.PAGINAS["pedir"], label="Ask someone for feedback", icon=":material/send:")
