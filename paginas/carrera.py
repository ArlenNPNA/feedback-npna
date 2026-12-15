"""Individual Career Path: la persona arma su plan para avanzar.

Las definiciones (roles, niveles, competencias por rol, Growth Test, metas SMART y la guía
de la sesión) vienen de progression.json, tomado de los decks "NPNA Progression Framework"
e "Individual Career Path".
"""
from datetime import date
from html import escape

import pandas as pd
import streamlit as st

import almacen
import comun

comun.barra_superior("carrera")
ss = st.session_state
yo = ss.correo
PF = comun.PROGRESION
ROLES = [r["rol"] for r in PF["roles"]]
ROL = {r["rol"]: r for r in PF["roles"]}
SESION = PF["sesion"]
TIPOS_META = ["Professional", "Personal"]
ESTADOS_META = ["Not started", "In progress", "Done"]
ESTADOS_PLAN = ["Draft", "Ready for my session", "Shared with HR"]
CAMPOS_YO = [("fortalezas", "My strengths", "What do you do especially well? Where do people come to you for help?"),
             ("habilidades", "My skills and competencies", "Tools, knowledge and experience you bring today."),
             ("intereses", "My interests", "Industries, services, types of projects or roles you'd like to explore."),
             ("valores", "My values", "What matters most to you at work and in your career?")]
PREGUNTAS = [("relacion", "How do your skills relate to the NPNA Competencies?"),
             ("oportunidad", "Do you see an opportunity to grow?"),
             ("acciones", "What actions are needed to improve your performance or learning?")]


def rol_sugerido(puesto: str) -> str:
    """Primera sugerencia de rol según el puesto del directorio (la persona lo puede cambiar)."""
    p = puesto.lower()
    for clave, rol in [("intern", "Intern"), ("director", "Director"), ("senior manager", "Sr. Manager"),
                       ("manager", "Manager I"), ("lead", "Manager I"), ("senior", "Sr. Associate I"),
                       ("analyst", "Associate I")]:
        if clave in p:
            return rol
    return "Associate II"


# --- Cargar el plan guardado en los widgets (una vez por sesión) -----------
plan = almacen.leer_plan(yo)
ss.setdefault("icp_nonce", 0)
if ss.get("icp_de") != yo:
    ss.icp_de = yo
    ss.icp_rol = plan.get("rol") or rol_sugerido(comun.puesto(yo))
    ss.icp_lider = plan.get("lider")
    ss.icp_estado = plan.get("estado", ESTADOS_PLAN[0])
    for clave, _, _ in CAMPOS_YO:
        ss[f"icp_{clave}"] = plan.get(clave, "")
    for clave, _ in PREGUNTAS:
        ss[f"icp_{clave}"] = plan.get(clave, "")
    for k, comp in enumerate(comun.COMPETENCIAS):
        ss[f"icp_auto_{k}"] = plan.get("autoevaluacion", {}).get(comp)
    ss.icp_notas = plan.get("notas", "")

comun.aviso_exito()

# --- Encabezado + indicador de avance del plan -------------------------------
izq, der = st.columns([2.2, 1], vertical_alignment="bottom")
with izq:
    comun.html('<p class="fb-h1">Individual Career Path</p>'
               f'<p class="fb-sub">{escape(SESION["objetivo"])}</p>')
avance_slot = der.empty()

with st.expander("How the career path session works"):
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("**Before the session**")
        st.markdown("\n".join(f"- {x}" for x in SESION["preparacion"]))
    with b:
        st.markdown("**Agenda (30 minutes with your leader)**")
        st.markdown("\n".join(f"{i}. {x}" for i, x in enumerate(SESION["agenda"], start=1)))

