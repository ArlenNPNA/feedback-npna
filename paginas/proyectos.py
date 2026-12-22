"""Proyectos: cada líder registra los proyectos que lleva (cliente, logo, descripción, fechas y equipo).
Las personas del equipo los ven en My results."""
import base64
from datetime import date

import streamlit as st

import almacen
import comun

comun.barra_superior("proyectos")
ss = st.session_state
yo = ss.correo
comun.aviso_exito()

comun.html('<p class="fb-h1">Projects</p>'
           '<p class="fb-sub">Register the projects you lead and who worked on them. '
           'Everyone on the team will see the project in their My results.</p>')

if not comun.es_lider():
    st.info("Only leaders can register projects. Ask your leader to add the projects you worked on.")
    st.stop()

ss.setdefault("proy_nonce", 0)
n = ss.proy_nonce
todos = almacen.cargar()["proyectos"]
editando = next((p for p in todos if p["id"] == ss.get("proy_editar")), None)

# --- Formulario: nuevo proyecto o edición ------------------------------------
with st.container(key="tarjeta_proy_form"):
    comun.html(f'<p class="fb-titulo chico">{"Edit project" if editando else "Add a project"}</p>')
    base = editando or {}
    a, b = st.columns(2, gap="medium")
    cliente = a.text_input("Client", value=base.get("cliente", ""), key=f"proy_cliente_{n}",
                           placeholder="Company name")
    nombre_p = b.text_input("Project name", value=base.get("nombre", ""), key=f"proy_nombre_{n}",
                            placeholder="E.g. Market entry strategy")
    descripcion = st.text_area("Description", value=base.get("descripcion", ""), key=f"proy_desc_{n}",
                               height=90, placeholder="What was the project about and what did the team deliver?")
    c, d, e = st.columns([1, 1, 1], gap="medium", vertical_alignment="bottom")
    inicio = c.date_input("Start", value=comun._fecha_dia(base.get("inicio")) or date.today(),
                          key=f"proy_ini_{n}", format="MM/DD/YYYY")
    sigue = e.checkbox("Ongoing", value=not base.get("fin") if editando else True, key=f"proy_sigue_{n}")
    fin = d.date_input("End", value=comun._fecha_dia(base.get("fin")) or date.today(), key=f"proy_fin_{n}",
                       format="MM/DD/YYYY", disabled=sigue)
    # Se puede elegir a todos menos a quien lidera el proyecto (que no siempre es quien lo edita: HR también puede)
    lider_p = base.get("lider", yo)
    en_equipo = [c for c in base.get("equipo", []) if c != lider_p]
    opciones = comun.colegas(lider_p)
    opciones += [c for c in en_equipo if c not in opciones]   # alguien que ya no está en el directorio
    equipo = st.multiselect("Team", opciones, default=en_equipo,
                            key=f"proy_equipo_{n}", format_func=comun.etiqueta_persona,
                            placeholder="Choose the people who worked on it")
    f, g = st.columns([2, 1], gap="medium", vertical_alignment="center")
    logo = f.file_uploader("Client logo (optional)", type=["png", "jpg", "jpeg", "svg", "webp"],
                           key=f"proy_logo_{n}", help="A small square image works best.")
    with g:
        if logo is None and base.get("logo"):
            comun.html(comun.logo_proyecto(base, 64) + '<div style="font-size:12px;color:#595959">Current logo</div>')

    _, x, y = st.columns([2, 1, 1], gap="small")
    if editando and x.button("Cancel", width="stretch", key="proy_cancelar"):
        ss.proy_editar = None
        ss.proy_nonce += 1
        st.rerun()
    if y.button("Save project", type="primary", width="stretch", icon=":material/save:"):
        if not cliente.strip() or not nombre_p.strip():
            st.warning("Add the client and the project name.", icon=":material/edit_note:")
        elif not sigue and fin < inicio:
            st.warning("The end date is before the start date.", icon=":material/event_busy:")
        elif not equipo:
            st.warning("Add at least one person to the team.", icon=":material/group_add:")
        elif logo is not None and logo.size > 1_000_000:
            st.warning("The logo is too big. Use an image under 1 MB.", icon=":material/image:")
        else:
            logo_uri = base.get("logo", "")
            if logo is not None:
                tipo = "image/svg+xml" if logo.name.lower().endswith(".svg") else logo.type
                logo_uri = f"data:{tipo};base64,{base64.b64encode(logo.getvalue()).decode()}"
            almacen.guardar_proyecto({
                "id": base.get("id"), "nombre": nombre_p.strip(), "cliente": cliente.strip(), "logo": logo_uri,
                "descripcion": descripcion.strip(), "inicio": inicio.isoformat(),
                "fin": None if sigue else fin.isoformat(), "lider": lider_p, "equipo": equipo,
            })
            ss.mensaje_ok = f"Project {'updated' if editando else 'saved'}: {nombre_p.strip()}."
            ss.proy_editar = None
            ss.proy_nonce += 1
            st.rerun()

# --- Lista: los que lidero (HR ve todos) --------------------------------------
st.write("")
mios = todos if comun.es_hr() else [p for p in todos if p["lider"] == yo]
mios = sorted(mios, key=lambda p: (p.get("fin") or "9999-12-31", p.get("inicio") or ""), reverse=True)
with st.container(key="tarjeta_proy_lista"):
    comun.html(f'<p class="fb-titulo chico">{"All projects" if comun.es_hr() else "Projects you lead"} '
               f'<span class="fb-chip">{len(mios)}</span></p>')
    if not mios:
        st.caption("Projects you add will show up here.")
    cols = st.columns(2, gap="medium")
    for i, p in enumerate(mios):
        with cols[i % 2]:
            comun.html(comun.tarjeta_proyecto(p))
            if p["lider"] == yo or comun.es_hr():
                a, b, _ = st.columns([1, 1, 2], gap="small")
                if a.button("Edit", key=f"proy_ed_{p['id']}", icon=":material/edit:", width="stretch"):
                    ss.proy_editar = p["id"]
                    ss.proy_nonce += 1
                    st.rerun()
                if b.button("Delete", key=f"proy_del_{p['id']}", icon=":material/delete:", width="stretch"):
                    almacen.borrar_proyecto(p["id"])
                    ss.mensaje_ok = f"Project deleted: {p['nombre']}."
                    st.rerun()
            st.write("")
