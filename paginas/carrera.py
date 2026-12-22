"""Individual Career Path: la persona arma su plan para avanzar.

Diseño: arriba una tarjeta "dónde estás → siguiente paso"; abajo el plan en pestañas
(autoevaluación, competencias, metas SMART y notas) para que no sea un muro de texto.
Las definiciones vienen de progression.json (Progression Framework, Individual Career Path
y Competencies & Behaviors Handbook).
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
CAMPOS_YO = [("fortalezas", "My strengths", "What do you do especially well?"),
             ("habilidades", "My skills", "Tools, knowledge and experience you bring today."),
             ("intereses", "My interests", "Projects, industries or roles you'd like to explore."),
             ("valores", "My values", "What matters most to you at work?")]
SMART = [("S", "Specific", "Clear about what you'll do."),
         ("M", "Measurable", "You can tell when it's done."),
         ("A", "Achievable", "Realistic with your time and role."),
         ("R", "Relevant", "Moves you toward your next role."),
         ("T", "Time-bound", "Has a target date.")]

# --- Cargar el plan guardado en los widgets (una vez por sesión) -----------
plan = almacen.leer_plan(yo)
ss.setdefault("icp_nonce", 0)
if ss.get("icp_de") != yo:
    ss.icp_de = yo
    ss.icp_lider = plan.get("lider")
    ss.icp_estado = plan.get("estado", ESTADOS_PLAN[0])
    for clave, _, _ in CAMPOS_YO:
        ss[f"icp_{clave}"] = plan.get(clave, "")
    ss.icp_reflexion = plan.get("reflexion", "")
    for k, comp in enumerate(comun.COMPETENCIAS):
        ss[f"icp_auto_{k}"] = plan.get("autoevaluacion", {}).get(comp)
    ss.icp_notas = plan.get("notas", "")

comun.aviso_exito()

# --- Encabezado ---------------------------------------------------------------
izq, der = st.columns([2.2, 1], vertical_alignment="bottom")
with izq:
    comun.html('<p class="fb-h1">Career path</p>'
               '<p class="fb-sub">Your plan to grow at NPNA, ready for the session with your leader.</p>')
avance_slot = der.container()

# =========================================================================
# DÓNDE ESTÁS → SIGUIENTE PASO
# =========================================================================
with st.container(key="tarjeta_rol"):
    a, b, c = st.columns([1, 1, 1], gap="medium", vertical_alignment="top")
    with a:
        rol = comun.rol_de(yo)
        comun.html(f'<div class="fb-sigrol"><span>You are</span>'
                   f'<b style="color:{comun.color_rol(rol)}">{escape(rol)}</b></div>')
        st.caption("HR assigns your role. If it isn't right, tell HR.")
    i_rol = ROLES.index(rol)
    siguiente = ROLES[i_rol + 1] if i_rol + 1 < len(ROLES) else None
    with b:
        color_meta = comun.color_rol(siguiente) if siguiente else comun.P["marino"]
        comun.html('<div class="fb-sigrol"><span>Next step</span>'
                   f'<b style="color:{color_meta}">{escape(siguiente or "Top of the framework")}</b></div>')
    with c:
        lider = st.selectbox("Your leader", comun.colegas(yo), key="icp_lider",
                             placeholder="Choose your leader", format_func=comun.nombre)

    # Barra: niveles alcanzados y el actual, sólidos con el color de su nivel;
    # el objetivo, solo con el contorno de su color y relleno transparente.
    def escalon(i: int, r: str) -> str:
        col = comun.color_rol(r)
        if i <= i_rol:
            estilo = f"background:{col}"
        elif r == siguiente:
            return f'<span class="meta" title="{escape(r)}" style="border-color:{col};background:{col}26"></span>'
        else:
            estilo = ""
        return f'<span title="{escape(r)}" style="{estilo}"></span>'

    escalones = "".join(escalon(i, r) for i, r in enumerate(ROLES))
    col_yo = comun.color_rol(rol)
    leyenda = f'<span><i style="background:{col_yo}"></i>You are <b>{escape(rol)}</b></span>'
    if siguiente:
        col_meta = comun.color_rol(siguiente)
        leyenda += (f'<span><i style="border:2px solid {col_meta};background:{col_meta}26"></i>'
                    f'Goal <b>{escape(siguiente)}</b></span>')
    comun.html(f'<div class="fb-pasos">{escalones}</div>'
               f'<div class="fb-pasos-t"><span>Intern</span><span>Director</span></div>'
               f'<div class="fb-leyenda">{leyenda}</div>')

    info = ROL[rol]
    if siguiente and info["listo"]:
        comun.html(f'<div class="fb-meta-rol" style="border-left-color:{color_meta}">'
                   f'<span style="color:{color_meta}">To reach {escape(siguiente)}</span>'
                   f'{escape(info["listo"])}</div>')
    with st.expander(f"What's expected as {rol}"):
        # Solo unos bullets cortos: lo primero de cada área (y, si hay pocas áreas, lo siguiente),
        # máximo 4. En las cadenas "A → B → C" se queda el primer paso.
        areas = list(info["areas"].values())
        cortos = [a[0] for a in areas if a] + [x for a in areas for x in a[1:]]
        cortos = [x.split("→")[0].strip() for x in cortos][:4]
        st.markdown("\n".join(f"- {x[:1].upper() + x[1:]}" for x in cortos))

# =========================================================================
# EL PLAN, EN PESTAÑAS
# =========================================================================
familia = PF["familias"][info["familia"]]
recibido = comun.promedios(comun.recibido(yo, "anecdote"))

listo_yo = all((ss.get(f"icp_{c}") or "").strip() for c, _, _ in CAMPOS_YO)
listo_comp = all(ss.get(f"icp_auto_{k}") for k in range(len(comun.COMPETENCIAS)))
marca = lambda ok: " ✓" if ok else ""          # noqa: E731

metas_guardadas = plan.get("metas") or [
    {"meta": "", "tipo": t, "competencia": None, "habilidad": "", "como": None, "fecha": None,
     "estado": "Not started"} for t in ("Professional", "Professional", "Personal")]
df_metas = pd.DataFrame(metas_guardadas, columns=["meta", "tipo", "competencia", "habilidad", "como",
                                                  "fecha", "estado"])
df_metas["fecha"] = pd.to_datetime(df_metas["fecha"], errors="coerce").dt.date

t_yo, t_comp, t_metas, t_notas = st.tabs([
    f"Self assessment{marca(listo_yo)}", f"Competencies{marca(listo_comp)}", "SMART goals", "Notes"])

with t_yo, st.container(key="tarjeta_yo"):
    for fila in (CAMPOS_YO[:2], CAMPOS_YO[2:]):
        cols = st.columns(2, gap="medium")
        for col, (clave, titulo, ayuda) in zip(cols, fila):
            col.text_area(titulo, key=f"icp_{clave}", height=100, placeholder=ayuda)

with t_comp, st.container(key="tarjeta_competencias"):
    a, b = st.columns([12, 1])
    a.caption("Rate yourself 1–5 against your role. Compare it with the average of the feedback you've received.")
    with b:
        comun.ayuda_valores("ayuda_icp")
    h1, h2, h3 = st.columns([1.3, 1.6, 0.6])
    h1.caption("Competency")
    h2.caption("My rating")
    h3.caption("Feedback")
    for k, comp in enumerate(comun.COMPETENCIAS):
        fila = st.container(key=f"icprow_{k}")
        c1, c2, c3 = fila.columns([1.3, 1.6, 0.6], vertical_alignment="center")
        with c1:
            with st.popover(comp, type="tertiary", help="What's expected for your role"):
                st.markdown(f"**{comp}**")
                st.caption(familia["competencias"][comp][0])
                st.markdown("\n".join(f"- {x}" for x in familia["competencias"][comp][1:]))
        c2.segmented_control("My rating", [1, 2, 3, 4, 5], key=f"icp_auto_{k}",
                             label_visibility="collapsed")
        prom, n = recibido.get(comp, (None, 0))
        c3.markdown(f"**{prom:.1f}**" if prom else ":gray[–]",
                    help=f"Average of {n} rating{'s' if n != 1 else ''} from anecdotes you received.")
    st.text_area("What will you do to grow?", key="icp_reflexion", height=90,
                 placeholder="Where do you see the biggest opportunity, and what actions will you take?")

with t_metas, st.container(key="tarjeta_metas"):
    with st.expander("What makes a goal SMART?"):
        cols = st.columns(5, gap="small")
        for col, (letra, nombre, frase) in zip(cols, SMART):
            col.markdown(f'<div class="fb-smart"><b>{letra}</b><span>{nombre}</span>'
                         f'<small>{frase}</small></div>', unsafe_allow_html=True)
        st.caption(f"Example: *{SESION['ejemplo_smart']}*  \n"
                   "Write at least 3 goals: 1 or more professional and 1 or more personal.")
    metas = st.data_editor(
        df_metas, key=f"icp_metas_{ss.icp_nonce}", num_rows="dynamic", hide_index=True, width="stretch", placeholder="",
        column_config={
            "meta": st.column_config.TextColumn("Goal", width="large", required=True),
            "tipo": st.column_config.SelectboxColumn("Type", options=TIPOS_META, required=True),
            "competencia": st.column_config.SelectboxColumn("Competency", options=comun.COMPETENCIAS),
            "habilidad": st.column_config.TextColumn("Skill to gain"),
            "como": st.column_config.SelectboxColumn("How", options=SESION["como"]),
            "fecha": st.column_config.DateColumn("Target date", format="MMM D, YYYY"),
            "estado": st.column_config.SelectboxColumn("Status", options=ESTADOS_META, required=True),
        },
        alt="Editable table of SMART goals")
    completas = metas[metas["meta"].fillna("").str.strip() != ""]
    hechas = int((completas["estado"] == "Done").sum())
    prof = int((completas["tipo"] == "Professional").sum())
    pers = int((completas["tipo"] == "Personal").sum())
    st.caption(f"{len(completas)} goals · {prof} professional · {pers} personal · {hechas} done")

with t_notas, st.container(key="tarjeta_cierre"):
    st.text_area("Notes", key="icp_notas", height=100,
                 placeholder="Agreements with your leader, follow-up dates, support you need…")
    st.segmented_control("Plan status", ESTADOS_PLAN, key="icp_estado")
    with st.expander("How the session works"):
        st.markdown("\n".join(f"{i}. {x}" for i, x in enumerate(SESION["agenda"], start=1)))

_, b = st.columns([3, 1])
guardar = b.button("Save my plan", icon=":material/save:", type="primary", width="stretch")

# --- Buzón a HR: qué te gustaría para tu siguiente paso --------------------------
st.write("")
with st.container(key="tarjeta_buzon_hr"):
    comun.html('<p class="fb-titulo chico">Request to HR</p>'
               '<p class="fb-sub">Tell HR what you\'d like for your next career step. Only HR can see it.</p>')
    with st.form("buzon_hr", clear_on_submit=True, border=False):
        a, b = st.columns(2, gap="medium")
        participar = a.text_area("What would you like to take part in?", height=90,
                                 placeholder="A type of project, industry, client or practice.")
        lograr = b.text_area("What would you like to achieve?", height=90,
                             placeholder="A skill, a responsibility or a goal for your next step.")
        con_quien = st.multiselect("Who would you like to work with?", comun.colegas(yo),
                                   format_func=comun.nombre, placeholder="Choose people (optional)")
        mensaje = st.text_input("Anything else? (optional)")
        _, c = st.columns([3, 1])
        enviar_hr = c.form_submit_button("Send to HR", icon=":material/send:", type="primary", width="stretch")
    if enviar_hr:
        if not (participar.strip() or lograr.strip() or con_quien):
            st.warning("Fill in at least one of the questions.", icon=":material/edit_note:")
        else:
            almacen.agregar_solicitud_hr(yo, participar, lograr, con_quien, mensaje)
            ss.mensaje_ok = "Your request was sent to HR."
            st.rerun()

    mias_hr = sorted([s for s in almacen.cargar()["solicitudes_hr"] if s["de"] == yo],
                     key=lambda s: s["fecha"], reverse=True)
    if mias_hr:
        comun.html('<p class="fb-titulo chico" style="font-size:18px !important;margin-top:18px">Your requests</p>')
        for s in mias_hr:
            partes = "".join(
                f'<div class="campo"><small>{t}</small>{escape(v)}</div>'
                for t, v in [("Take part in", s["participar"]), ("Achieve", s["lograr"]),
                             ("Work with", ", ".join(comun.nombre(c) for c in s["con_quien"])),
                             ("Note", s["mensaje"])] if v)
            nota = f'<div class="nota">HR: {escape(s["nota_hr"])}</div>' if s.get("nota_hr") else ""
            with st.container(key=f"solicitud_hrmia_{s['id']}"):
                comun.html(f'<div class="fb-sol fb-hrsol"><div class="tipo" style="display:flex;gap:10px;'
                           f'align-items:center">Sent {comun.fecha_bonita(s["fecha"])} '
                           f'{comun.chip_estado_hr(s["estado"])}</div>{partes}{nota}</div>')

# --- Avance del plan (arriba a la derecha) ------------------------------------
secciones = {"Role and leader": bool(rol and lider), "Self assessment": listo_yo,
             "Competencies": listo_comp,
             "SMART goals": len(completas) >= 3 and prof >= 1 and pers >= 1}
listas = sum(secciones.values())
with avance_slot:
    st.progress(listas / len(secciones), text=f"Plan {listas}/{len(secciones)} complete")
    st.caption(f"Last saved {comun.fecha_bonita(plan['actualizado'])}" if plan.get("actualizado")
               else "Not saved yet")

if guardar:
    filas = []
    for r in completas.to_dict("records"):
        f = r.get("fecha")
        r["fecha"] = f.isoformat() if isinstance(f, date) else None
        filas.append({k: (None if isinstance(v, float) and pd.isna(v) else v) for k, v in r.items()})
    almacen.guardar_plan(yo, {
        "rol": rol, "lider": lider, "estado": ss.get("icp_estado") or ESTADOS_PLAN[0],
        **{c: (ss.get(f"icp_{c}") or "").strip() for c, _, _ in CAMPOS_YO},
        "reflexion": (ss.get("icp_reflexion") or "").strip(),
        "autoevaluacion": {comp: ss.get(f"icp_auto_{k}") for k, comp in enumerate(comun.COMPETENCIAS)},
        "metas": filas, "notas": (ss.get("icp_notas") or "").strip(),
    })
    ss.icp_nonce += 1
    ss.mensaje_ok = "Career path saved."
    st.rerun()