# =========================================================================
# 1 · DÓNDE ESTÁS — rol actual, siguiente paso y lo que se espera
# =========================================================================
with st.container(key="tarjeta_rol"):
    comun.html('<div class="fb-etiqueta">1 · Where you are</div>'
               '<p class="fb-titulo chico">Your role in the Progression Framework</p>')
    a, b, c = st.columns([1, 1, 1], vertical_alignment="bottom")
    rol = a.selectbox("Current role", ROLES, key="icp_rol")
    lider = b.selectbox("Leader", comun.colegas(yo), key="icp_lider",
                        placeholder="Choose your leader", format_func=comun.etiqueta_persona)
    c.text_input("Name, position", value=f"{comun.nombre(yo)} · {comun.puesto(yo)}", disabled=True)

    i_rol = ROLES.index(rol)
    siguiente = ROLES[i_rol + 1] if i_rol + 1 < len(ROLES) else None
    escalones = "".join(
        f'<span class="{"yo" if r == rol else "meta" if r == siguiente else "hecho" if i < i_rol else ""}">'
        f'{escape(r)}</span>' for i, r in enumerate(ROLES))
    comun.html(f'<div class="fb-escalera">{escalones}</div>')
    st.caption(f"{PF['regla_niveles']} Dark blue is your role; orange is your next step.")

    info = ROL[rol]
    familia = PF["familias"][info["familia"]]
    a, b = st.columns([1.3, 1], gap="large")
    with a:
        st.markdown(f"**Your focus as {rol}**")
        st.markdown(info["foco"])
        for area, conductas in info["areas"].items():
            comun.html(f'<div style="font-weight:700;font-size:14px;margin-top:8px">{escape(area)}</div>'
                       '<ul class="fb-lista">' + "".join(f"<li>{escape(x)}</li>" for x in conductas) + "</ul>")
    with b:
        if siguiente:
            with st.container(border=True):
                st.markdown(f"**Ready for {siguiente} when…**")
                st.markdown(info["listo"])
                if info["medicion"]:
                    st.caption(f"**How it's measured:** {info['medicion']}")
        else:
            st.info("You are at the top of the framework: keep developing the firm's next leaders.",
                    icon=":material/workspace_premium:")
        st.markdown("**The level logic**")
        cols = st.columns(3, gap="small")
        for col, nivel in zip(cols, PF["niveles"]):
            col.markdown(f"**{nivel['nivel']}**  \n" + "  \n".join(f":gray[{v}]" for v in nivel["verbos"]))

# =========================================================================
# 2 · AUTOEVALUACIÓN
# =========================================================================
with st.container(key="tarjeta_yo"):
    comun.html('<div class="fb-etiqueta">2 · Self assessment</div>'
               '<p class="fb-titulo chico">Where your career is today, and where you want to go</p>')
    for fila in (CAMPOS_YO[:2], CAMPOS_YO[2:]):
        cols = st.columns(2, gap="medium")
        for col, (clave, titulo, ayuda) in zip(cols, fila):
            col.text_area(titulo, key=f"icp_{clave}", height=110, placeholder=ayuda)

# =========================================================================
# 3 · COMPETENCIAS — lo que se espera del rol + autoevaluación 1-5
# =========================================================================
recibido = comun.promedios(comun.recibido(yo, "anecdote"))
with st.container(key="tarjeta_competencias"):
    comun.titulo_con_ayuda("3 · Competencies", f"How you see yourself against the {info['familia']} expectations",
                           key="ayuda_icp")
    st.caption("Rate yourself from 1 to 5 against what's expected for your role. Next to it you'll see "
               "the average of the anecdotes you've received, so you can compare both views.")
    for fila in range(0, len(comun.COMPETENCIAS), 2):
        cols = st.columns(2, gap="medium")
        for col, comp in zip(cols, comun.COMPETENCIAS[fila:fila + 2]):
            k = comun.COMPETENCIAS.index(comp)
            titular, *conductas = familia["competencias"][comp]
            with col, st.container(border=True):
                st.markdown(f"**{comp}**")
                st.caption(titular)
                with st.expander(f"What's expected for {info['familia']}"):
                    st.markdown("\n".join(f"- {x}" for x in conductas))
                a, b = st.columns([1.6, 1], vertical_alignment="bottom")
                with a:
                    st.segmented_control("My self-rating", [1, 2, 3, 4, 5], key=f"icp_auto_{k}",
                                         help=comun.texto_escala())
                prom, n = recibido.get(comp, (None, 0))
                b.metric("Feedback average", f"{prom:.1f}" if prom else "–",
                         help=f"Average of {n} rating{'s' if n != 1 else ''} from the anecdotes you received.")
                valor = ss.get(f"icp_auto_{k}")
                if valor:
                    st.caption(f"{valor} · {comun.ESCALA[valor]}")
    st.write("")
    for clave, pregunta in PREGUNTAS:
        st.text_area(pregunta, key=f"icp_{clave}", height=90, placeholder="Write here…")

