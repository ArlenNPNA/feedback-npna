"""HR: solo lo ve HR. Buzón de solicitudes (con estatus), progreso de cada persona y todos los proyectos."""
from html import escape

import pandas as pd
import streamlit as st

import almacen
import comun

comun.barra_superior("hr")
ss = st.session_state
yo = ss.correo
comun.aviso_exito()

comun.html('<p class="fb-h1">HR</p>'
           '<p class="fb-sub">Requests from the team and everyone\'s progress. Only HR can see this page.</p>')

if not comun.es_hr():
    st.info("This page is only for HR.")
    st.stop()

datos = almacen.cargar()
solicitudes = sorted(datos["solicitudes_hr"], key=lambda s: s["fecha"], reverse=True)
cuenta = {e: sum(s["estado"] == e for s in solicitudes) for e in almacen.ESTADOS_HR}

with st.container(horizontal=True, gap="medium"):
    for estado, texto in [("Pending", "Pending"), ("In progress", "In progress"),
                          ("Attended", "Attended"), ("Not attended", "Not attended")]:
        with st.container(key=f"kpi_hr_{estado.replace(' ', '_').lower()}"):
            comun.html(f'<div class="v">{cuenta[estado]}</div><div class="k">{texto}</div>')

t_sol, t_gente, t_proy = st.tabs(["Requests", "People", "Projects"])

# =========================================================================
# BUZÓN
# =========================================================================
with t_sol, st.container(key="tarjeta_hr_buzon"):
    comun.html('<p class="fb-titulo chico">Requests from the Career path</p>'
               '<p class="fb-sub">What people would like to take part in, achieve, and who they\'d like to '
               'work with. Update the status so they can see it.</p>')
    filtro = st.segmented_control("Show", ["All"] + almacen.ESTADOS_HR, default="All", key="hr_filtro")
    lista = [s for s in solicitudes if filtro in (None, "All") or s["estado"] == filtro]
    if not lista:
        st.caption("No requests here.")
    for s in lista:
        with st.container(key=f"solicitud_hr_{s['id']}"):
            a, b = st.columns([2.2, 1], gap="large", vertical_alignment="top")
            partes = "".join(
                f'<div class="campo"><small>{t}</small>{escape(v)}</div>'
                for t, v in [("Would like to take part in", s["participar"]), ("Would like to achieve", s["lograr"]),
                             ("Would like to work with", ", ".join(comun.nombre(c) for c in s["con_quien"])),
                             ("Note", s["mensaje"])] if v)
            with a:
                comun.html(f'<div class="fb-sol fb-hrsol"><div class="tipo" style="display:flex;gap:10px;'
                           f'align-items:center">{escape(comun.rol_de(s["de"]))} {comun.chip_estado_hr(s["estado"])}'
                           f'</div><div class="de"><b>{escape(comun.nombre(s["de"]))}</b> · '
                           f'{comun.fecha_bonita(s["fecha"])}</div>{partes}</div>')
            with b:
                estado = st.selectbox("Status", almacen.ESTADOS_HR, index=almacen.ESTADOS_HR.index(s["estado"]),
                                      key=f"hr_est_{s['id']}")
                nota = st.text_input("Note for the person (optional)", value=s.get("nota_hr", ""),
                                     key=f"hr_nota_{s['id']}")
                if st.button("Update", key=f"hr_upd_{s['id']}", width="stretch"):
                    almacen.actualizar_solicitud_hr(s["id"], estado, nota)
                    ss.mensaje_ok = f"Request from {comun.primer_nombre(s['de'])} updated."
                    st.rerun()

# =========================================================================
# PROGRESO DE CADA PERSONA
# =========================================================================
def serie_trimestres(anecdotas: list[dict]) -> list[tuple[str, float | None]]:
    trimestres = sorted({comun.trimestre_de(f["fecha"]) for f in anecdotas},
                        key=lambda q: (q.split()[1], q.split()[0]))
    return [(q, comun.promedio_general([f for f in anecdotas if comun.trimestre_de(f["fecha"]) == q]))
            for q in trimestres]


