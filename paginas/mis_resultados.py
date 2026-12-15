"""Mis resultados: promedio 1-5 por competencia (barritas) y lo que te dieron en cada feedback."""
from html import escape

import streamlit as st

import almacen
import comun
import estilo_npna as npna

comun.barra_superior("resultados")
yo = st.session_state.correo

izq, der = st.columns([2.2, 1], vertical_alignment="bottom")
with izq:
    comun.html('<p class="fb-h1">My results</p>'
               '<p class="fb-sub">Your ratings are the average of every anecdote you received, on a 1–5 scale '
               'against your role profile.</p>')

todo = comun.recibido(yo)
periodos = ["All time"] + sorted({comun.trimestre_de(f["fecha"]) for f in todo},
                                 key=lambda q: (q.split()[1], q.split()[0]), reverse=True)
with der:
    periodo = st.selectbox("Period", periodos, key="res_periodo")


def en_periodo(f: dict) -> bool:
    return periodo == "All time" or comun.trimestre_de(f["fecha"]) == periodo


anecdotas = [f for f in todo if f["tipo"] == "anecdote" and en_periodo(f)]
reconocimientos = [f for f in todo if f["tipo"] == "recognition" and en_periodo(f)]
quarterlies = [f for f in todo if f["tipo"] == "quarterly" and (periodo == "All time" or f.get("trimestre") == periodo)]

general = comun.promedio_general(anecdotas)
with st.container(horizontal=True, horizontal_alignment="right"):
    comun.ayuda_valores("ayuda_kpis")
npna.kpis([
    (f"{general:.1f}" if general else "–", "Overall rating (1–5)"),
    (str(len(anecdotas)), "Anecdotes received"),
    (str(len(reconocimientos)), "Recognitions received"),
    (str(len(quarterlies)), "Quarterly check-ins"),
])

tab_res, tab_rec, tab_q, tab_dados = st.tabs(["Ratings", "Recognitions", "Quarterly check-ins", "Feedback I gave"])

# ---------------------------------------------------------------------------
# Calificaciones: gráfica de promedios con cada calificación + detalle
# ---------------------------------------------------------------------------
with tab_res:
    with st.container(key="tarjeta_barras"):
        comun.titulo_con_ayuda("", "Average by competency", key="ayuda_barras")
        if anecdotas:
            st.caption("Each bar is your average. Every dot is one rating you received: hover over it "
                       "(or tap it) to see who gave it, when, and the anecdote behind it. "
                       "The dashed line marks 3 = Meets expectations.")
        else:
            st.caption("No ratings in this period yet.")
        evento = comun.grafica_competencias(anecdotas, key=f"graf_{periodo}")
        elegidos = []
        try:
            elegidos = [x.get("id") for x in evento.selection.get("calificacion", [])]
        except AttributeError:
            pass
        if elegidos:
            por_id = {f["id"]: f for f in anecdotas}
            for ident in elegidos:
                fid, comp = ident.split("|", 1)
                f = por_id.get(fid)
                it = next((x for x in (f or {}).get("items", []) if x["competencia"] == comp), None)
                if not it:
                    continue
                bien = (f'<div class="fb-cita bien"><b style="color:{comun.VERDE_TXT}">Doing well</b>'
                        f'{escape(it["bien"])}</div>') if it.get("bien") else ""
                mej = (f'<div class="fb-cita mejorar"><b style="color:{comun.CAFE_TXT}">To improve</b>'
                       f'{escape(it["mejorar"])}</div>') if it.get("mejorar") else ""
                with st.container(border=True):
                    comun.html(f'<div style="display:flex;align-items:center;gap:10px">'
                               f'{comun.circulo_calif(it["calificacion"])}<b>{escape(comp)}</b>'
                               f'<span style="font-size:13px;color:#595959">{comun.ESCALA[it["calificacion"]]} · '
                               f'{escape(comun.nombre(f["de"]))} · {comun.trimestre_de(f["fecha"])} · '
                               f'{comun.fecha_bonita(f["fecha"])}</span></div>{bien}{mej}')

    if anecdotas:
        st.write("")
        with st.container(key="tarjeta_detalle"):
            comun.html('<div class="fb-etiqueta">Read the anecdotes</div>'
                       '<p class="fb-titulo chico">What they wrote</p>')
            for f in anecdotas:
                titulo = (f"{comun.nombre(f['de'])} · {comun.fecha_bonita(f['fecha'])} · "
                          f"{len(f['items'])} competenc{'ies' if len(f['items']) != 1 else 'y'}")
                with st.expander(titulo):
                    for it in f["items"]:
                        bien = (f'<div class="fb-cita bien"><b style="color:{comun.VERDE_TXT}">Doing well</b>'
                                f'{escape(it["bien"])}</div>') if it.get("bien") else ""
                        mej = (f'<div class="fb-cita mejorar"><b style="color:{comun.CAFE_TXT}">To improve</b>'
                               f'{escape(it["mejorar"])}</div>') if it.get("mejorar") else ""
                        comun.html(f'<div style="display:flex;align-items:center;gap:10px;margin-top:8px">'
                                   f'{comun.circulo_calif(it["calificacion"])}<b>{escape(it["competencia"])}</b>'
                                   f'<span style="font-size:13px;color:#595959">'
                                   f'{comun.ESCALA[it["calificacion"]]}</span></div>{bien}{mej}')

