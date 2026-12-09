"""Dar feedback: Recognition, Anecdote o Quarterly (como en el diseño del artifact)."""
from html import escape

import streamlit as st

import almacen
import comun

comun.barra_superior("dar")
ss = st.session_state
yo = ss.correo
ss.setdefault("nonce", 0)            # cambia después de enviar para limpiar los campos
n = ss.nonce
NOMBRE_A_TIPO = {t["nombre"]: clave for clave, t in comun.TIPOS.items()}

comun.aviso_exito()

# --- Encabezado: título + "Feedback for" ----------------------------------
izq, der = st.columns([2.2, 1], vertical_alignment="bottom")
with izq:
    comun.html('<p class="fb-h1">Give feedback</p>'
               '<p class="fb-sub">Recognize a moment, share an anecdote, or complete the quarterly check-in.</p>')
with der:
    opciones = comun.colegas(yo)
    if ss.get("fb_para") not in opciones:
        ss.pop("fb_para", None)
    ss.setdefault("fb_para", None)
    para = st.selectbox("Feedback for", opciones, key="fb_para",
                        placeholder="Choose a person", format_func=comun.etiqueta_persona)

ss.setdefault("fb_tipo", comun.TIPOS["recognition"]["nombre"])
tipo_nombre = st.segmented_control("Type of feedback", list(NOMBRE_A_TIPO), key="fb_tipo",
                                   label_visibility="collapsed")
tipo = NOMBRE_A_TIPO.get(tipo_nombre or "", "recognition")

# ¿Está respondiendo a una solicitud?
solicitud = None
if ss.get("solicitud_activa"):
    solicitud = next((s for s in comun.solicitudes_para(yo) if s["id"] == ss.solicitud_activa), None)
    if solicitud and (solicitud["de"] != para or solicitud["tipo"] != tipo):
        solicitud = None          # cambió de persona o de tipo: ya no es la respuesta a la solicitud
if solicitud:
    texto = f' Their note: “{escape(solicitud["mensaje"])}”' if solicitud["mensaje"] else ""
    comun.aviso(f'You are answering <b>{escape(comun.nombre(solicitud["de"]))}</b>\'s request.{texto}')


def guardar(registro: dict, mensaje: str) -> None:
    almacen.agregar_feedback({"tipo": tipo, "de": yo, "para": para,
                              "solicitud_id": solicitud["id"] if solicitud else None, **registro})
    ss.mensaje_ok = mensaje
    ss.nonce += 1
    ss.solicitud_activa = None
    st.rerun()


def falta_persona() -> bool:
    if not para:
        st.warning("Choose who the feedback is for (top right).", icon=":material/person_search:")
        return True
    return False


t = comun.TIPOS[tipo]
numero = list(comun.TIPOS).index(tipo) + 1

