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
        comun.titulo_con_ayuda(
            "", "Average by competency", key="ayuda_barras",
            intro="Each bar is your average. Every dot is one rating you received: hover over it "
                  "(or tap it) to see who gave it, when, and the anecdote behind it. "
                  "The dashed line marks 3 = Meets expectations.")
        if not anecdotas:
            st.caption("No ratings in this period yet.")
        evento = comun.grafica_competencias(anecdotas, key=f"graf_{periodo}")
        elegidos = []
        try:
            elegidos = [x.get("id") for x in evento.selection.get("calificacion", [])]
        except AttributeError:
            pass
        por_id = {f["id"]: f for f in anecdotas}
        for ident in elegidos:
            fid, comp = ident.split("|", 1)
            if fid in por_id:
                comun.html(comun.tarjetas_valores([por_id[fid]], solo=comp))

    if anecdotas:
        st.write("")
        with st.container(key="tarjeta_detalle"):
            comun.html('<p class="fb-titulo chico">Read the anecdotes</p>'
                       '<p class="fb-sub">Hover over each button to read what they wrote.</p>')
            comun.html(comun.tarjetas_valores(anecdotas))

# ---------------------------------------------------------------------------
# Reconocimientos
# ---------------------------------------------------------------------------
with tab_rec, st.container(key="tarjeta_rec"):
    comun.html('<div class="fb-etiqueta">Recognitions</div>'
               f'<p class="fb-titulo chico">{len(reconocimientos)} moments recognized</p>')
    if not reconocimientos:
        st.caption("No recognitions in this period yet.")
    for f in reconocimientos:
        comun.html(f'<div class="fb-cita" style="margin-top:14px;border-left-color:{comun.color_comp(f["competencia"], 1)}">'
                   f'<b>{escape(comun.nombre(f["de"]))} · {comun.fecha_bonita(f["fecha"])}</b>'
                   f'{comun.chip_comp(f["competencia"])}<div style="margin-top:6px">{escape(f["texto"])}</div></div>')

# ---------------------------------------------------------------------------
# Quarterly check-ins
# ---------------------------------------------------------------------------
with tab_q, st.container(key="tarjeta_quarters"):
    comun.titulo_con_ayuda(
        "All quarters", "Your progress, quarter by quarter", key="ayuda_quarters",
        intro="**What is the quarterly check-in?**\n\n"
              "It's the end-of-quarter review. Anecdotes and recognitions capture single moments; "
              "the check-in looks at the whole quarter with the **same 5 questions every time**:\n\n"
              "1. **Delivery & quality**: what was delivered, and how well and on time.\n"
              "2. **Client & team impact**: the impact on clients and the team.\n"
              "3. **Most progress**: the competency that improved the most, with evidence.\n"
              "4. **Focus for next quarter**: the competency to focus on next.\n"
              "5. **Career path**: progress on your career path goals and the next one.\n\n"
              "Because the questions never change, you can compare one quarter with another and see "
              "how you're growing.\n\n"
              "**How it works:** your leader usually completes it about you. They can also ask you for "
              "a **self check-in**; it shows up in Requests, and until you send it the quarter says "
              "*Self check-in pending*.\n\n---")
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
    # Promedio de cada trimestre, para la gráfica que aparece al pasar el cursor por el actual
    serie = [(q, comun.promedio_general([f for f in todo if f["tipo"] == "anecdote"
                                         and comun.trimestre_de(f["fecha"]) == q])) for q in lista_q]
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
                estado = '<span class="fb-chip ok">Check-in done</span>'
            elif q in pedidas:
                estado = '<span class="fb-chip pend">Self check-in pending</span>'
            else:
                estado = '<span class="fb-chip">No check-in yet</span>'
            with st.container(border=True, width=230, key="qcard_actual" if q == actual else None):
                st.metric(q + (" · current" if q == actual else ""),
                          f"{prom_q:.1f}" if prom_q is not None else "–",
                          delta=(f"{delta:+.1f} vs. previous" if delta is not None
                                 else "First quarter" if prom_q is not None else "No ratings yet"),
                          delta_color="normal" if delta else "off",
                          delta_arrow="auto" if delta else "off",
                          help="Average of the anecdote ratings received in this quarter (1–5).")
                st.progress(min(max(avance_t, 0.0), 1.0), text=texto_t)
                comun.html(f'<div style="font-size:13px;color:#595959;margin:2px 0 8px">'
                           f'{len(anec_q)} anecdote{"s" if len(anec_q) != 1 else ""} · '
                           f'{comun.estrellas_html(len(rec_q), 5)} {len(rec_q)}</div>{estado}'
                           + (comun.grafica_avance(serie) if q == actual else ""))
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
                extra = f' {comun.chip_comp(comp)}' if comp else ""
                comun.html(f'<div class="fb-qresp"><div class="cab"><span class="n">{i}</span>'
                           f'<i>{p["titulo"]}</i>{extra}</div>'
                           f'<div class="txt">{escape(r.get(p["clave"], ""))}</div></div>')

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
    filas = []
    for f in dados:
        if f["tipo"] == "recognition":
            detalle = comun.chip_comp(f["competencia"])
        elif f["tipo"] == "anecdote":
            detalle = " ".join(comun.chip_comp(it["competencia"], f" · {it['calificacion']}") for it in f["items"])
        else:
            detalle = f'<span class="fb-chip">{escape(f["trimestre"])}</span>'
        filas.append(f'<li><div class="cab"><b>{escape(comun.nombre(f["para"]))}</b>'
                     f'<span class="tipo">{comun.TIPOS[f["tipo"]]["nombre"]}</span>'
                     f'<span class="fecha">{comun.fecha_bonita(f["fecha"])}</span></div>'
                     f'<div class="det">{detalle}</div></li>')
    if filas:
        comun.html(f'<ul class="fb-dados">{"".join(filas)}</ul>')