with t_gente, st.container(key="tarjeta_hr_gente"):
    comun.html('<p class="fb-titulo chico">Everyone\'s progress</p>'
               '<p class="fb-sub">Overall rating, trend by quarter, recognitions, projects and career plan. '
               'Pick a person below to see the full detail.</p>')
    filas = []
    for c in comun.EMPLEADOS:
        anec = comun.recibido(c, "anecdote")
        serie = serie_trimestres(anec)
        plan = datos["planes"].get(c, {})
        roles = [r["rol"] for r in comun.PROGRESION["roles"]]
        rol = comun.rol_de(c)
        sig = roles[roles.index(rol) + 1] if rol in roles and roles.index(rol) + 1 < len(roles) else "—"
        filas.append({
            "Person": comun.nombre(c), "Role": rol, "Next step": sig,
            "Overall": comun.promedio_general(anec),
            "Trend": [v for _, v in serie if v is not None],
            "Anecdotes": len(anec), "Recognitions": len(comun.recibido(c, "recognition")),
            "Projects": len(comun.proyectos_de(c)),
            "Career plan": plan.get("estado", "Not started") if plan else "Not started",
            "Open HR requests": sum(s["de"] == c and s["estado"] in ("Pending", "In progress") for s in solicitudes),
        })
    st.dataframe(
        pd.DataFrame(filas), hide_index=True, width="stretch",
        column_config={
            "Overall": st.column_config.ProgressColumn("Overall (1–5)", min_value=0, max_value=5, format="%.1f"),
            "Trend": st.column_config.LineChartColumn("Trend by quarter", y_min=1, y_max=5),
        })

    st.write("")
    persona = st.selectbox("See a person's progress", list(comun.EMPLEADOS), index=None,
                           format_func=comun.etiqueta_persona, placeholder="Choose a person", key="hr_persona")
    if persona:
        anec = comun.recibido(persona, "anecdote")
        recs = comun.recibido(persona, "recognition")
        plan = datos["planes"].get(persona, {})
        rol = comun.rol_de(persona)
        roles = [r["rol"] for r in comun.PROGRESION["roles"]]
        sig = roles[roles.index(rol) + 1] if rol in roles and roles.index(rol) + 1 < len(roles) else None
        general = comun.promedio_general(anec)

        a, b = st.columns([1.4, 1], gap="large", vertical_alignment="center")
        with a:
            meta = (f' → <b style="color:{comun.color_rol(sig)}">{escape(sig)}</b>' if sig else "")
            comun.html(f'<p class="fb-titulo" style="margin-top:8px">{escape(comun.nombre(persona))}</p>'
                       f'<p class="fb-sub">{escape(comun.puesto(persona))}</p>'
                       f'<p style="font-size:15px;margin-top:6px"><b style="color:{comun.color_rol(rol)}">'
                       f'{escape(rol)}</b>{meta}</p>')
        with b:
            with st.container(horizontal=True, gap="small"):
                for v, k in [(f"{general:.1f}" if general else "–", "Overall"), (str(len(anec)), "Anecdotes"),
                             (str(len(recs)), "Recognitions")]:
                    with st.container(key=f"kpi_hrp_{k.lower()}"):
                        comun.html(f'<div class="v">{v}</div><div class="k">{k}</div>')

        g1, g2 = st.columns([1.6, 1], gap="large")
        with g1:
            st.markdown("**Average by competency**")
            if anec:
                comun.grafica_competencias(anec, key=f"hr_graf_{persona}")
            else:
                st.caption("No ratings yet.")
        with g2:
            st.markdown("**Progress by quarter**")
            comun.html(comun.grafica_avance(serie_trimestres(anec)).replace("fb-qgraf", "fb-qgraf fija")
                       .replace("Your progress", "Overall rating"))

        st.markdown("**Projects**")
        proy = comun.proyectos_de(persona)
        if proy:
            comun.html(f'<div class="fb-proyectos">{"".join(comun.tarjeta_proyecto(p) for p in proy)}</div>')
        else:
            st.caption("No projects yet.")

        st.markdown("**Career plan**")
        if plan:
            metas = [m for m in plan.get("metas", []) if (m.get("meta") or "").strip()]
            st.caption(f"Status: {plan.get('estado', '—')} · Leader: "
                       f"{comun.nombre(plan['lider']) if plan.get('lider') else '—'} · "
                       f"Last saved {comun.fecha_bonita(plan['actualizado']) if plan.get('actualizado') else '—'}")
            if metas:
                st.dataframe(pd.DataFrame(metas).rename(columns={
                    "meta": "Goal", "tipo": "Type", "competencia": "Competency", "habilidad": "Skill",
                    "como": "How", "fecha": "Target date", "estado": "Status"}), hide_index=True, width="stretch")
            else:
                st.caption("No SMART goals yet.")
        else:
            st.caption("This person hasn't saved a career plan yet.")

        pide = [s for s in solicitudes if s["de"] == persona]
        if pide:
            st.markdown("**Requests to HR**")
            for s in pide:
                comun.html(f'<div style="margin:4px 0">{comun.chip_estado_hr(s["estado"])} '
                           f'<span style="font-size:14px">{comun.fecha_bonita(s["fecha"])} · '
                           f'{escape(s["participar"] or s["lograr"] or s["mensaje"])}</span></div>')

# =========================================================================
# TODOS LOS PROYECTOS
# =========================================================================
with t_proy, st.container(key="tarjeta_hr_proy"):
    proyectos = sorted(datos["proyectos"], key=lambda p: (p.get("fin") or "9999-12-31", p.get("inicio") or ""),
                       reverse=True)
    comun.html(f'<p class="fb-titulo chico">All projects <span class="fb-chip">{len(proyectos)}</span></p>'
               '<p class="fb-sub">Leaders add and edit them in Projects.</p>')
    if proyectos:
        comun.html(f'<div class="fb-proyectos">{"".join(comun.tarjeta_proyecto(p) for p in proyectos)}</div>')
    else:
        st.caption("No projects yet.")
