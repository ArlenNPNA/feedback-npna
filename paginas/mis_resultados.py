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
npna.kpis([
    (f"{general:.1f}" if general else "–", "Overall rating (1–5)"),
    (str(len(anecdotas)), "Anecdotes received"),
    (str(len(reconocimientos)), "Recognitions received"),
    (str(len(quarterlies)), "Quarterly check-ins"),
])

tab_res, tab_rec, tab_q, tab_dados = st.tabs(["Ratings", "Recognitions", "Quarterly check-ins", "Feedback I gave"])

# ---------------------------------------------------------------------------
# Calificaciones: barritas + matriz por feedback + detalle
# ---------------------------------------------------------------------------
with tab_res:
    with st.container(key="tarjeta_barras"):
        comun.html('<div class="fb-etiqueta">Average by competency</div>'
                   '<p class="fb-titulo chico">All your ratings, averaged</p>')
        if not anecdotas:
            st.caption("No ratings in this period yet.")
        comun.barras_promedio(comun.promedios(anecdotas))

    if anecdotas:
        st.write("")
        with st.container(key="tarjeta_matriz"):
            comun.html('<div class="fb-etiqueta">Rating per feedback</div>'
                       '<p class="fb-titulo chico">What each person gave you</p>'
                       '<p class="fb-sub">Each row is one anecdote. The last row is the average shown above.</p>')
            encab = "".join(f"<th>{escape(c)}</th>" for c in comun.COMPETENCIAS)
            filas = []
            for f in anecdotas:
                cal = {it["competencia"]: it["calificacion"] for it in f["items"]}
                celdas = "".join(f"<td>{comun.circulo_calif(cal.get(c))}</td>" for c in comun.COMPETENCIAS)
                filas.append(f'<tr><td><b>{escape(comun.nombre(f["de"]))}</b><br>'
                             f'<span style="font-size:12px;color:#595959">{comun.fecha_bonita(f["fecha"])}</span></td>'
                             f'{celdas}</tr>')
            prom = comun.promedios(anecdotas)
            celdas = "".join(f"<td>{comun.circulo_calif(round(prom[c][0], 1) if prom[c][0] else None)}</td>"
                             for c in comun.COMPETENCIAS)
            filas.append(f'<tr class="prom"><td>Average</td>{celdas}</tr>')
            comun.html(f'<div class="npna-tabla-wrap"><table class="npna-tabla fb-tabla"><thead><tr>'
                       f'<th>From</th>{encab}</tr></thead><tbody>{"".join(filas)}</tbody></table></div>')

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