# ---------------------------------------------------------------------------
# Reconocimientos
# ---------------------------------------------------------------------------
with tab_rec, st.container(key="tarjeta_rec"):
    comun.html('<div class="fb-etiqueta">Recognitions</div>'
               f'<p class="fb-titulo chico">{len(reconocimientos)} moments recognized</p>')
    if reconocimientos:
        conteo = {c: sum(f["competencia"] == c for f in reconocimientos) for c in comun.COMPETENCIAS}
        comun.html("<div>" + "".join(npna.etiqueta(f"{c} · {v}") for c, v in conteo.items() if v) + "</div>")
    else:
        st.caption("No recognitions in this period yet.")
    for f in reconocimientos:
        comun.html(f'<div class="fb-cita" style="margin-top:14px"><b>{escape(comun.nombre(f["de"]))} · '
                   f'{escape(f["competencia"])} · {comun.fecha_bonita(f["fecha"])}</b>{escape(f["texto"])}</div>')

# ---------------------------------------------------------------------------
# Quarterly check-ins
# ---------------------------------------------------------------------------
with tab_q, st.container(key="tarjeta_quarters"):
    comun.titulo_con_ayuda("All quarters", "Your progress, quarter by quarter", key="ayuda_quarters")
    st.caption("Every quarter since your first feedback, with its average rating, what you received and "
               "where your quarterly check-in stands. This view ignores the period filter.")
    actual = comun.trimestre_actual()
    numero_q = lambda q: int(q.split()[1]) * 4 + int(q[1]) - 1          # noqa: E731
    texto_q = lambda k: f"Q{k % 4 + 1} {k // 4}"                         # noqa: E731
    con_datos = [numero_q(comun.trimestre_de(f["fecha"])) for f in todo] + [numero_q(actual)]
    lista_q = [texto_q(k) for k in range(min(con_datos), numero_q(actual) + 1)]
    pedidas = {s["trimestre"] for s in almacen.cargar()["solicitudes"]
               if s["para"] == yo and s["tipo"] == "quarterly" and s["estado"] == "pendiente"}
    hoy = comun.datetime.now(almacen.ZONA)
    anterior = None
    with st.container(horizontal=True, gap="medium"):
        for q in lista_q:
            anec_q = [f for f in todo if f["tipo"] == "anecdote" and comun.trimestre_de(f["fecha"]) == q]
            rec_q = [f for f in todo if f["tipo"] == "recognition" and comun.trimestre_de(f["fecha"]) == q]
            chk_q = [f for f in todo if f["tipo"] == "quarterly" and f.get("trimestre") == q]
            prom_q = comun.promedio_general(anec_q)
            delta = None if prom_q is None or anterior is None else round(prom_q - anterior, 1)
            if q == actual:
                inicio_q = comun.datetime(hoy.year, (hoy.month - 1) // 3 * 3 + 1, 1, tzinfo=almacen.ZONA)
                fin_mes = inicio_q.month + 3
                fin_q = comun.datetime(inicio_q.year + (fin_mes > 12), (fin_mes - 1) % 12 + 1, 1, tzinfo=almacen.ZONA)
                avance_t = (hoy - inicio_q) / (fin_q - inicio_q)
                texto_t = f"In progress · {avance_t:.0%} of the quarter"
            else:
                avance_t, texto_t = 1.0, "Closed"
            if chk_q:
                estado = '<span class="fb-chip ok">Check-in completed</span>'
            elif q in pedidas:
                estado = '<span class="fb-chip pend">Check-in requested</span>'
            else:
                estado = '<span class="fb-chip">No check-in yet</span>'
            with st.container(border=True, width=230):
                st.metric(q + (" · current" if q == actual else ""),
                          f"{prom_q:.1f}" if prom_q is not None else "–",
                          delta=f"{delta:+.1f} vs. previous" if delta is not None else None,
                          delta_color="normal" if delta else "off",
                          help="Average of the anecdote ratings received in this quarter (1–5).")
                st.progress(min(max(avance_t, 0.0), 1.0), text=texto_t)
                comun.html(f'<div style="font-size:13px;color:#595959;margin:2px 0 8px">'
                           f'{len(anec_q)} anecdote{"s" if len(anec_q) != 1 else ""} · '
                           f'{comun.estrellas_html(len(rec_q), 5)} {len(rec_q)}</div>{estado}')
            if prom_q is not None:
                anterior = prom_q

with tab_q, st.container(key="tarjeta_q"):
    comun.html('<div class="fb-etiqueta">Quarterly check-ins</div>'
               f'<p class="fb-titulo chico">{len(quarterlies)} check-in'
               f'{"s" if len(quarterlies) != 1 else ""}</p>')
    if not quarterlies:
        st.caption("No quarterly check-ins in this period yet.")
    for f in quarterlies:
        with st.expander(f"{f['trimestre']} · from {comun.nombre(f['de'])}", expanded=len(quarterlies) == 1):
            r = f["respuestas"]
            for i, p in enumerate(comun.PREGUNTAS_Q, start=1):
                comp = r.get(p["clave"] + "_comp")
                extra = f' <span class="fb-chip">{escape(comp)}</span>' if comp else ""
                comun.html(f'<div class="fb-preg"><span class="n">{i}</span>{p["titulo"]}{extra}</div>'
                           f'<div class="fb-cita">{escape(r.get(p["clave"], ""))}</div>')

# ---------------------------------------------------------------------------
# Lo que yo he dado
# ---------------------------------------------------------------------------
with tab_dados, st.container(key="tarjeta_dados"):
    dados = sorted([f for f in almacen.cargar()["feedback"] if f["de"] == yo and en_periodo(f)],
                   key=lambda f: f["fecha"], reverse=True)
    comun.html('<div class="fb-etiqueta">Feedback I gave</div>'
               f'<p class="fb-titulo chico">{len(dados)} sent</p>')
    if not dados:
        st.caption("Feedback you give will show up here.")
    for f in dados:
        if f["tipo"] == "recognition":
            detalle = f["competencia"]
        elif f["tipo"] == "anecdote":
            detalle = ", ".join(f"{it['competencia']} ({it['calificacion']})" for it in f["items"])
        else:
            detalle = f["trimestre"]
        comun.html(f'<div class="fb-fila"><div><span class="q">{escape(comun.nombre(f["para"]))}</span> '
                   f'<span class="fb-chip">{comun.TIPOS[f["tipo"]]["nombre"]}</span>'
                   f'<div class="m">{escape(detalle)}</div></div>'
                   f'<div class="m">{comun.fecha_bonita(f["fecha"])}</div></div>')