# =========================================================================
# 4 · METAS SMART
# =========================================================================
anio = date.today().year
with st.container(key="tarjeta_metas"):
    comun.html(f'<div class="fb-etiqueta">4 · SMART goals</div>'
               f'<p class="fb-titulo chico">Your goals for {anio}–{anio + 1}</p>'
               f'<p class="fb-sub">{escape(SESION["smart"])} Add at least 3.</p>')
    st.caption(f"Example: *{SESION['ejemplo_smart']}*")
    metas_guardadas = plan.get("metas") or [
        {"meta": "", "tipo": "Professional", "competencia": None, "habilidad": "", "como": None,
         "fecha": None, "estado": "Not started"},
        {"meta": "", "tipo": "Professional", "competencia": None, "habilidad": "", "como": None,
         "fecha": None, "estado": "Not started"},
        {"meta": "", "tipo": "Personal", "competencia": None, "habilidad": "", "como": None,
         "fecha": None, "estado": "Not started"},
    ]
    df_metas = pd.DataFrame(metas_guardadas, columns=["meta", "tipo", "competencia", "habilidad", "como",
                                                      "fecha", "estado"])
    df_metas["fecha"] = pd.to_datetime(df_metas["fecha"], errors="coerce").dt.date
    metas = st.data_editor(
        df_metas, key=f"icp_metas_{ss.icp_nonce}", num_rows="dynamic", hide_index=True, width="stretch",
        column_config={
            "meta": st.column_config.TextColumn("Goal", width="large", required=True,
                                                help="Specific, Measurable, Achievable, Relevant, Time-bound."),
            "tipo": st.column_config.SelectboxColumn("Type", options=TIPOS_META, required=True),
            "competencia": st.column_config.SelectboxColumn("Competency", options=comun.COMPETENCIAS),
            "habilidad": st.column_config.TextColumn("Skill, experience or knowledge to be gained", width="medium"),
            "como": st.column_config.SelectboxColumn("How will this be gained?", options=SESION["como"]),
            "fecha": st.column_config.DateColumn("Target date", format="MMM D, YYYY"),
            "estado": st.column_config.SelectboxColumn("Status", options=ESTADOS_META, required=True),
        },
        alt="Editable table of SMART goals")
    completas = metas[metas["meta"].fillna("").str.strip() != ""]
    hechas = int((completas["estado"] == "Done").sum())
    c1, c2, c3 = st.columns(3)
    c1.metric("Goals written", f"{len(completas)} / 3+")
    c2.metric("Professional · Personal",
              f"{int((completas['tipo'] == 'Professional').sum())} · {int((completas['tipo'] == 'Personal').sum())}")
    c3.metric("Goals done", f"{hechas} / {len(completas)}" if len(completas) else "–")
    if len(completas):
        st.progress(hechas / len(completas), text=f"{hechas / len(completas):.0%} of your goals achieved")

# =========================================================================
# 5 · NOTAS, ESTADO Y GUARDAR
# =========================================================================
with st.container(key="tarjeta_cierre"):
    comun.html('<div class="fb-etiqueta">5 · Notes and next steps</div>'
               '<p class="fb-titulo chico">Wrap up</p>')
    st.text_area("Additional notes", key="icp_notas", height=90,
                 placeholder="Agreements with your leader, follow-up dates, support you need…")
    a, b = st.columns([2, 1], vertical_alignment="bottom")
    a.segmented_control("Plan status", ESTADOS_PLAN, key="icp_estado")
    guardar = b.button("Save my career path", icon=":material/save:", type="primary", width="stretch")
    if plan.get("actualizado"):
        st.caption(f"Last saved {comun.fecha_bonita(plan['actualizado'])}.")

# --- Avance del plan (arriba a la derecha) ------------------------------------
secciones = {
    "Role and leader": bool(rol and lider),
    "Self assessment": all((ss.get(f"icp_{c}") or "").strip() for c, _, _ in CAMPOS_YO),
    "Competencies": all(ss.get(f"icp_auto_{k}") for k in range(len(comun.COMPETENCIAS)))
                    and all((ss.get(f"icp_{c}") or "").strip() for c, _ in PREGUNTAS),
    "SMART goals": len(completas) >= 3 and set(TIPOS_META) <= set(completas["tipo"]),
}
listas = sum(secciones.values())
with avance_slot.container():
    st.progress(listas / len(secciones), text=f"Plan {listas} of {len(secciones)} sections complete")
    pendientes = [s for s, ok in secciones.items() if not ok]
    st.caption("Missing: " + ", ".join(pendientes) if pendientes else "Ready for your session.")

if guardar:
    filas = []
    for r in completas.to_dict("records"):
        f = r.get("fecha")
        r["fecha"] = f.isoformat() if isinstance(f, date) else None
        filas.append({k: (None if isinstance(v, float) and pd.isna(v) else v) for k, v in r.items()})
    almacen.guardar_plan(yo, {
        "rol": rol, "lider": lider, "estado": ss.get("icp_estado") or ESTADOS_PLAN[0],
        **{c: (ss.get(f"icp_{c}") or "").strip() for c, _, _ in CAMPOS_YO},
        **{c: (ss.get(f"icp_{c}") or "").strip() for c, _ in PREGUNTAS},
        "autoevaluacion": {comp: ss.get(f"icp_auto_{k}") for k, comp in enumerate(comun.COMPETENCIAS)},
        "metas": filas, "notas": (ss.get("icp_notas") or "").strip(),
    })
    ss.icp_nonce += 1
    ss.mensaje_ok = "Career path saved." + (" Share it with your leader before your session." if lider else "")
    st.rerun()
