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
    comun.html('<div class="fb-etiqueta">Ask for feedback</div>'
               '<p class="fb-titulo chico">Who would you like to hear from?</p>')
    personas = st.multiselect("People", comun.colegas(yo), key=f"sol_personas_{n}",
                              placeholder="Choose one or more people", format_func=comun.etiqueta_persona)
    # Solo Anecdote y Quarterly se piden; Recognition es espontáneo y no lleva solicitud.
    tipos = {comun.TIPOS[clave]["nombre"]: clave for clave in comun.TIPOS_SOLICITUD}
    ss.setdefault(f"sol_tipo_{n}", comun.TIPOS["anecdote"]["nombre"])
    tipo_nombre = st.segmented_control("Type of feedback", list(tipos), key=f"sol_tipo_{n}")
    tipo = tipos.get(tipo_nombre or "", "anecdote")
    st.caption(comun.TIPOS[tipo]["cuando"])
    trimestre = None
    if tipo == "quarterly":
        trimestres = comun.trimestres_disponibles()
        ss.setdefault(f"sol_tri_{n}", comun.trimestre_actual())
        trimestre = st.selectbox("Quarter", trimestres, key=f"sol_tri_{n}")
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
    comun.html('<div class="fb-etiqueta">Requests for you</div>'
               f'<p class="fb-titulo chico">{len(pendientes) or "No"} pending</p>')
    if not pendientes:
        st.caption("You're all caught up.")
    for s in pendientes:
        a, b = st.columns([2, 1.1], vertical_alignment="center")
        detalle = comun.TIPOS[s["tipo"]]["nombre"] + (f" · {s['trimestre']}" if s.get("trimestre") else "")
        msg = f'<div style="font-size:14px;margin-top:2px">“{escape(s["mensaje"])}”</div>' if s["mensaje"] else ""
        a.markdown(f'<div style="padding:6px 0"><b>{escape(comun.nombre(s["de"]))}</b> '
                   f'<span class="fb-chip">{detalle}</span>'
                   f'<div style="font-size:13px;color:#595959">{comun.fecha_bonita(s["fecha"])}</div>{msg}</div>',
                   unsafe_allow_html=True)
        if b.button("Respond", key=f"resp_{s['id']}", width="stretch"):
            comun.ir_a_dar_feedback(s["tipo"], para=s["de"], solicitud=s)

# --- Lo que tú has pedido ----------------------------------------------------
st.write("")
with st.container(key="tarjeta_enviadas"):
    mias = sorted([s for s in almacen.cargar()["solicitudes"]
                   if s["de"] == yo and s["tipo"] in comun.TIPOS_SOLICITUD],
                  key=lambda s: s["fecha"], reverse=True)
    comun.html('<div class="fb-etiqueta">Requests you sent</div>'
               f'<p class="fb-titulo chico">{len(mias)} request{"s" if len(mias) != 1 else ""}</p>')
    if not mias:
        st.caption("Requests you send will show up here with their status.")
    for s in mias:
        a, b, c = st.columns([2.6, 1, 0.8], vertical_alignment="center")
        detalle = comun.TIPOS[s["tipo"]]["nombre"] + (f" · {s['trimestre']}" if s.get("trimestre") else "")
        a.markdown(f'<b>{escape(comun.nombre(s["para"]))}</b> <span class="fb-chip">{detalle}</span> '
                   f'<span style="font-size:13px;color:#595959">&nbsp;{comun.fecha_bonita(s["fecha"])}</span>',
                   unsafe_allow_html=True)
        listo = s["estado"] == "completada"
        b.markdown(f'<span class="fb-chip {"ok" if listo else "pend"}">{"Completed" if listo else "Pending"}</span>',
                   unsafe_allow_html=True)
        if not listo and c.button("Cancel", key=f"can_{s['id']}", type="secondary"):
            almacen.cancelar_solicitud(s["id"])
            st.rerun()
