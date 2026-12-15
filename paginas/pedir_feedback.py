"""Solicitudes: pedir feedback a otras personas y responder lo que te piden."""
from html import escape

import streamlit as st

import almacen
import comun

comun.barra_superior("pedir")
ss = st.session_state
yo = ss.correo
ss.setdefault("nonce_sol", 0)
n = ss.nonce_sol

comun.aviso_exito()
comun.html('<p class="fb-h1">Requests</p>'
           '<p class="fb-sub">Ask colleagues for feedback, and answer the requests people send you.</p>')

izq, der = st.columns([1.15, 1], gap="medium")

# --- Pedir feedback --------------------------------------------------------
with izq, st.container(key="tarjeta_pedir"):
    comun.html('<p class="fb-titulo chico">Send request</p>')
    personas = st.multiselect("People", comun.colegas(yo), key=f"sol_personas_{n}",
                              placeholder="Choose one or more people", format_func=comun.etiqueta_persona)
    # Las solicitudes son siempre de anécdota (Recognition es espontáneo; el quarterly no se pide aquí).
    tipo, trimestre = "anecdote", None
    mensaje = st.text_area("Message (optional)", key=f"sol_msg_{n}", height=90,
                           placeholder="E.g. I'd love your view on how I led the client kickoff last week.")
    if st.button("Send request", icon=":material/send:", width="stretch", type="primary"):
        if not personas:
            st.warning("Choose at least one person.", icon=":material/person_search:")
        else:
            total = almacen.agregar_solicitudes(yo, personas, tipo, mensaje, trimestre)
            ss.mensaje_ok = f"Request sent to {total} {'people' if total > 1 else 'person'}."
            ss.nonce_sol += 1
            st.rerun()

# --- Lo que te piden a ti -----------------------------------------------------
with der, st.container(key="tarjeta_para_mi"):
    pendientes = comun.solicitudes_para(yo)
    cuenta = (f'<span class="fb-chip pend">{len(pendientes)} pending</span>' if pendientes
              else '<span class="fb-chip ok">All done</span>')
    comun.html(f'<p class="fb-titulo chico" style="display:flex;align-items:center;gap:10px">'
               f'Requests for you {cuenta}</p>')
    if not pendientes:
        st.caption("You're all caught up.")
    for s in pendientes:
        with st.container(key=f"solicitud_{s['id']}"):
            a, b = st.columns([2, 1.1], vertical_alignment="center")
            detalle = comun.TIPOS[s["tipo"]]["nombre"] + (f" · {s['trimestre']}" if s.get("trimestre") else "")
            msg = f'<div class="msg">“{escape(s["mensaje"])}”</div>' if s["mensaje"] else ""
            with a:
                comun.html(f'<div class="fb-sol"><div class="tipo">{escape(detalle)}</div>'
                           f'<div class="de"><b>{escape(comun.nombre(s["de"]))}</b> · '
                           f'{comun.fecha_bonita(s["fecha"])}</div>{msg}</div>')
            if b.button("Respond", key=f"resp_{s['id']}", width="stretch"):
                comun.ir_a_dar_feedback(s["tipo"], para=s["de"], solicitud=s)

# --- Lo que tú has pedido ----------------------------------------------------
st.write("")
with st.container(key="tarjeta_enviadas"):
    mias = sorted([s for s in almacen.cargar()["solicitudes"]
                   if s["de"] == yo and s["tipo"] in comun.TIPOS_SOLICITUD],
                  key=lambda s: s["fecha"], reverse=True)
    comun.html(f'<p class="fb-titulo chico" style="display:flex;align-items:center;gap:10px">Requests you sent '
               f'<span class="fb-chip">{len(mias)}</span></p>')
    if not mias:
        st.caption("Requests you send will show up here with their status.")
    for s in mias:
        listo = s["estado"] == "completada"
        with st.container(key=f"solicitud_env_{s['id']}"):
            a, b, c = st.columns([2.6, 1, 0.8], vertical_alignment="center")
            detalle = comun.TIPOS[s["tipo"]]["nombre"] + (f" · {s['trimestre']}" if s.get("trimestre") else "")
            msg = f'<div class="msg">“{escape(s["mensaje"])}”</div>' if s.get("mensaje") else ""
            with a:
                comun.html(f'<div class="fb-sol"><div class="tipo">{escape(detalle)}</div>'
                           f'<div class="de">To <b>{escape(comun.nombre(s["para"]))}</b> · '
                           f'{comun.fecha_bonita(s["fecha"])}</div>{msg}</div>')
            b.markdown(f'<span class="fb-chip {"ok" if listo else "pend"}">{"Completed" if listo else "Pending"}</span>',
                       unsafe_allow_html=True)
            if not listo and c.button("Cancel", key=f"can_{s['id']}", type="secondary"):
                almacen.cancelar_solicitud(s["id"])
                st.rerun()
