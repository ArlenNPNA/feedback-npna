"""HR: solo lo ve HR. Buzón de solicitudes (con estatus), progreso de cada persona, todos los proyectos
y el directorio (altas, puestos, roles y accesos)."""
import re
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

t_sol, t_gente, t_proy, t_dir = st.tabs(["Requests", "People", "Projects", "Directory"])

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


def siguiente_rol(rol: str) -> str | None:
    roles = [r["rol"] for r in comun.PROGRESION["roles"]]
    return roles[roles.index(rol) + 1] if rol in roles and roles.index(rol) + 1 < len(roles) else None


def tabla_progreso() -> None:
    """La tabla con el progreso de todas las personas (solo se arma cuando HR la muestra)."""
    filas = []
    for c in comun.EMPLEADOS:
        anec = comun.recibido(c, "anecdote")
        plan = datos["planes"].get(c, {})
        rol = comun.rol_de(c)
        filas.append({
            "Person": comun.nombre(c), "Role": rol, "Next step": siguiente_rol(rol) or "—",
            "Overall": comun.promedio_general(anec),
            "Trend": [v for _, v in serie_trimestres(anec) if v is not None],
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


def ver_progreso(persona: str, anec: list[dict]) -> None:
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
        comun.lista_proyectos(proy, "persona")
    else:
        st.caption("No projects yet.")


def ver_carrera(persona: str) -> None:
    plan = datos["planes"].get(persona, {})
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


def ver_anecdotas(persona: str, anec: list[dict]) -> None:
    a, b = st.columns([3, 1], vertical_alignment="center")
    with a:
        comun.html(f'<p class="fb-titulo chico">Anecdotes about {escape(comun.primer_nombre(persona))} '
                   f'<span class="fb-chip">{len(anec)}</span></p>'
                   '<p class="fb-sub">Hover over each button to read what they wrote.</p>')
    b.button("Back", key="hr_anec_cerrar", icon=":material/arrow_back:", type="secondary", width="stretch",
             on_click=lambda: ss.update(hr_anecdotas=False))
    if anec:
        comun.html(comun.tarjetas_valores(anec))
    else:
        st.caption("No anecdotes yet.")


with t_gente, st.container(key="tarjeta_hr_gente"):
    comun.html('<p class="fb-titulo chico">Find a person</p>'
               '<p class="fb-sub">Search by name to see their progress or their career path.</p>')
    persona = st.selectbox("Person", sorted(comun.EMPLEADOS, key=comun.nombre), index=None, key="hr_persona",
                           format_func=comun.etiqueta_persona, placeholder="Type a name",
                           label_visibility="collapsed", on_change=lambda: ss.update(hr_anecdotas=False))
    if persona:
        anec = comun.recibido(persona, "anecdote")
        rol = comun.rol_de(persona)
        sig = siguiente_rol(rol)
        general = comun.promedio_general(anec)

        a, b = st.columns([1.4, 1], gap="large", vertical_alignment="center")
        with a:
            meta = (f' → <b style="color:{comun.color_rol(sig)}">{escape(sig)}</b>' if sig else "")
            comun.html(f'<div style="display:flex;align-items:center;gap:18px;margin-top:8px">{comun.avatar(persona, 72)}'
                       f'<div><p class="fb-titulo">{escape(comun.nombre(persona))}</p>'
                       f'<p class="fb-sub">{escape(comun.puesto(persona))}</p>'
                       f'<p style="font-size:15px;margin:0"><b style="color:{comun.color_rol(rol)}">'
                       f'{escape(rol)}</b>{meta}</p></div></div>')
        with b, st.container(horizontal=True, gap="small"):
            for v, k in [(f"{general:.1f}" if general else "–", "Overall"), (str(len(anec)), "Anecdotes"),
                         (str(len(comun.recibido(persona, "recognition"))), "Recognitions")]:
                with st.container(key=f"kpi_hrp_{k.lower()}"):
                    comun.html(f'<div class="v">{v}</div><div class="k">{k}{" ›" if k == "Anecdotes" else ""}</div>')
                    if k == "Anecdotes":   # botón invisible que cubre la tarjeta
                        st.button("See anecdotes", key="kpiabrir_anecdotas",
                                  on_click=lambda: ss.update(hr_anecdotas=True))

        st.write("")
        if ss.get("hr_anecdotas"):
            ver_anecdotas(persona, anec)
        else:
            # Se guarda aparte del widget para que no se pierda al entrar y salir de las anécdotas
            ss._hr_vista_w = ss.get("hr_vista", "Progress")
            st.segmented_control("Show", ["Progress", "Career path"], key="_hr_vista_w", label_visibility="collapsed",
                                 on_change=lambda: ss.update(hr_vista=ss._hr_vista_w or "Progress"))
            if ss.get("hr_vista", "Progress") == "Progress":
                ver_progreso(persona, anec)
            else:
                ver_carrera(persona)

with t_gente, st.container(key="tarjeta_hr_todos"):
    if st.toggle("Show everyone's progress", key="hr_ver_todos"):
        comun.html('<p class="fb-sub">Overall rating, trend by quarter, recognitions, projects and career plan.</p>')
        tabla_progreso()

# =========================================================================
# TODOS LOS PROYECTOS
# =========================================================================
with t_proy, st.container(key="tarjeta_hr_proy"):
    proyectos = sorted(datos["proyectos"], key=lambda p: (p.get("fin") or "9999-12-31", p.get("inicio") or ""),
                       reverse=True)
    comun.html(f'<p class="fb-titulo chico">All projects <span class="fb-chip">{len(proyectos)}</span></p>'
               '<p class="fb-sub">Leaders add and edit them in Projects.</p>')
    if proyectos:
        comun.lista_proyectos(proyectos, "hr")
    else:
        st.caption("No projects yet.")

# =========================================================================
# DIRECTORIO: altas, puestos, roles y accesos
# =========================================================================
with t_dir, st.container(key="tarjeta_hr_dir"):
    comun.html('<p class="fb-titulo chico">Directory and access</p>'
               '<p class="fb-sub">Add people and set their job title, role and access. Someone you add here can be '
               'picked for projects and feedback right away, even before their first sign-in.</p>')
    if almacen.modo_demo():
        comun.aviso("Demo mode is on: changes made here only count while it stays on.")
    ss.setdefault("dir_nonce", 0)
    NUEVA = "+ Add a new person"
    elegida = st.selectbox("Person", [NUEVA] + sorted(comun.EMPLEADOS, key=comun.nombre), key=f"dir_quien_{ss.dir_nonce}",
                           format_func=lambda c: c if c == NUEVA else comun.etiqueta_persona(c))
    alta = elegida == NUEVA
    actual = {} if alta else comun.EMPLEADOS[elegida]
    roles = [r["rol"] for r in comun.PROGRESION["roles"]]
    k = f"{ss.dir_nonce}_{elegida}"          # campos nuevos por persona, para que carguen sus datos

    a, b = st.columns(2, gap="medium")
    correo_d = a.text_input("Email", value="" if alta else elegida, disabled=not alta, key=f"dir_correo_{k}",
                            placeholder=f"name@{comun.DOMINIO}").strip().lower()
    nombre_d = b.text_input("Full name", value="" if alta else comun.nombre(elegida), key=f"dir_nombre_{k}").strip()
    a, b = st.columns(2, gap="medium")
    puesto_d = a.text_input("Job title", value=actual.get("puesto", ""), key=f"dir_puesto_{k}",
                            placeholder="E.g. Marketing Associate · Marketing & Communications").strip()
    rol_d = b.selectbox("Role", roles, index=roles.index(actual["rol"]) if actual.get("rol") in roles else None,
                        key=f"dir_rol_{k}", placeholder="Choose a role")
    a, b = st.columns(2, gap="medium")
    lider_d = a.checkbox("Can register projects", value=not alta and comun.es_lider_extra(elegida),
                         key=f"dir_lider_{k}", help="Manager I and above, and HR, can always register projects.")
    soy_yo = elegida == yo
    hr_d = b.checkbox("HR access", value=not alta and comun.tiene_acceso_hr(elegida), key=f"dir_hr_{k}",
                      disabled=soy_yo, help="You can't change your own HR access." if soy_yo else
                      "Sees this page: everyone's ratings, career plans and requests to HR.")

    _, x, y = st.columns([2, 1, 1], gap="small")
    # Solo se puede quitar a quien se agregó aquí y todavía no entra (ej. un correo mal escrito)
    en_config = any(e["correo"] == elegida for e in comun.CONFIG["empleados"])
    if not alta and not en_config and elegida not in almacen.personas():
        if x.button("Remove", key=f"dir_quitar_{k}", icon=":material/delete:", width="stretch"):
            almacen.quitar_del_directorio(elegida)
            ss.mensaje_ok = f"{comun.nombre(elegida)} was removed from the directory."
            ss.dir_nonce += 1
            st.rerun()
    if y.button("Add person" if alta else "Save changes", key=f"dir_guardar_{k}", type="primary",
                icon=":material/save:", width="stretch"):
        if alta and not re.fullmatch(r"[a-z0-9._+-]+@" + re.escape(comun.DOMINIO), correo_d):
            st.warning(f"Use a valid @{comun.DOMINIO} email.", icon=":material/mail:")
        elif alta and correo_d in comun.EMPLEADOS:
            st.warning("That person is already in the directory. Pick them from the list above.",
                       icon=":material/person_search:")
        elif not nombre_d or not rol_d:
            st.warning("Add the person's name and role.", icon=":material/edit_note:")
        else:
            almacen.guardar_en_directorio({"correo": correo_d, "nombre": nombre_d, "puesto": puesto_d, "rol": rol_d,
                                           "hr": hr_d, "lider": lider_d}, por=yo)
            ss.mensaje_ok = f"{nombre_d} {'added to the directory' if alta else 'updated'}."
            ss.dir_nonce += 1
            st.rerun()

    st.write("")
    st.dataframe(pd.DataFrame([{
        "Person": comun.nombre(c), "Email": c, "Job title": comun.puesto(c), "Role": comun.rol_de(c),
        "Registers projects": (comun.tiene_acceso_hr(c) or comun.es_lider_extra(c)
                               or comun.rol_es_lider(comun.rol_de(c))),
        "HR access": comun.tiene_acceso_hr(c),
    } for c in sorted(comun.EMPLEADOS, key=comun.nombre)]), hide_index=True, width="stretch")