with st.container(key=f"tarjeta_{tipo}"):
    # =====================================================================
    # 1 · RECOGNITION — una competencia + por qué
    # =====================================================================
    if tipo == "recognition":
        comun.html(f'<div class="fb-etiqueta">{numero} · {t["nombre"]}</div>'
                   f'<p class="fb-titulo">{t["titulo"]}</p><p class="fb-sub">{t["corto"]}</p>')
        comp = st.pills("Competency", comun.COMPETENCIAS, selection_mode="single", key=f"rec_comp_{n}")
        if comp:
            st.caption(comun.DESCRIPCION[comp])
        texto = st.text_area("Why would you like to recognize this person?", key=f"rec_txt_{n}", height=130,
                             placeholder="What did this person do that you'd like to recognize, "
                                         "and how did it make a difference?")
        _, b = st.columns([3, 1])
        if b.button("Send recognition", width="stretch", key="enviar_rec", type="primary"):
            if not falta_persona():
                if not comp or not texto.strip():
                    st.warning("Pick a competency and tell them why.", icon=":material/edit_note:")
                else:
                    guardar({"competencia": comp, "texto": texto.strip()},
                            f"Recognition sent to {comun.primer_nombre(para)}.")

    # =====================================================================
    # 2 · ANECDOTE — varias competencias, cada una con calificación 1-5
    # =====================================================================
    elif tipo == "anecdote":
        comun.html(f'<div class="fb-etiqueta">{numero} · {t["nombre"]}</div>'
                   f'<p class="fb-titulo">{t["titulo"]}</p>'
                   '<p class="fb-sub">Select the competencies you want to cover. Each one opens its own card. '
                   "Rate it against the person's role profile in the Progression Framework.</p>")
        elegidas = st.pills("Competencies", comun.COMPETENCIAS, selection_mode="multi", key=f"anec_comp_{n}")
        if elegidas:
            st.caption(f"{len(elegidas)} selected")
        elegidas = [c for c in comun.COMPETENCIAS if c in (elegidas or [])]   # mismo orden siempre
        for i, comp in enumerate(elegidas):
            k = comun.COMPETENCIAS.index(comp)
            with st.container(key=f"comp_{k}"):
                with st.container(key=f"compcab_{k}"):
                    a, b = st.columns([2.2, 1], vertical_alignment="center")
                    a.markdown(f'<p class="fb-comp-t">{comp}</p><p class="fb-comp-d">{comun.DESCRIPCION[comp]}</p>',
                               unsafe_allow_html=True)
                    b.selectbox("Rating vs. role expectations", list(comun.ESCALA), index=None,
                                key=f"anec_cal_{k}_{n}", placeholder="Select a rating",
                                format_func=lambda x: f"{x} · {comun.ESCALA[x]}")
                with st.container(key=f"compcuerpo_{k}"):
                    a, b = st.columns(2, gap="medium")
                    with a, st.container(key=f"bien_{k}"):
                        st.text_area("What is this person doing well?", key=f"anec_bien_{k}_{n}", height=120,
                                     placeholder="Share a specific situation, what they did and the impact it had.")
                    with b, st.container(key=f"mejorar_{k}"):
                        st.text_area("What are this person's areas for improvement?", key=f"anec_mej_{k}_{n}",
                                     height=120, placeholder="What should they change or strengthen, and how? "
                                                             "Be specific and constructive.")
        st.write("")
        _, b = st.columns([3, 1])
        if b.button("Submit anecdote", width="stretch", key="enviar_anec", type="primary"):
            if not falta_persona():
                items, faltan = [], []
                for comp in elegidas:
                    k = comun.COMPETENCIAS.index(comp)
                    cal = ss.get(f"anec_cal_{k}_{n}")
                    bien = (ss.get(f"anec_bien_{k}_{n}") or "").strip()
                    mej = (ss.get(f"anec_mej_{k}_{n}") or "").strip()
                    if not cal or not (bien or mej):
                        faltan.append(comp)
                    items.append({"competencia": comp, "calificacion": cal, "bien": bien, "mejorar": mej})
                if not elegidas:
                    st.warning("Select at least one competency.", icon=":material/edit_note:")
                elif faltan:
                    st.warning("Add a rating and at least one comment for: " + ", ".join(faltan) + ".",
                               icon=":material/edit_note:")
                else:
                    guardar({"items": items}, f"Anecdote sent to {comun.primer_nombre(para)}.")

    # =====================================================================
    # 3 · QUARTERLY — las mismas 5 preguntas cada trimestre
    # =====================================================================
    else:
        a, b = st.columns([3, 1], vertical_alignment="top")
        with a:
            comun.html(f'<div class="fb-etiqueta">{numero} · {t["nombre"]}</div>'
                       f'<p class="fb-titulo">{t["titulo"]}</p>'
                       '<p class="fb-sub">Same 5 questions every quarter. Reference specific examples, '
                       'deliverables or results.</p>')
        with b:
            trimestres = comun.trimestres_disponibles()
            pref = ss.pop("q_trimestre_pref", None)
            if pref in trimestres:
                ss[f"q_tri_{n}"] = pref                  # viene de una solicitud con trimestre
            ss.setdefault(f"q_tri_{n}", comun.trimestre_actual())
            trimestre = st.selectbox("Quarter", trimestres, key=f"q_tri_{n}")
        respuestas = {}
        for i, preg in enumerate(comun.PREGUNTAS_Q, start=1):
            comun.html(f'<div class="fb-preg"><span class="n">{i}</span>{preg["titulo"]}</div>')
            if preg.get("con_competencia"):
                c1, _ = st.columns([1, 2])
                respuestas[preg["clave"] + "_comp"] = c1.selectbox(
                    "Competency", comun.COMPETENCIAS, index=None, key=f"q_{preg['clave']}_comp_{n}",
                    placeholder="Select a competency", label_visibility="collapsed")
            respuestas[preg["clave"]] = st.text_area(preg["titulo"], key=f"q_{preg['clave']}_{n}", height=100,
                                                     placeholder=preg["ayuda"], label_visibility="collapsed")
        st.divider()
        _, b = st.columns([3, 1])
        if b.button("Submit quarterly", width="stretch", key="enviar_q", type="primary"):
            if not falta_persona():
                vacias = [p["titulo"] for p in comun.PREGUNTAS_Q
                          if not (respuestas[p["clave"]] or "").strip()
                          or (p.get("con_competencia") and not respuestas[p["clave"] + "_comp"])]
                if vacias:
                    st.warning("Please complete: " + ", ".join(vacias) + ".", icon=":material/edit_note:")
                else:
                    guardar({"trimestre": trimestre,
                             "respuestas": {k: (v.strip() if isinstance(v, str) else v) for k, v in respuestas.items()}},
                            f"Quarterly check-in ({trimestre}) sent for {comun.primer_nombre(para)}.")
