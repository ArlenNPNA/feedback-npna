"""
comun.py — Piezas que comparten todas las páginas de la app de feedback
=======================================================================

- Lee config.json (competencias, escala, tipos de feedback, directorio).
- Estilo extra para esta app (encima de estilo_npna.py): fondo gris, tarjetas
  blancas, píldoras de competencias y barra de navegación superior.
- Funciones de ayuda: usuario en sesión, nombres, fechas, trimestres y las
  barritas de resultados.
"""
from __future__ import annotations

import json
import re
from datetime import datetime
from html import escape
from pathlib import Path

import streamlit as st

import almacen
import estilo_npna as npna

RAIZ = Path(__file__).parent
CONFIG = json.loads((RAIZ / "config.json").read_text(encoding="utf-8"))

COMPETENCIAS: list[str] = [c["nombre"] for c in CONFIG["competencias"]]
DESCRIPCION: dict[str, str] = {c["nombre"]: c["descripcion"] for c in CONFIG["competencias"]}
PREGUNTA: dict[str, str] = {c["nombre"]: c.get("pregunta", "") for c in CONFIG["competencias"]}

# Color de cada competencia (paleta de listones): [oscuro, medio, claro]. Los extremos del degradado son
# el oscuro y el claro de la paleta; el medio es la mezcla de ambos.
def _mezcla(a: str, b: str) -> str:
    x, y = int(a[1:], 16), int(b[1:], 16)
    return "#" + "".join(f"{((x >> s & 255) + (y >> s & 255)) // 2:02X}" for s in (16, 8, 0))


_PALETA_LISTONES = {
    "Passion for Client Service": ("#941D1E", "#E51C23"),
    "NPNA Development": ("#C43825", "#F89A3C"),
    "Leadership": ("#FFBF1A", "#FEC507"),
    "Agility": ("#086C36", "#7CB536"),
    "Business Acumen": ("#1C3C6B", "#1D6CA3"),
    "Technical Capabilities": ("#599BB7", "#81B4D3"),
}
COLOR_COMP: dict[str, list[str]] = {c: [o, _mezcla(o, cl), cl] for c, (o, cl) in _PALETA_LISTONES.items()}
# Sombra de NPNA: 30% de opacidad, ángulo 90° (hacia abajo), distancia 2 y desenfoque 4
SOMBRA = "0 2px 4px rgba(0, 0, 0, .30)"
SOMBREADO = "#EFF1F5"      # fondo gris de cajas (descripciones, encabezados de tarjeta)
COMPORTAMIENTOS: dict[str, list[str]] = {c["nombre"]: c.get("comportamientos", []) for c in CONFIG["competencias"]}
TEXTO_SOBRE: dict[str, str] = {}   # todas las píldoras con degradado llevan texto blanco


def color_comp(comp: str, i: int = 0) -> str:
    """Tono de la competencia: 0 = oscuro, 1 = medio, 2 = claro."""
    return COLOR_COMP.get(comp, ["#14214A"] * 3)[i]


def color_titulo(comp: str) -> str:
    """Color para escribir el nombre de la competencia sobre fondo claro."""
    return "#C98F00" if comp == "Leadership" else color_comp(comp)


def grad_comp(comp: str, angulo: int = 90) -> str:
    c = COLOR_COMP.get(comp, ["#14214A"] * 3)
    return f"linear-gradient({angulo}deg, {c[0]} 0%, {c[1]} 55%, {c[2]} 100%)"


def chip_comp(comp: str, extra: str = "") -> str:
    """Píldora con el degradado de la competencia."""
    from html import escape as _e
    texto = TEXTO_SOBRE.get(comp, "#FFFFFF")
    return (f'<span class="fb-cchip" style="background:{grad_comp(comp)};color:{texto}">'
            f'{_e(comp)}{extra}</span>')


def puntos_calif(comp: str, valor: int) -> str:
    """Cinco puntitos; se llenan con el color de la competencia hasta la calificación."""
    llenos = "".join(f'<i style="background:{color_comp(comp, min(k, 2))}"></i>' for k in range(valor))
    vacios = "<i></i>" * (5 - valor)
    return f'<span class="fb-puntos">{llenos}{vacios}</span>'


# Color de cada nivel del Career path (línea de carrera NPNA)
COLOR_NIVEL: dict[str, str] = {
    "Intern": "#006838",
    "Associate": "#91BFDF",
    "Sr. Associate": "#30819B",
    "Manager": "#FCAF17",
    "Sr. Manager": "#F58120",
    "Director": "#C22026",
}


def color_rol(rol: str) -> str:
    """'Associate II' → color de Associate; 'Sr. Associate I' → Sr. Associate, etc."""
    for clave in ("Sr. Associate", "Sr. Manager", "Associate", "Manager", "Director", "Intern"):
        if rol.startswith(clave):
            return COLOR_NIVEL[clave]
    return P["marino"]


# Ícono de cada competencia: los círculos oficiales de "Our values" (assets/valores/*.png)
ICONO_COMP: dict[str, str] = {
    "Passion for Client Service": "passion",
    "NPNA Development": "npna_development",
    "Leadership": "leadership",
    "Agility": "agility",
    "Business Acumen": "business_acumen",
    "Technical Capabilities": "technical",
}


@st.cache_data(show_spinner=False)
def _icono_b64(archivo: str) -> str:
    import base64
    ruta = RAIZ / "assets" / "valores" / f"{archivo}.png"
    return base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""


def icono_comp(comp: str) -> str:
    """Círculo del valor (anillo con su degradado e ícono), tal cual el de "Our values"."""
    datos = _icono_b64(ICONO_COMP.get(comp, ""))
    if not datos:
        return f'<span class="fb-vicono" style="background:{grad_comp(comp, 135)}"></span>'
    return f'<img class="fb-vicono" src="data:image/png;base64,{datos}" alt="{comp}">'


def tarjetas_valores(anecdotas: list[dict], solo: str | None = None) -> str:
    """Una tarjeta por competencia calificada: ícono y nombre del valor, calificación,
    quién la dio y cuándo, y dos botones; al pasar el cursor se despliega lo que escribieron."""
    from html import escape as _e
    tarjetas = []
    for f in anecdotas:
        for it in f.get("items", []):
            comp, v = it["competencia"], it.get("calificacion")
            if solo and comp != solo:
                continue
            botones = "".join(
                f'<span class="fb-vbtn" tabindex="0">{t}<span class="fb-vpop">'
                f'<b style="border-left-color:{color_comp(comp)}">{t}</b>{_e(it[c])}</span></span>'
                for c, t in [("bien", "What went well"), ("mejorar", "What to improve")] if it.get(c))
            calif = (f'<div class="fb-vcal">{ESCALA[v]} {puntos_calif(comp, v)}<b>{v}</b></div>' if v else "")
            tarjetas.append(
                f'<div class="fb-valor"><div class="fb-vcab">{icono_comp(comp)}'
                f'<span class="t">{_e(comp)}</span></div>{calif}'
                f'<div class="fb-vquien"><div class="q">{avatar(f["de"], 28)}'
                f'{_e(nombre(f["de"]))}</div><div class="d">{_e(puesto(f["de"]))}<br>'
                f'{trimestre_de(f["fecha"])} · {fecha_bonita(f["fecha"])}</div></div>'
                f'<div class="fb-vbtns">{botones}</div></div>')
    return f'<div class="fb-valores">{"".join(tarjetas)}</div>'


def css_colores_competencias() -> str:
    """Píldoras de competencias (st.pills): sin elegir son blancas; al elegirlas se llenan con el
    degradado de su competencia."""
    reglas = []
    for k, comp in enumerate(COMPETENCIAS, start=1):
        sel = (f'[data-testid="stButtonGroup"] button:is([data-variant="pills"], [kind^="pills"], '
               f'[data-testid^="stBaseButton-pills"]):nth-of-type({k})')
        texto = TEXTO_SOBRE.get(comp, "#FFFFFF")
        on = (f'{sel}:is([aria-pressed="true"], [data-selected="true"], [kind="pillsActive"], '
              f'[data-testid="stBaseButton-pillsActive"])')
        reglas.append(f'{on} {{ background:{grad_comp(comp)} !important; border-color:transparent !important; }}')
        reglas.append(f'{on} p {{ color:{texto} !important; font-weight:600; }}')
    for i, comp in enumerate(COMPETENCIAS):
        # Tarjeta de la competencia en Anecdote y fila en Career path: franja de su color a la izquierda
        reglas.append(f'.st-key-compcab_{i} {{ border-left:6px solid; border-image:linear-gradient(180deg, '
                      f'{color_comp(comp, 2)}, {color_comp(comp)}) 1; }}')
        reglas.append(f'.st-key-icprow_{i} {{ box-shadow: inset 4px 0 0 {color_comp(comp, 1)}; padding-left:14px;'
                      f' border-radius:4px; }}')
    return "\n".join(reglas)
ESCALA: dict[int, str] = {int(k): v for k, v in CONFIG["escala"].items()}
ESCALA_DETALLE: dict[int, str] = {int(k): v for k, v in CONFIG.get("escala_detalle", {}).items()}
PROGRESION: dict = json.loads((RAIZ / "progression.json").read_text(encoding="utf-8"))
TIPOS: dict[str, dict] = CONFIG["tipos"]
TIPOS_SOLICITUD = ["anecdote", "quarterly"]   # Recognition es espontáneo: no se pide
PREGUNTAS_Q: list[dict] = CONFIG["preguntas_quarterly"]
# Directorio completo. actualizar_directorio() lo pone al día con lo que asigna HR y con quien ya entró.
EMPLEADOS: dict[str, dict] = {e["correo"]: dict(e) for e in CONFIG["empleados"]}
DOMINIO = CONFIG.get("dominio_permitido", "").lower().lstrip("@")

P = npna.PALETA
GRAD_FRANJAS = "linear-gradient(90deg, #ED1C24 0%, #F58120 33%, #FFCB05 66%, #FFCB05 100%)"
AZUL_SUAVE = "#E6ECF5"     # fondo de las píldoras de navegación y encabezados de tarjeta
VERDE_TXT = "#1E6B3A"      # "What is this person doing well?"
CAFE_TXT = "#9A4A1C"       # "What are this person's areas for improvement?"

PAGINAS = {
    "inicio": "paginas/inicio.py",
    "dar": "paginas/dar_feedback.py",
    "pedir": "paginas/pedir_feedback.py",
    "resultados": "paginas/mis_resultados.py",
    "carrera": "paginas/carrera.py",
    "proyectos": "paginas/proyectos.py",
    "hr": "paginas/hr.py",
}


# ---------------------------------------------------------------------------
# Estilo de esta app (se suma al de estilo_npna.py)
# ---------------------------------------------------------------------------
CSS_APP = f"""
.stApp {{ background: #F3F5F9; }}
header[data-testid="stHeader"] {{ display: none; }}
/* Layout de página web: el contenedor ocupa todo el ancho y cada sección se centra a 1140px.
   La barra superior, el hero y el pie van de lado a lado. */
.block-container {{ max-width: 100% !important; padding: 0 !important; }}
.block-container > [data-testid="stVerticalBlock"] {{ gap: 1.1rem; }}
/* Los bloques que solo cargan estilos no deben ocupar espacio */
.block-container [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style) {{ display:none; }}
[data-testid="stMain"] {{ min-height: 100vh; }}
.st-key-tarjeta_acceso [data-testid="stForm"], .st-key-tarjeta_buzon_hr [data-testid="stForm"] {{ box-shadow:none; padding:0; border:none; }}
.block-container > [data-testid="stVerticalBlock"] > * {{ width: calc(100% - 48px); max-width: 1140px;
    margin-left: auto; margin-right: auto; }}
.block-container > [data-testid="stVerticalBlock"] > *:has(.st-key-barra),
.block-container > [data-testid="stVerticalBlock"] > *:has(.st-key-hero),
.block-container > [data-testid="stVerticalBlock"] > *:has(.fb-pie) {{ width: 100%; max-width: none; }}
.block-container > [data-testid="stVerticalBlock"] > *:has(.st-key-barra) {{ position: sticky; top: 0; z-index: 999; }}
.block-container > [data-testid="stVerticalBlock"] > *:has(.st-key-hero) {{ margin-top: -1.1rem; }}
.block-container > [data-testid="stVerticalBlock"] > *:has(.fb-pie) {{ margin-top: 2.5rem; }}

/* Tarjetas blancas: cualquier contenedor con key que empiece con "tarjeta" */
[class*="st-key-tarjeta"] {{ background:{P['blanco']}; border:none; border-radius:14px;
    padding: 24px 28px; }}

/* Barra superior: blanca de lado a lado, como el header de una página web */
.st-key-barra {{ background:{P['blanco']}; border-bottom:1px solid #DFE4EC; box-shadow: 0 1px 6px rgba(20,33,74,.05);
    padding: 12px max(24px, calc((100% - 1140px) / 2)); min-height: 70px; justify-content: center; }}
/* Avatar con iniciales (menú de usuario) */
.st-key-avatar button {{ position:relative; width:44px; height:44px; min-height:44px; padding:0 !important; border-radius:50% !important;
    background:{P['marino']} !important; border:none !important; }}
.st-key-avatar button p {{ color:{P['blanco']} !important; font-weight:700; font-size:14px; }}
.st-key-avatar button svg, .st-key-avatar [data-testid="stIconMaterial"] {{ display:none; }}

/* Círculo de una persona: sus iniciales y, encima, su foto de Google cuando ya entró con su cuenta */
.fb-av {{ position:relative; flex:0 0 auto; border-radius:50%; overflow:hidden; background:{AZUL_SUAVE};
    color:{P['marino']}; display:inline-flex; align-items:center; justify-content:center; font-weight:700; line-height:1; }}
.fb-av.oscuro {{ background:{P['marino']}; color:#FFFFFF; }}
/* Sin ancho fijo: si la foto no carga mide 0 y no tapa las iniciales con el ícono de imagen rota */
.fb-av img {{ position:absolute; top:0; left:0; max-width:100%; }}

/* Hero del inicio: banda blanca a lo ancho */
.st-key-hero {{ background:{P['blanco']}; border-bottom:1px solid #DFE4EC;
    padding: 46px max(24px, calc((100% - 1140px) / 2)) 42px; }}
.fb-hero-eyebrow {{ font-size:14px !important; font-weight:700; letter-spacing:1.2px; text-transform:uppercase;
    color:{P['naranja']}; margin:0 0 8px; }}
.fb-hero-t {{ font-size:44px !important; line-height:1.08; font-weight:700; color:{P['marino']}; margin:0 0 12px;
    letter-spacing:-.5px; }}
.fb-hero-p {{ font-size:18px !important; color:{P['gris_texto']}; margin:0 0 6px; max-width:560px; }}
.fb-franjas {{ height:4px; width:120px; border-radius:2px; background:{GRAD_FRANJAS}; margin: 4px 0 18px; }}

/* Aviso tipo banner (en lugar de las cajas punteadas del quiz) */
.fb-aviso {{ display:flex; gap:10px; align-items:flex-start; background:#EAF1FA; border:1px solid #CFDDF0;
    border-radius:10px; padding:12px 16px; font-size:15px; color:{P['marino']}; }}
.fb-aviso .i {{ font-weight:700; }}

/* Pie de página web */
.fb-pie {{ background:{P['marino']}; color:#C9D0E0; position:relative; }}
.fb-pie::before {{ content:""; position:absolute; left:0; right:0; top:0; height:4px; background:{GRAD_FRANJAS}; }}
.fb-pie .in {{ max-width:1140px; margin:0 auto; padding: 34px 24px 26px; display:flex; justify-content:space-between;
    align-items:flex-start; gap:24px; flex-wrap:wrap; }}
.fb-pie .col p {{ margin:0 0 6px; font-size:14px !important; color:#C9D0E0; }}
.fb-pie .col b {{ color:{P['blanco']}; display:block; margin-bottom:8px; font-size:14px; }}
.fb-pie .legal {{ max-width:1140px; margin:0 auto; padding: 14px 24px 18px; border-top:1px solid rgba(255,255,255,.12);
    font-size:12px; color:#9AA3B8; }}
.fb-marca {{ display:flex; align-items:center; gap:12px; }}
.fb-marca .sep {{ width:1px; height:26px; background:{P['gris_linea']}; }}
.fb-marca .t {{ font-size:19px; font-weight:700; color:{P['marino']}; }}

/* Ligas de navegación como píldoras azul claro (la página actual va en azul marino) */
[class*="st-key-nav_"] [data-testid="stPageLink"] a {{ background:{AZUL_SUAVE}; border-radius:999px;
    padding: 6px 16px; justify-content:center; }}
[class*="st-key-nav_"] [data-testid="stPageLink"] a:hover {{ background:#D5DEEC; }}
[class*="st-key-nav_"] [data-testid="stPageLink"] a p {{ color:{P['marino']} !important; font-size:15px;
    text-decoration:none; white-space:nowrap; }}
[class*="st-key-nav_on_"] [data-testid="stPageLink"] a,
[class*="st-key-nav_on_"] [data-testid="stPageLink"] a:hover {{ background:{P['marino']}; }}
[class*="st-key-nav_on_"] [data-testid="stPageLink"] a p {{ color:{P['blanco']} !important; }}
[data-testid="stPageLink"] a {{ text-decoration:none !important; }}

/* Etiqueta pequeña de sección: "1 · RECOGNITION" */
.fb-etiqueta {{ font-size:13px; font-weight:700; letter-spacing:1.2px; color:{P['azul']};
    text-transform:uppercase; margin-bottom:2px; }}
.fb-titulo {{ font-size:26px !important; font-weight:700; color:{P['marino']}; margin:0; line-height:1.2; }}
.fb-titulo.chico {{ font-size:21px !important; }}
.fb-sub {{ font-size:15px !important; color:{P['gris_texto']}; margin:4px 0 6px; }}
.fb-h1 {{ font-size:34px !important; font-weight:700; color:{P['marino']}; margin:0; line-height:1.15; }}

/* Píldoras de competencias (st.pills) y selector de tipo (st.segmented_control) */
button[data-variant="pills"], button[data-variant="segmented_control"] {{
    padding: 8px 20px !important; min-height:42px; background:{P['blanco']} !important;
    border:1px solid #C9D1DD !important; }}
button[data-variant="pills"] {{ border-radius:999px !important; }}
button[data-variant="pills"] p, button[data-variant="segmented_control"] p {{ color:{P['marino']} !important;
    font-size:15px !important; }}
button[data-variant="pills"]:hover, button[data-variant="segmented_control"]:hover {{ background:{AZUL_SUAVE} !important; }}
button[data-variant="pills"][data-selected="true"], button[data-variant="pills"][aria-pressed="true"],
button[data-variant="segmented_control"][data-selected="true"],
button[data-variant="segmented_control"][aria-pressed="true"],
button[data-variant="segmented_control"][aria-checked="true"] {{
    background:{P['marino']} !important; border-color:{P['marino']} !important; }}
button[data-variant][data-selected="true"] p, button[data-variant][aria-pressed="true"] p,
button[data-variant][aria-checked="true"] p {{ color:{P['blanco']} !important; }}

/* Cuadros de texto sin la esquina para cambiar el tamaño (se ve más limpio) */
textarea {{ resize: none !important; }}

/* Etiquetas de los campos en negritas */
[data-testid="stWidgetLabel"] p {{ font-weight:700; font-size:15px; color:{P['marino']}; }}

/* Tarjeta de cada competencia (anécdota): encabezado azul claro + cuerpo blanco */
[class*="st-key-comp_"] {{ border:1px solid #DFE4EC; border-radius:12px; overflow:hidden; gap:0 !important;
    background:{P['blanco']}; margin-top:6px; }}
[class*="st-key-compcab_"] {{ background:{SOMBREADO}; padding: 14px 22px; }}
[class*="st-key-compcab_"] [data-testid="stPopover"] button div[aria-hidden="true"] {{ display:none; }}
[class*="st-key-compcuerpo_"] {{ padding: 14px 22px 18px; }}
.fb-comp-t {{ font-size:18px !important; font-weight:700; color:{P['marino']}; margin:0; }}
.fb-comp-d {{ font-size:14px !important; color:{P['gris_texto']}; margin:3px 0 0; }}
.fb-comp-q {{ font-size:16px !important; color:{P['marino']}; margin:6px 0 2px; line-height:1.35; }}
[class*="st-key-bien_"] [data-testid="stWidgetLabel"] p,
[class*="st-key-mejorar_"] [data-testid="stWidgetLabel"] p {{ color:{P['marino']} !important; }}

/* Preguntas del quarterly */
.fb-preg {{ display:flex; align-items:center; gap:10px; font-weight:700; font-size:16px; margin: 14px 0 6px; }}
.fb-preg .n {{ flex:0 0 28px; height:28px; border-radius:50%; background:{AZUL_SUAVE}; color:{P['marino']};
    display:flex; align-items:center; justify-content:center; font-size:14px; }}

/* Tarjetas de tipo de feedback en el inicio */
.fb-tipo-n {{ width:38px; height:38px; border-radius:50%; background:{AZUL_SUAVE}; color:{P['marino']};
    display:flex; align-items:center; justify-content:center; font-weight:700; margin-bottom:10px; }}
.fb-tipo-t {{ font-size:20px !important; font-weight:700; margin:0 0 4px; }}
.fb-tipo-d {{ font-size:15px !important; color:{P['gris_texto']}; margin:0 0 6px; min-height:44px; }}

/* Filas de listas (solicitudes, feedback recibido) */
.fb-fila {{ display:flex; justify-content:space-between; align-items:center; gap:12px; padding:10px 0;
    border-top:1px solid #E8ECF2; }}
.fb-fila:first-child {{ border-top:none; }}
.fb-fila .q {{ font-weight:700; }}
.fb-fila .m {{ font-size:13px; color:{P['gris_texto']}; }}
.fb-chip {{ display:inline-block; font-size:12px; padding:2px 10px; border-radius:999px; background:{AZUL_SUAVE};
    color:{P['marino']}; white-space:nowrap; }}
.fb-chip.ok {{ background:#E3F1E7; color:{VERDE_TXT}; }}
.fb-chip.pend {{ background:#FDEBD9; color:{CAFE_TXT}; }}

/* Barritas de resultados (promedio 1-5 por competencia) */
.fb-barras {{ margin-top: 6px; }}
.fb-barra {{ display:grid; grid-template-columns: 230px 1fr 58px; align-items:center; gap:16px; padding:9px 0; }}
.fb-barra .n {{ font-weight:700; font-size:15px; line-height:1.2; }}
.fb-barra .n span {{ display:block; font-weight:400; font-size:12px; color:{P['gris_texto']}; margin-top:2px; }}
.fb-barra .pista {{ position:relative; height:14px; background:#E9EDF3; border-radius:999px; }}
.fb-barra .relleno {{ position:absolute; left:0; top:0; bottom:0; border-radius:999px; background:{P['marino']}; }}
.fb-barra .meta {{ position:absolute; top:-5px; bottom:-5px; width:2px; background:{P['naranja']}; }}
.fb-barra .v {{ font-size:20px; font-weight:700; text-align:right; }}
.fb-barra.vacia .v {{ font-size:14px; color:{P['gris_suave']}; font-weight:400; }}
.fb-eje {{ display:grid; grid-template-columns: 230px 1fr 58px; gap:16px; font-size:12px; color:{P['gris_texto']}; }}
.fb-eje .marcas {{ display:flex; justify-content:space-between; }}
.fb-leyenda {{ font-size:13px; color:{P['gris_texto']}; margin-top:10px; }}
.fb-leyenda i {{ display:inline-block; width:12px; height:3px; background:{P['naranja']}; vertical-align:middle;
    margin-right:6px; }}

/* Competencias con color: píldora, puntitos y tarjetas de anécdota */
.fb-cchip {{ display:inline-block; font-size:12px; font-weight:700; padding:3px 11px; border-radius:999px;
    white-space:nowrap; letter-spacing:.2px; }}
.fb-puntos {{ display:inline-flex; gap:4px; vertical-align:middle; }}
.fb-puntos i {{ width:11px; height:11px; min-width:11px; flex:0 0 11px; aspect-ratio:1/1; border-radius:50%; background:#E3E7EE; display:inline-block; }}
.fb-anec {{ background:{P['blanco']}; border:1px solid #DFE4EC; border-radius:14px; overflow:hidden; margin-bottom:28px; }}
.fb-anec .franja {{ height:6px; display:flex; }}
.fb-anec .franja span {{ flex:1; }}
.fb-anec .cab {{ display:flex; align-items:center; gap:14px; padding:20px 24px 14px; }}
.fb-anec .av {{ width:38px; height:38px; border-radius:50%; background:{P['marino']}; color:{P['blanco']};
    display:flex; align-items:center; justify-content:center; font-weight:700; font-size:14px; flex:0 0 38px; }}
.fb-anec .quien {{ font-weight:700; font-size:15px; line-height:1.2; }}
.fb-anec .cuando {{ font-size:12px; color:{P['gris_texto']}; }}
.fb-anec .item {{ padding:18px 24px 20px; border-top:1px solid #EEF1F5; }}
.fb-anec .item:first-of-type {{ border-top:none; }}
.fb-anec .fila {{ display:flex; align-items:center; justify-content:space-between; gap:10px; flex-wrap:wrap; }}
.fb-anec .v {{ font-size:12px; color:{P['gris_texto']}; display:flex; align-items:center; gap:8px; }}
.fb-anec .v b {{ font-size:16px; }}
.fb-anec .txt {{ font-size:14px; margin-top:14px; padding-left:10px; border-left:3px solid; line-height:1.55; }}
.fb-anec .txt small {{ display:block; font-size:11px; font-weight:700; letter-spacing:.6px; text-transform:uppercase;
    margin-bottom:1px; }}

/* Inicio: tarjetas de cifras (rating con "?" y reconocimientos) */
.st-key-kpi_rating, .st-key-kpi_rec {{ background:{P['blanco']}; box-shadow:0 2px 10px rgba(20,33,74,.08);
    border-radius:14px; padding:16px 18px; gap:4px !important; }}
.st-key-kpi_rating .v, .st-key-kpi_rec .v {{ font-size:30px; font-weight:700; line-height:1; color:{P['marino']}; }}
.st-key-kpi_rating .k, .st-key-kpi_rec .k {{ font-size:13px; color:{P['gris_texto']}; margin-top:4px; }}
.st-key-kpi_etiqueta {{ flex-wrap:nowrap !important; gap:2px !important; }}
.st-key-kpi_etiqueta > div {{ width:auto !important; flex:0 0 auto !important; }}
.st-key-kpi_rating [data-testid="stPopover"] button {{ padding:0 4px !important; min-height:0; }}
.st-key-kpi_rating [data-testid="stPopover"] button div[aria-hidden="true"] {{ display:none; }}

/* Inicio: cada solicitud en su propio bloque */
[class*="st-key-solicitud_"] {{ background:{SOMBREADO}; border:none; border-left:4px solid {P['marino']};
    border-radius:3px; padding:12px 16px; margin-top:10px; }}
.fb-sol .tipo {{ font-size:12px; font-weight:700; letter-spacing:1px; text-transform:uppercase; color:{P['azul']}; }}
.fb-sol .de {{ font-size:14px; margin-top:4px; }}
.fb-sol .de b {{ font-weight:700; }}
.fb-sol {{ padding-bottom:8px; }}
.fb-sol .msg {{ font-size:15px; margin-top:6px; }}
[class*="st-key-solicitud_"] [data-testid="stButton"] button {{ background:{P['blanco']}; }}

/* Tarjeta "Every recognition you receive earns a star" */
.fb-mis-estrellas {{ display:flex; align-items:center; justify-content:space-between; gap:16px;
    background:#FFF4D6; border-radius:10px; padding:18px 24px; margin:14px 0 18px; }}
.fb-mis-estrellas .n {{ font-size:16px; font-weight:700; color:{P['marino']}; }}
.fb-mis-estrellas .p {{ font-size:14px; color:{P['marino']}; margin-top:2px; }}
.fb-mis-estrellas .fb-estrellas {{ font-size:30px; letter-spacing:4px; }}
.fb-rec-item {{ position:relative; width:45%; border-left:4px solid; border-image-slice:1; padding:2px 0 2px 18px;
    margin:0 0 18px; cursor:default; }}
/* Al pasar el cursor, lo que escribió la persona aparece a la derecha */
.fb-rec-item .porque {{ position:absolute; left:calc(100% + 24px); top:0; width:118%; min-height:100%;
    opacity:0; visibility:hidden; transform:translateX(-6px); transition:opacity .2s, transform .2s;
    background:{SOMBREADO}; border-left:4px solid; padding:14px 20px; font-size:14px; line-height:1.5;
    color:{P['marino']}; z-index:5; box-sizing:border-box; }}
.fb-rec-item:hover .porque {{ opacity:1; visibility:visible; transform:none; }}
.fb-rec-item:hover .fb-cchip {{ box-shadow:0 2px 8px rgba(20,33,74,.25); }}
.fb-rec-item .fb-cchip {{ display:inline-block; min-width:200px; padding:4px 14px; text-align:center; text-transform:uppercase;
    font-size:11px; letter-spacing:.4px; }}
.fb-rec-item .de {{ font-size:14px; font-weight:700; color:{P['marino']}; margin-top:8px; }}
.fb-rec-item .de .st {{ color:{P['amarillo']}; font-size:18px; margin-right:6px; }}

/* Anécdotas: una tarjeta por valor; el comentario se despliega al pasar el cursor */
.fb-valores {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(300px, 1fr)); gap:22px; margin-top:12px; }}
.fb-valor {{ position:relative; background:{P['blanco']}; border:1px solid #E3E8F0; border-radius:14px;
    box-shadow:0 2px 10px rgba(20,33,74,.06); padding:22px 22px 20px; }}
.fb-valor:hover, .fb-valor:focus-within {{ z-index:20; }}
.fb-vcab {{ display:flex; align-items:center; gap:14px; }}
.fb-vcab .t {{ font-size:19px; font-weight:700; color:{P['marino']}; line-height:1.2; }}
.fb-vicono {{ flex:0 0 58px; width:58px; height:58px; border-radius:50%; display:block;
    filter:drop-shadow(0 2px 4px rgba(20,33,74,.12)); }}
.fb-vcal {{ display:flex; align-items:center; gap:8px; font-size:13px; color:{P['gris_texto']}; margin:14px 0 12px; }}
.fb-vcal b {{ font-size:16px; color:{P['marino']}; }}
.fb-vquien {{ background:{SOMBREADO}; border-radius:8px; padding:14px 16px; }}
.fb-vquien .q {{ display:flex; align-items:center; gap:10px; font-size:15px; color:{P['marino']}; }}
.fb-vquien .d {{ font-size:13px; color:{P['gris_texto']}; margin-top:10px; line-height:1.5; }}
.fb-vbtns {{ display:flex; gap:10px; margin-top:18px; flex-wrap:wrap; }}
.fb-vbtn {{ position:relative; flex:1 1 0; text-align:center; border:1.5px solid {P['marino']}; border-radius:999px;
    padding:8px 12px; font-size:13px; color:{P['marino']}; cursor:default; white-space:nowrap; outline:none;
    transition:background .15s, color .15s; }}
.fb-vbtn:hover, .fb-vbtn:focus {{ background:{P['marino']}; color:#FFFFFF; }}
.fb-vpop {{ position:absolute; top:calc(100% + 12px); left:50%; width:270px; transform:translate(-50%, -4px);
    background:#FFFFFF; border-radius:8px; box-shadow:0 6px 20px rgba(20,33,74,.18); padding:16px 18px;
    text-align:left; white-space:normal; font-size:14px; line-height:1.5; color:{P['marino']};
    opacity:0; visibility:hidden; transition:opacity .2s, transform .2s; z-index:30; }}
.fb-vpop b {{ display:block; font-size:15px; font-weight:700; border-left:3px solid; padding-left:8px;
    margin-bottom:8px; line-height:1.1; }}
.fb-vbtn:hover .fb-vpop, .fb-vbtn:focus .fb-vpop {{ opacity:1; visibility:visible; transform:translate(-50%, 0); }}

/* Respuestas del quarterly en My results: línea gris a la izquierda, circulito y título en cursiva */
.fb-qresp {{ border-left:6px solid #E4E7EE; padding:6px 0 6px 22px; margin:16px 0; }}
.fb-qresp .cab {{ display:flex; align-items:center; gap:12px; flex-wrap:wrap; }}
.fb-qresp .n {{ flex:0 0 30px; height:30px; border-radius:50%; background:{P['marino']}; color:#FFFFFF;
    display:flex; align-items:center; justify-content:center; font-size:14px; font-weight:700; }}
.fb-qresp i {{ font-size:17px; font-weight:700; color:{P['marino']}; }}
.fb-qresp .txt {{ font-size:15px; line-height:1.55; margin-top:10px; }}

/* Feedback que di: lista separada con líneas, sin viñetas */
.fb-dados {{ list-style:none; padding:0; margin:10px 0 0; }}
.fb-dados li {{ position:relative; padding:12px 0 14px; border-bottom:1px solid #EEF1F5; }}
.fb-dados li:last-child {{ border-bottom:none; }}
.fb-dados .cab {{ display:flex; align-items:baseline; gap:10px; flex-wrap:wrap; font-size:15px; }}
.fb-dados .tipo {{ font-size:12px; letter-spacing:.8px; text-transform:uppercase; color:{P['azul']}; }}
.fb-dados .fecha {{ font-size:13px; color:{P['gris_texto']}; margin-left:auto; }}
.fb-dados .det {{ display:flex; gap:6px; flex-wrap:wrap; margin-top:8px; }}

/* Gráfica de avance al pasar el cursor por el trimestre actual */
.st-key-qcard_actual {{ position:relative !important; overflow:visible !important; cursor:default; }}
.st-key-qcard_actual [data-testid="stElementContainer"]:has(.fb-qgraf),
.st-key-qcard_actual [data-testid="stMarkdownContainer"]:has(.fb-qgraf),
.st-key-qcard_actual [data-testid="stMarkdown"]:has(.fb-qgraf) {{ position:static !important; }}
.fb-qgraf {{ display:none; position:absolute; top:0; right:calc(100% + 14px); width:330px; background:#FFFFFF;
    border-radius:12px; box-shadow:0 8px 26px rgba(20,33,74,.18); padding:14px 16px 8px; z-index:50;
    pointer-events:none; animation:fb-aparece .2s ease; }}
.fb-qgraf b {{ display:block; font-size:15px; color:{P['marino']}; }}
.fb-qgraf span {{ display:block; font-size:12px; color:{P['gris_texto']}; margin-bottom:4px; }}
.st-key-qcard_actual:hover .fb-qgraf {{ display:block; }}
@keyframes fb-aparece {{ from {{ opacity:0; transform:translateX(6px); }} to {{ opacity:1; transform:none; }} }}

/* Proyectos */
[class*="st-key-proylista_"] {{ gap:22px !important; margin-top:16px; padding-bottom:6px; }}
[class*="st-key-proylista_"] [data-testid="stHorizontalBlock"] {{ align-items:stretch; }}
[class*="st-key-proylista_"] [data-testid="stColumn"] > div,
[class*="st-key-proylista_"] [data-testid="stColumn"] > div > [data-testid="stLayoutWrapper"] {{ height:100%; }}
[class*="st-key-proycard_"] {{ position:relative; height:100%; background:{P['blanco']}; border:none; border-radius:14px;
    box-shadow:{SOMBRA}; padding:20px 22px; gap:12px !important; transition:transform .15s; }}
[class*="st-key-proycard_"]:hover {{ transform:translateY(-2px); }}
[class*="st-key-proycard_"]:has([class*="st-key-proyabrir_"] button:focus-visible) {{ outline:2px solid {P['marino']};
    outline-offset:3px; }}
/* Botón invisible que cubre la tarjeta: picarle en cualquier parte abre el proyecto */
[class*="st-key-proyabrir_"], [class*="st-key-kpiabrir_"] {{ position:absolute !important; inset:0; z-index:1;
    width:100% !important; height:100% !important; }}
[class*="st-key-proyabrir_"] *, [class*="st-key-kpiabrir_"] * {{ width:100% !important; height:100% !important; }}
[class*="st-key-proyabrir_"] button, [class*="st-key-kpiabrir_"] button {{ opacity:0; cursor:pointer; }}
/* Editar y borrar van encima de ese botón, en la misma línea que el equipo (en el celular, abajo) */
[class*="st-key-proyacc_"] {{ position:relative; z-index:2; margin-top:auto; }}
[class*="st-key-proyacc_"] button {{ padding:4px 12px !important; min-height:32px; }}
[class*="st-key-proyacc_"] button p {{ font-size:13px !important; }}
@media (min-width:1000px) {{
    [class*="st-key-proycard_"] > div:has([class*="st-key-proyacc_"]), [class*="st-key-proycard_"] > [class*="st-key-proyacc_"] {{
        position:absolute; right:22px; bottom:20px; width:auto !important; z-index:2; }}
    [class*="st-key-proycard_"]:has([class*="st-key-proyacc_"]) .eq {{ flex-wrap:nowrap; padding-right:196px; min-height:40px; }}
}}
/* Streamlit le resta espacio abajo a cada texto; aquí dejaría el contenido pegado al borde */
[class*="st-key-proycard_"] [data-testid="stMarkdownContainer"], [class*="st-key-kpi_hr"] [data-testid="stMarkdownContainer"],
[data-testid="stMarkdownContainer"]:has(> .fb-pdet) {{ margin-bottom:0 !important; }}
[class*="st-key-proycard_"] > div:has(.fb-proy), [class*="st-key-proycard_"] div:has(> .fb-proy),
[class*="st-key-proycard_"] div:has(> div > .fb-proy) {{ flex:1 1 auto; }}
.fb-proy {{ display:flex; flex-direction:column; gap:10px; }}
.fb-proy .cab {{ display:flex; align-items:center; gap:14px; }}
.fb-proy .cab .t {{ flex:1; min-width:0; }}
.fb-proy .cab b {{ display:block; font-size:17px; color:{P['marino']}; line-height:1.25; }}
.fb-proy .cab .t span {{ font-size:13px; color:{P['gris_texto']}; }}
.fb-plogo {{ flex:0 0 auto; border-radius:12px; object-fit:contain; background:#FFFFFF; border:1px solid #E3E8F0; }}
.fb-plogo.ini {{ display:flex; align-items:center; justify-content:center; background:{SOMBREADO}; border:none;
    color:{P['marino']}; font-weight:700; }}
.fb-proy .fechas {{ font-size:13px; color:{P['marino']}; background:{SOMBREADO}; border-radius:6px; padding:6px 10px;
    align-self:flex-start; }}
.fb-proy .desc {{ font-size:14px; line-height:1.5; color:{P['marino']}; display:-webkit-box; -webkit-line-clamp:3;
    -webkit-box-orient:vertical; overflow:hidden; }}
.fb-proy .eq {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; margin-top:auto; padding-top:6px;
    border-top:1px solid #EEF1F5; font-size:13px; color:{P['gris_texto']}; }}
.fb-proy .avs {{ display:flex; }}
.fb-proy .fb-av {{ border:2px solid #FFFFFF; margin-left:-6px; }}
.fb-proy .fb-av:first-child {{ margin-left:0; }}
.fb-proy .avs {{ flex:0 0 auto; }}
/* Ventana con toda la información del proyecto */
[data-testid="stDialog"] > div:has(.fb-pdet) {{ max-width:820px !important; margin-left:auto; margin-right:auto; }}
.fb-pdet .cab {{ display:flex; align-items:center; gap:18px; margin-bottom:18px; }}
.fb-pdet .cab .t {{ flex:1; min-width:0; }}
.fb-pdet .cab b {{ display:block; font-size:24px; line-height:1.2; color:{P['marino']}; }}
.fb-pdet .cab .t span {{ font-size:15px; color:{P['gris_texto']}; }}
.fb-pdet .datos {{ display:flex; flex-wrap:wrap; gap:12px 36px; background:{SOMBREADO}; border-radius:10px;
    padding:14px 18px; font-size:15px; }}
.fb-pdet small {{ display:block; font-size:12px; color:{P['gris_texto']}; margin-bottom:2px; }}
.fb-pdet h5 {{ font-size:16px; font-weight:700; color:{P['marino']}; margin:22px 0 8px; padding:0; }}
.fb-pdet .desc {{ font-size:15px; line-height:1.6; white-space:pre-line; }}
.fb-pdet .gente {{ display:grid; grid-template-columns:repeat(auto-fill, minmax(270px, 1fr)); gap:16px 20px; }}
.fb-pdet .gente > div {{ display:flex; align-items:center; gap:12px; font-size:15px; line-height:1.3; }}
.fb-pdet .gente small {{ margin:2px 0 0; }}
.fb-chip.no {{ background:#FBE3E3; color:#9B1C1C; }}
.fb-chip.prog {{ background:#E1ECF7; color:#1D5C92; }}

/* Panel HR: cifras y gráfica de avance siempre visible */
[class*="st-key-kpi_hr"] {{ background:{P['blanco']}; box-shadow:0 2px 10px rgba(20,33,74,.08); border-radius:14px;
    padding:16px 18px; gap:4px !important; flex:1 1 0; }}
[class*="st-key-kpi_hr"] .v {{ font-size:30px; font-weight:700; line-height:1; color:{P['marino']}; }}
[class*="st-key-kpi_hr"] .k {{ font-size:13px; color:{P['gris_texto']}; margin-top:4px; }}
/* Tarjeta de Anecdotes en HR: se puede picar */
.st-key-kpi_hrp_anecdotes {{ position:relative; cursor:pointer; transition:background .15s; }}
.st-key-kpi_hrp_anecdotes:hover {{ background:{SOMBREADO}; }}
.st-key-kpi_hrp_anecdotes:has(button:focus-visible) {{ outline:2px solid {P['marino']}; outline-offset:2px; }}
.fb-qgraf.fija {{ display:block; position:static; width:auto; box-shadow:none; padding:0; animation:none; }}

/* Buzón de HR */
.fb-hrsol .campo {{ margin-top:8px; font-size:14px; line-height:1.5; }}
.fb-hrsol .campo small {{ display:block; font-size:11px; letter-spacing:.8px; text-transform:uppercase;
    color:{P['gris_texto']}; }}
.fb-hrsol .nota {{ margin-top:8px; font-size:13px; color:{P['gris_texto']}; font-style:italic; }}

/* Estrellitas de reconocimiento */
.fb-estrellas {{ color:{P['amarillo']}; font-size:20px; letter-spacing:2px; white-space:nowrap; }}
.fb-estrellas i {{ color:#C9D1DD; font-style:normal; }}
.fb-estrellas .mas {{ font-size:13px; color:{P['gris_texto']}; letter-spacing:0; margin-left:4px; }}
.fb-star-fila {{ display:grid; grid-template-columns: 34px 1fr auto 40px; align-items:center; gap:12px; padding:9px 0;
    border-top:1px solid #E8ECF2; }}
.fb-star-fila:first-child {{ border-top:none; }}
.fb-star-fila .pos {{ font-weight:700; color:{P['gris_texto']}; font-size:14px; }}
.fb-star-fila .n {{ font-size:22px; font-weight:700; text-align:right; }}
.fb-star-fila.yo {{ background:#FFF8E1; border-radius:8px; padding-left:8px; padding-right:8px; }}

/* Indicador de avance del quarterly: 5 segmentos con los colores de las franjas */
.fb-avance {{ display:flex; align-items:center; gap:14px; margin: 8px 0 4px; }}
.fb-avance .seg {{ display:flex; gap:6px; flex:1; }}
.fb-avance .seg span {{ flex:1; height:10px; border-radius:999px; background:#E9EDF3; transition: background .3s; }}
.fb-avance .t {{ font-size:14px; font-weight:700; white-space:nowrap; }}
.fb-preg .n.ok {{ background:{P['marino']}; color:{P['blanco']}; }}

/* Career path: siguiente rol, barra de pasos Intern → Director y letras SMART */
.fb-sigrol {{ display:flex; flex-direction:column; gap:6px; }}
.fb-sigrol span {{ font-weight:700; font-size:15px; color:{P['marino']}; }}
.fb-sigrol b {{ font-size:26px; color:{P['naranja']}; line-height:1.15; padding-top:2px; }}
.fb-pasos {{ display:flex; gap:5px; margin-top:18px; }}
.fb-pasos span {{ flex:1; height:10px; border-radius:999px; background:#E9EDF3; }}
.fb-pasos span {{ box-sizing:border-box; }}
.fb-pasos span.meta {{ border:2px solid; }}
.fb-leyenda {{ display:flex; gap:22px; flex-wrap:wrap; font-size:13px; color:{P['gris_texto']}; margin-top:8px; }}
.fb-leyenda span {{ display:inline-flex; align-items:center; gap:8px; }}
.fb-leyenda i {{ display:inline-block; width:22px; height:10px; border-radius:999px; box-sizing:border-box; }}
.fb-leyenda b {{ color:{P['marino']}; font-weight:700; }}
.fb-pasos-t {{ display:flex; justify-content:space-between; font-size:12px; color:{P['gris_texto']}; margin-top:4px; }}
.fb-meta-rol {{ border-left:3px solid {P['naranja']}; padding:2px 0 2px 14px; margin:14px 0 6px; font-size:16px; }}
.fb-meta-rol span {{ display:block; font-size:12px; font-weight:700; letter-spacing:1px; text-transform:uppercase;
    color:{P['naranja']}; margin-bottom:2px; }}
.fb-smart {{ text-align:center; }}
.fb-smart b {{ display:flex; width:40px; height:40px; margin:0 auto 6px; border-radius:50%; background:{P['marino']};
    color:{P['blanco']}; align-items:center; justify-content:center; font-size:18px; }}
.fb-smart span {{ display:block; font-weight:700; font-size:14px; }}
.fb-smart small {{ display:block; font-size:12px; color:{P['gris_texto']}; line-height:1.3; margin-top:2px; }}
/* Pestañas del plan sin borde extra: la tarjeta va dentro */
[class*="st-key-tarjeta_yo"], [class*="st-key-tarjeta_competencias"], [class*="st-key-tarjeta_metas"],
[class*="st-key-tarjeta_cierre"] {{ margin-top: 4px; }}

/* Calificación en círculo (tabla por feedback) */
.fb-cal {{ display:inline-flex; width:30px; height:30px; border-radius:50%; align-items:center; justify-content:center;
    font-weight:700; font-size:14px; color:{P['blanco']}; }}
.fb-tabla td, .fb-tabla th {{ text-align:center !important; vertical-align:middle !important; }}
.fb-tabla td:first-child, .fb-tabla th:first-child {{ text-align:left !important; }}
.fb-tabla th {{ white-space:normal !important; font-size:13px; line-height:1.25; }}
.fb-tabla tr.prom td {{ background:#EDF1F8 !important; font-weight:700; }}

/* Texto citado del feedback */
.fb-cita {{ border-left:3px solid {P['gris_linea']}; padding:4px 0 4px 12px; margin:6px 0 10px; font-size:15px; }}
.fb-cita.bien {{ border-left-color:{VERDE_TXT}; }}
.fb-cita.mejorar {{ border-left-color:{CAFE_TXT}; }}
.fb-cita b {{ display:block; font-size:12px; letter-spacing:.5px; text-transform:uppercase; margin-bottom:2px; }}
"""


def aplicar_estilo() -> None:
    npna.aplicar_estilo()
    st.markdown(f"<style>{CSS_APP}\n{css_colores_competencias()}</style>", unsafe_allow_html=True)


def html(s: str) -> None:
    """Muestra HTML (quita la sangría para que Markdown no lo tome como código)."""
    npna._html(s)


# ---------------------------------------------------------------------------
# Personas y fechas
# ---------------------------------------------------------------------------
def usuario() -> dict:
    correo = st.session_state.correo
    return EMPLEADOS.get(correo, {"correo": correo, "nombre": nombre(correo), "puesto": "", "rol": ""})


def actualizar_directorio() -> None:
    """Junta el directorio: config.json + quien ya entró con su cuenta de Google + lo que asignó HR."""
    nuevo = {e["correo"]: dict(e) for e in CONFIG["empleados"]}
    for correo, cuenta in almacen.cuentas().items():
        nuevo.setdefault(correo, {"correo": correo, "nombre": cuenta["nombre"], "puesto": "", "rol": ""})
        nuevo[correo]["foto"] = cuenta["foto"]
    for correo, registro in almacen.directorio().items():
        nuevo[correo] = {**nuevo.get(correo, {}), **registro}
    # Se actualiza el mismo diccionario (sin vaciarlo) porque lo comparten todas las sesiones
    EMPLEADOS.update(nuevo)
    for correo in [c for c in list(EMPLEADOS) if c not in nuevo]:
        EMPLEADOS.pop(correo, None)


def login_google_activo() -> bool:
    """¿Hay login con Google configurado en los Secrets ([auth])?"""
    try:
        return "auth" in st.secrets
    except Exception:
        return False


def correo_npna(cuenta: dict) -> str | None:
    """El correo de la cuenta de Google si es de NPNA; si no, None.
    Revisa tres cosas: que termine en @npna.com, que Google lo marque como verificado y que la
    cuenta pertenezca al Google Workspace de npna.com (dato "hd", que solo pone Google)."""
    correo = str(cuenta.get("email") or "").strip().lower()
    verificado = str(cuenta.get("email_verified")).lower() == "true"
    workspace = str(cuenta.get("hd") or "").strip().lower()
    if DOMINIO and correo.endswith("@" + DOMINIO) and verificado and workspace == DOMINIO:
        return correo
    return None


def cerrar_sesion() -> None:
    st.session_state.clear()
    if login_google_activo():
        st.logout()
    else:
        st.rerun()


def nombre(correo: str) -> str:
    if correo in EMPLEADOS and EMPLEADOS[correo].get("nombre"):
        return EMPLEADOS[correo]["nombre"]
    # Si no está en el directorio, arma el nombre con el correo: valeria.torres@… → Valeria Torres
    return " ".join(x.capitalize() for x in correo.split("@")[0].replace("_", ".").split(".") if x)


def iniciales(correo: str) -> str:
    return "".join(p[0] for p in nombre(correo).split()[:2]).upper()


def foto_segura(url) -> str:
    """El enlace a la foto, solo si de verdad es de Google (se escribe tal cual en la página)."""
    url = str(url or "")
    return url if re.fullmatch(r"https://[a-z0-9.-]+\.googleusercontent\.com/[\w./=-]+", url) else ""


def foto(correo: str) -> str:
    """Enlace a la foto de Google de la persona, o "" si todavía no ha entrado con su cuenta."""
    return foto_segura(EMPLEADOS.get(correo, {}).get("foto"))


def avatar(correo: str, tam: int = 40, oscuro: bool = True, titulo: str = "") -> str:
    """Círculo con la foto de Google. Debajo van las iniciales: se ven si no hay foto o si no carga."""
    img = f'<img src="{foto(correo)}" alt="" referrerpolicy="no-referrer">' if foto(correo) else ""
    return (f'<span class="fb-av{" oscuro" if oscuro else ""}" title="{escape(titulo or nombre(correo))}" '
            f'style="width:{tam}px;height:{tam}px;font-size:{round(tam * .38)}px">{escape(iniciales(correo))}{img}</span>')


def primer_nombre(correo: str) -> str:
    return nombre(correo).split()[0]


def puesto(correo: str) -> str:
    return EMPLEADOS.get(correo, {}).get("puesto", "")


def etiqueta_persona(correo: str) -> str:
    """'Sofía Ramírez · Consultant, Strategy' (para los selectores)."""
    return f"{nombre(correo)} · {puesto(correo)}" if puesto(correo) else nombre(correo)


# ---------------------------------------------------------------------------
# Roles: persona, líder (registra proyectos) y HR. En el demo se puede "ver como" otro rol.
# ---------------------------------------------------------------------------
HR: set[str] = {c.lower() for c in CONFIG.get("hr", [])}
LIDERES_EXTRA: set[str] = {c.lower() for c in CONFIG.get("lideres_extra", [])}
VISTAS_DEMO = ["Employee", "Leader", "HR"]
_NIVELES_LIDER = ("Manager", "Sr. Manager", "Director")


def tiene_acceso_hr(correo: str) -> bool:
    """Lo que asignó HR en la página; si no ha asignado nada, la lista "hr" de config.json."""
    return bool(EMPLEADOS.get(correo, {}).get("hr", correo in HR))


def es_lider_extra(correo: str) -> bool:
    """Puede registrar proyectos aunque su rol sea menor a Manager I."""
    return bool(EMPLEADOS.get(correo, {}).get("lider", correo in LIDERES_EXTRA))


def rol_es_lider(rol: str) -> bool:
    return rol.startswith(_NIVELES_LIDER)


def _vista_demo() -> str | None:
    # Fuera del modo demo nadie puede "verse como" HR o líder
    return st.session_state.get("vista_demo") if almacen.modo_demo() else None


def es_hr() -> bool:
    """¿La persona que entró ve la página de HR?"""
    vista = _vista_demo()
    return vista == "HR" if vista else tiene_acceso_hr(st.session_state.correo)


def es_lider() -> bool:
    """¿Puede registrar proyectos? (Manager I en adelante, HR o con permiso de HR)."""
    vista = _vista_demo()
    if vista:
        return vista in ("Leader", "HR")
    yo = st.session_state.correo
    return tiene_acceso_hr(yo) or es_lider_extra(yo) or rol_es_lider(rol_de(yo))


def colegas(excepto: str) -> list[str]:
    return [c for c in EMPLEADOS if c != excepto]


def leer_fecha(texto: str) -> datetime:
    return datetime.strptime(texto, "%Y-%m-%d %H:%M")


def fecha_bonita(texto: str) -> str:
    f = leer_fecha(texto)
    return f"{f:%b} {f.day}, {f.year}"


def trimestre_de(texto: str) -> str:
    f = leer_fecha(texto)
    return f"Q{(f.month - 1) // 3 + 1} {f.year}"


def trimestres_disponibles() -> list[str]:
    """Del trimestre siguiente hacia atrás, 6 trimestres (el actual queda preseleccionado)."""
    hoy = datetime.now(almacen.ZONA)
    q, a = (hoy.month - 1) // 3 + 1, hoy.year
    q, a = (1, a + 1) if q == 4 else (q + 1, a)
    lista = []
    for _ in range(6):
        lista.append(f"Q{q} {a}")
        q, a = (4, a - 1) if q == 1 else (q - 1, a)
    return lista


def trimestre_actual() -> str:
    return trimestres_disponibles()[1]


def color_calif(valor: float) -> str:
    """Verde si supera expectativas, azul marino si cumple, rojo teja si está por debajo."""
    if valor >= 3.5:
        return P["verde"]
    if valor >= 2.5:
        return P["marino"]
    return P["rojo_teja"]


def circulo_calif(valor: float | None) -> str:
    if valor is None:
        return f'<span style="color:{P["gris_suave"]}">–</span>'
    texto = f"{valor:.1f}" if valor % 1 else f"{int(valor)}"
    return f'<span class="fb-cal" style="background:{color_calif(valor)}">{texto}</span>'


# ---------------------------------------------------------------------------
# Borrar los datos de prueba (solo modo demo)
# ---------------------------------------------------------------------------
def _borrar_pruebas() -> None:
    if not almacen.modo_demo():      # fuera del demo esto borraría feedback real
        return
    almacen.reiniciar_demo()
    # Olvida lo que quedó escrito en los formularios; conserva quién entró y qué vista eligió
    for clave in [c for c in st.session_state if c not in ("correo", "correo_real", "vista_demo")]:
        del st.session_state[clave]
    st.toast("Test data deleted. Only the sample data is left.", icon=":material/check_circle:")


def boton_borrar_pruebas() -> None:
    """Va en el menú del avatar. Pide confirmación ahí mismo (una ventana aparte quedaría tapada por el menú)."""
    if not st.session_state.get("confirmar_borrar"):
        st.caption("Demo only: deletes what was added while testing and keeps the sample data.")
        st.button("Delete test data", icon=":material/delete:", type="secondary", width="stretch", key="borrar_pedir",
                  on_click=lambda: st.session_state.update(confirmar_borrar=True))
        return
    st.markdown("**Delete test data?**")
    st.caption("This deletes everything anyone added or changed while testing: feedback, requests, career plans, "
               "projects, requests to HR and directory changes. The sample data goes back to how it was at the "
               "start. This can't be undone.")
    a, b = st.columns(2, gap="small")
    a.button("Cancel", key="borrar_no", type="secondary", width="stretch",
             on_click=lambda: st.session_state.update(confirmar_borrar=False))
    b.button("Yes, delete", key="borrar_si", type="primary", width="stretch", on_click=_borrar_pruebas)


# ---------------------------------------------------------------------------
# Barra superior (logo + navegación + usuario)
# ---------------------------------------------------------------------------
def barra_superior(actual: str) -> None:
    with st.container(key="barra"):
        izq, der = st.columns([0.9, 2.9], vertical_alignment="center")
        with izq:
            html(f'<div class="fb-marca">{npna.logo_npna(30)}<span class="sep"></span>'
                 f'<span class="t">Feedback</span></div>')
        with der:
            pendientes = len(solicitudes_para(st.session_state.correo))
            ligas = [("inicio", "Home", 0.75), ("dar", "Give feedback", 1.2),
                     ("pedir", f"Requests ({pendientes})" if pendientes else "Requests", 1.1),
                     ("resultados", "My results", 1.05), ("carrera", "Career path", 1.1)]
            if es_lider():
                ligas.append(("proyectos", "Projects", 0.95))
            if es_hr():
                ligas.append(("hr", "HR", 0.6))
            cols = st.columns([a for _, _, a in ligas] + [0.4], vertical_alignment="center", gap="small")
            for col, (clave, texto, _) in zip(cols, ligas):
                with col, st.container(key=f"nav_{'on_' if clave == actual else ''}{clave}"):
                    st.page_link(PAGINAS[clave], label=texto)
            with cols[-1], st.container(key="avatar"):
                yo = st.session_state.correo
                if foto(yo):   # la foto tapa las iniciales del botón; si no carga, se siguen viendo
                    html(f'<style>.st-key-avatar button::after {{ content:""; position:absolute; inset:0; pointer-events:none; '
                         f'border-radius:50%; background:url("{foto(yo)}") center/cover; }}</style>')
                with st.popover(iniciales(yo)):
                    html(f'<div style="margin-bottom:10px">{avatar(yo, 56)}</div>')
                    st.markdown(f"**{nombre(yo)}**  \n{puesto(yo)}  \n:gray[{yo}]")
                    if st.button("Sign out", icon=":material/logout:", width="stretch"):
                        cerrar_sesion()
                    if not almacen.modo_demo():
                        return
                    st.divider()
                    # Solo demo: entrar como otra persona del directorio para probar
                    reales = [st.session_state.get("correo_real", yo)]
                    opciones = reales + [c for c in EMPLEADOS if c not in reales]
                    st.session_state._actuar_w = yo
                    st.selectbox("Act as (demo)", opciones, format_func=nombre, key="_actuar_w",
                                 on_change=lambda: st.session_state.update(correo=st.session_state._actuar_w),
                                 help="Demo only: use the app as someone else from the directory. "
                                      "The first option is you.")
                    # Se guarda en "vista_demo" (no en la llave del widget) para que no se pierda al
                    # cambiar de página: Streamlit trata el widget de cada página como uno distinto.
                    st.session_state._vista_w = st.session_state.get("vista_demo")
                    st.segmented_control("View as (demo)", VISTAS_DEMO, key="_vista_w",
                                         on_change=lambda: st.session_state.update(
                                             vista_demo=st.session_state._vista_w),
                                         help="Demo only: see the app as an employee, a leader or HR. "
                                              "Clear it to go back to your real role.")
                    boton_borrar_pruebas()


def aviso(texto: str) -> None:
    """Banner azul claro para avisos (ej. 'Estás respondiendo la solicitud de...')."""
    html(f'<div class="fb-aviso"><span>{texto}</span></div>')


def pie() -> None:
    """Pie de página web: logo, descripción, ayuda y leyenda legal."""
    html(f'''<div class="fb-pie"><div class="in">
        <div class="col">{npna.logo_npna(30, color_texto=P['blanco'])}
            <p style="margin-top:12px">Feedback platform · Draft for review</p></div>
        <div class="col"><b>Feedback types</b><p>Recognition</p><p>Anecdote</p><p>Quarterly check-in</p></div>
        <div class="col"><b>Need help?</b><p>Talk to your manager or the HR team.</p></div>
        </div><div class="legal">© 2026 NPNA. All rights reserved. Private and Confidential.</div></div>''')


def aviso_exito() -> None:
    """Muestra el mensaje que dejó la acción anterior (ej. 'Recognition sent')."""
    msg = st.session_state.pop("mensaje_ok", None)
    if msg:
        st.success(msg, icon=":material/check_circle:")


def ir_a_dar_feedback(tipo: str, para: str | None = None, solicitud: dict | None = None) -> None:
    """Abre 'Give feedback' con el tipo (y la persona) ya elegidos."""
    st.session_state.fb_tipo = TIPOS[tipo]["nombre"]
    if para:
        st.session_state.fb_para = para
    st.session_state.solicitud_activa = solicitud["id"] if solicitud else None
    if solicitud and solicitud.get("trimestre"):
        st.session_state.q_trimestre_pref = solicitud["trimestre"]
    st.switch_page(PAGINAS["dar"])


# ---------------------------------------------------------------------------
# Consultas sobre los datos
# ---------------------------------------------------------------------------
def solicitudes_para(correo: str) -> list[dict]:
    datos = almacen.cargar()
    # Solo Anecdote y Quarterly se piden; Recognition no lleva solicitudes.
    return [s for s in datos["solicitudes"] if s["para"] == correo and s["estado"] == "pendiente"
            and s["tipo"] in TIPOS_SOLICITUD]


def recibido(correo: str, tipo: str | None = None) -> list[dict]:
    datos = almacen.cargar()
    lista = [f for f in datos["feedback"] if f["para"] == correo and (tipo is None or f["tipo"] == tipo)]
    return sorted(lista, key=lambda f: f["fecha"], reverse=True)


def promedios(anecdotas: list[dict]) -> dict[str, tuple[float | None, int]]:
    """Promedio 1-5 por competencia con todas las calificaciones recibidas.
    Devuelve {competencia: (promedio o None, número de calificaciones)}."""
    calif: dict[str, list[int]] = {c: [] for c in COMPETENCIAS}
    for f in anecdotas:
        for it in f.get("items", []):
            if it.get("calificacion"):
                calif.setdefault(it["competencia"], []).append(it["calificacion"])
    return {c: ((sum(v) / len(v)) if v else None, len(v)) for c, v in calif.items()}


def promedio_general(anecdotas: list[dict]) -> float | None:
    todas = [it["calificacion"] for f in anecdotas for it in f.get("items", []) if it.get("calificacion")]
    return sum(todas) / len(todas) if todas else None


def texto_escala() -> str:
    """Markdown con la escala 1-5 (para los íconos "?")."""
    return "\n".join(f"- **{v} · {ESCALA[v]}**: {ESCALA_DETALLE.get(v, '')}" for v in ESCALA)


def rol_sugerido(puesto_txt: str) -> str:
    """Rol del Progression Framework más probable según el puesto del directorio."""
    p = puesto_txt.lower()
    for clave, rol in [("intern", "Intern"), ("director", "Director"), ("senior manager", "Sr. Manager"),
                       ("manager", "Manager I"), ("lead", "Manager I"), ("senior", "Sr. Associate I"),
                       ("analyst", "Associate I")]:
        if clave in p:
            return rol
    return "Associate II"


def rol_de(correo: str) -> str:
    """Rol de la persona: el del directorio (lo asigna HR) o, si no tiene, el sugerido por su puesto.
    No se toma del Career path: el rol da permisos, así que nadie puede elegir el suyo."""
    return EMPLEADOS.get(correo, {}).get("rol") or rol_sugerido(puesto(correo))


def familia_de(rol: str) -> str:
    return next(r["familia"] for r in PROGRESION["roles"] if r["rol"] == rol)


def ayuda_valores(key: str, intro: str = "") -> None:
    """Ícono "?": qué es cada competencia (Competencies & Behaviors Handbook),
    qué se observa para calificarla en el rol de la persona y la escala 1-5."""
    with st.popover("", icon=":material/help:", type="tertiary", key=key,
                    help="What does each competency mean and how is it rated?"):
        if intro:
            st.markdown(intro)
        familia = familia_de(rol_de(st.session_state.correo))
        comps = PROGRESION["familias"][familia]["competencias"]
        t_comp, t_escala = st.tabs(["Competencies", "Rating scale"])
        with t_comp:
            st.caption(f"Definitions from the Competencies & Behaviors Handbook. "
                       f"Behaviors shown for your role family: **{familia}**.")
            for c in COMPETENCIAS:
                with st.expander(c):
                    st.markdown(DESCRIPCION[c])
                    st.markdown("**What we look for when rating it**")
                    st.markdown("\n".join(f"- {x}" for x in comps[c][1:]))
        with t_escala:
            st.caption("Each competency is rated against what's expected for the person's role and level. "
                       "3 means they meet it.")
            for v in ESCALA:
                st.markdown(f"**{v} · {ESCALA[v]}**  \n:gray[{ESCALA_DETALLE.get(v, '')}]")


def titulo_con_ayuda(etiqueta: str, titulo: str, key: str, intro: str = "", solo_texto: bool = False) -> None:
    """Etiqueta + título de tarjeta con el ícono "?" a la derecha. Con solo_texto=True el "?" muestra
    únicamente el texto de intro (sin las pestañas de competencias y escala)."""
    a, b = st.columns([12, 1], vertical_alignment="top")
    with a:
        eti = f'<div class="fb-etiqueta">{etiqueta}</div>' if etiqueta else ""
        html(f'{eti}<p class="fb-titulo chico">{titulo}</p>')
    with b:
        if solo_texto:
            with st.popover("", icon=":material/help:", type="tertiary", key=key):
                st.markdown(intro)
        else:
            ayuda_valores(key, intro)


# ---------------------------------------------------------------------------
# Estrellitas de reconocimiento: cada Recognition recibido = 1 estrella
# ---------------------------------------------------------------------------
def estrellas_html(n: int, maximo: int = 10) -> str:
    llenas = "★" * min(n, maximo)
    extra = f'<span class="mas">+{n - maximo}</span>' if n > maximo else ""
    return f'<span class="fb-estrellas">{llenas or "<i>☆</i>"}{extra}</span>'


# ---------------------------------------------------------------------------
# Gráfica "Average by competency": barra = promedio, puntos = cada calificación
# ---------------------------------------------------------------------------
def tabla_calificaciones(anecdotas: list[dict]):
    """Una fila por calificación recibida (para la gráfica)."""
    import pandas as pd

    filas = []
    for f in anecdotas:
        for it in f.get("items", []):
            if not it.get("calificacion"):
                continue
            texto = " · ".join(t for t in [
                f"What went well: {it['bien']}" if it.get("bien") else "",
                f"What to improve: {it['mejorar']}" if it.get("mejorar") else ""] if t)
            filas.append({
                "id": f"{f['id']}|{it['competencia']}", "competencia": it["competencia"],
                "calificacion": it["calificacion"],
                "valor": f"{it['calificacion']} · {ESCALA[it['calificacion']]}",
                "periodo": trimestre_de(f["fecha"]), "fecha": fecha_bonita(f["fecha"]),
                "de": nombre(f["de"]),
                "anecdota": texto if len(texto) <= 220 else texto[:217] + "…",
            })
    return pd.DataFrame(filas)


def grafica_competencias(anecdotas: list[dict], key: str):
    """Barra horizontal por competencia con el promedio y, encima, cada calificación
    individual como un punto semitransparente. Al pasar el cursor se ve el detalle;
    al hacer clic se selecciona (la página muestra la anécdota completa)."""
    import altair as alt
    import pandas as pd

    cal = tabla_calificaciones(anecdotas)
    prom = []
    for c in COMPETENCIAS:
        v = cal.loc[cal["competencia"] == c, "calificacion"] if not cal.empty else []
        n = len(v)
        prom.append({"competencia": c, "base": 1, "fin": 5,
                     "promedio": float(v.mean()) if n else None, "n": n,
                     "etiqueta": f"{v.mean():.1f}" if n else "–",
                     "color": color_calif(v.mean()) if n else P["gris_suave"],
                     "ratings": f"{n} rating{'s' if n != 1 else ''}"})
    prom = pd.DataFrame(prom)

    # Separa un poco los puntos que tienen el mismo valor para que se vean todos
    if not cal.empty:
        cal["k"] = cal.groupby(["competencia", "calificacion"]).cumcount()
        cal["x"] = cal["calificacion"] + (cal["k"] - cal.groupby(["competencia", "calificacion"])["k"]
                                          .transform("max") / 2) * 0.09

    y = alt.Y("competencia:N", sort=COMPETENCIAS, title=None,
              axis=alt.Axis(labelFontSize=14, labelFontWeight="bold", labelColor=P["marino"],
                            labelLimit=260, labelPadding=12, ticks=False, domain=False))
    x_esc = alt.Scale(domain=[1, 5.45], nice=False)
    eje_x = alt.Axis(values=[1, 2, 3, 4, 5], format="d", title=None, grid=False, labelFontSize=12,
                     labelColor=P["gris_texto"], domain=False, ticks=False)

    pista = alt.Chart(prom).mark_bar(cornerRadius=11, height=22, color="#E9EDF3").encode(
        y=y, x=alt.X("base:Q", scale=x_esc, axis=eje_x), x2="fin:Q",
        tooltip=[alt.Tooltip("competencia:N", title="Competency"), alt.Tooltip("ratings:N", title="Ratings")])
    # Una capa por competencia para que cada barra lleve su propio degradado
    barras = []
    for comp in COMPETENCIAS:
        c = COLOR_COMP.get(comp, [P["marino"]] * 3)
        degradado = alt.Gradient(gradient="linear", x1=0, x2=1, y1=0, y2=0,
                                 stops=[alt.GradientStop(color=c[0], offset=0),
                                        alt.GradientStop(color=c[1], offset=0.55),
                                        alt.GradientStop(color=c[2], offset=1)])
        barras.append(alt.Chart(prom).transform_filter(
            f"datum.n > 0 && datum.competencia == {comp!r}").mark_bar(
            cornerRadius=11, height=22, color=degradado).encode(
            y=y, x=alt.X("base:Q", scale=x_esc, axis=eje_x), x2="promedio:Q",
            tooltip=[alt.Tooltip("competencia:N", title="Competency"),
                     alt.Tooltip("promedio:Q", title="Average", format=".1f"),
                     alt.Tooltip("ratings:N", title="Ratings")]))
    meta = alt.Chart(pd.DataFrame({"x": [3]})).mark_rule(
        color=P["marino"], strokeDash=[4, 3], strokeWidth=1.5, opacity=0.6).encode(x=alt.X("x:Q", scale=x_esc))
    valor = alt.Chart(prom).mark_text(align="right", fontSize=20, fontWeight="bold", dx=0).encode(
        y=y, x=alt.datum(5.45), text="etiqueta:N", color=alt.Color("color:N", scale=None))
    capas = [pista, *barras, meta, valor]

    if not cal.empty:
        sel = alt.selection_point(name="calificacion", fields=["id"], on="click")
        puntos = alt.Chart(cal).mark_circle(size=190, stroke=P["blanco"], strokeWidth=1.5).encode(
            y=y, x=alt.X("x:Q", scale=x_esc),
            color=alt.Color("competencia:N", legend=None,
                            scale=alt.Scale(domain=COMPETENCIAS, range=[color_comp(c) for c in COMPETENCIAS])),
            opacity=alt.condition(sel, alt.value(0.75), alt.value(0.3)),
            tooltip=[alt.Tooltip("valor:N", title="Rating"), alt.Tooltip("periodo:N", title="Period"),
                     alt.Tooltip("fecha:N", title="Date"), alt.Tooltip("de:N", title="From"),
                     alt.Tooltip("competencia:N", title="Competency"),
                     alt.Tooltip("anecdota:N", title="Anecdote")],
        ).add_params(sel)
        capas.append(puntos)

    grafica = alt.layer(*capas).properties(height=6 * 58).configure_view(stroke=None).configure(
        font="Questrial")
    return st.altair_chart(grafica, key=key, on_select="rerun" if not cal.empty else "ignore",
                           selection_mode="calificacion" if not cal.empty else None,
                           alt="Average rating by competency, with each individual rating as a dot")

def grafica_avance(serie: list[tuple[str, float | None]]) -> str:
    """Gráfica de línea (SVG) con el promedio de cada trimestre; se muestra al pasar el cursor
    por la tarjeta del trimestre actual."""
    W, H, iz, de, ar, ab = 300, 150, 40, 28, 18, 28
    n = len(serie)
    x = lambda i: iz + (W - iz - de) * (i / (n - 1) if n > 1 else 0.5)          # noqa: E731
    y = lambda v: ar + (H - ar - ab) * (5 - v) / 4                               # noqa: E731
    punteada = ' stroke-dasharray="4 3"'
    guias = "".join(f'<line x1="{iz}" x2="{W - de}" y1="{y(v)}" y2="{y(v)}" stroke="#E3E8F0"'
                    f'{punteada if v == 3 else ""}/>'
                    f'<text x="{iz - 8}" y="{y(v) + 4}" text-anchor="end" font-size="10" fill="#8A93A6">{v}</text>'
                    for v in (1, 2, 3, 4, 5))
    pts = [(x(i), y(v), v, q) for i, (q, v) in enumerate(serie) if v is not None]
    linea = (f'<polyline points="{" ".join(f"{a:.1f},{b:.1f}" for a, b, _, _ in pts)}" fill="none" '
             f'stroke="{P["marino"]}" stroke-width="2.5" stroke-linejoin="round"/>' if len(pts) > 1 else "")
    puntos = "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="4.5" fill="{P["marino"]}"/>'
                     f'<text x="{a:.1f}" y="{b - 9:.1f}" text-anchor="middle" font-size="11" font-weight="700" '
                     f'fill="{P["marino"]}">{v:.1f}</text>' for a, b, v, _ in pts)
    etiquetas = "".join(f'<text x="{x(i):.1f}" y="{H - 8}" text-anchor="middle" font-size="10" fill="#595959">'
                        f'{q}</text>' for i, (q, _) in enumerate(serie))
    vacio = ("" if pts else f'<text x="{W / 2}" y="{H / 2}" text-anchor="middle" font-size="12" '
                            f'fill="#8A93A6">No ratings yet</text>')
    return (f'<div class="fb-qgraf"><b>Your progress</b><span>Average rating per quarter</span>'
            f'<svg viewBox="0 0 {W} {H}" width="100%">{guias}{linea}{puntos}{etiquetas}{vacio}</svg></div>')


# ---------------------------------------------------------------------------
# Proyectos: tarjeta con logo, fechas, duración, descripción y equipo
# ---------------------------------------------------------------------------
def _fecha_dia(texto: str | None):
    from datetime import date as _d
    return _d.fromisoformat(texto) if texto else None


def duracion_proyecto(p: dict) -> str:
    """'Mar 2026 – Present · 10 months'."""
    from datetime import date as _d
    ini, fin = _fecha_dia(p.get("inicio")), _fecha_dia(p.get("fin"))
    if not ini:
        return ""
    hasta = fin or _d.today()
    meses = max(1, (hasta.year - ini.year) * 12 + hasta.month - ini.month + (1 if hasta.day >= ini.day else 0))
    texto_fin = f"{fin:%b %Y}" if fin else "Present"
    largo = f"{meses} month{'s' if meses != 1 else ''}" if meses < 12 else (
        f"{meses // 12} yr{'s' if meses // 12 != 1 else ''}" + (f" {meses % 12} mo" if meses % 12 else ""))
    return f"{ini:%b %Y} – {texto_fin} · {largo}"


def logo_proyecto(p: dict, tam: int = 54) -> str:
    """Logo que subió el líder; si no hay, un círculo con las iniciales del cliente."""
    from html import escape as _e
    if p.get("logo"):
        return (f'<img class="fb-plogo" src="{p["logo"]}" alt="{_e(p.get("cliente", ""))}" '
                f'style="width:{tam}px;height:{tam}px">')
    ini = "".join(x[0] for x in (p.get("cliente") or p.get("nombre") or "?").split()[:2]).upper()
    return (f'<span class="fb-plogo ini" style="width:{tam}px;height:{tam}px;font-size:{tam // 3}px">'
            f'{_e(ini)}</span>')


def equipo_de(p: dict) -> list[str]:
    """Todas las personas del proyecto, empezando por quien lo lidera."""
    return [p["lider"]] + [c for c in p.get("equipo", []) if c != p["lider"]]


def chip_proyecto(p: dict) -> str:
    return ('<span class="fb-chip">Finished</span>' if p.get("fin") else '<span class="fb-chip ok">Ongoing</span>')


def tarjeta_proyecto(p: dict) -> str:
    """Contenido de la tarjeta (el fondo y la sombra los pone lista_proyectos)."""
    from html import escape as _e
    equipo = equipo_de(p)
    avatares = "".join(
        avatar(c, 32, oscuro=c == p["lider"], titulo=nombre(c) + (" · Leader" if c == p["lider"] else ""))
        for c in equipo[:4])
    if len(equipo) > 4:   # los demás se ven al abrir el proyecto
        avatares += f'<span class="fb-av" style="width:32px;height:32px;font-size:12px">+{len(equipo) - 4}</span>'
    return (f'<div class="fb-proy"><div class="cab">{logo_proyecto(p)}<div class="t">'
            f'<b>{_e(p.get("nombre", ""))}</b><span>{_e(p.get("cliente", ""))}</span></div>{chip_proyecto(p)}</div>'
            f'<div class="fechas">{duracion_proyecto(p)}</div>'
            f'<div class="desc">{_e(p.get("descripcion", ""))}</div>'
            f'<div class="eq"><div class="avs">{avatares}</div>'
            f'<span>Led by <b>{_e(nombre(p["lider"]))}</b> · <span style="white-space:nowrap">{len(equipo)} people</span></span></div></div>')


@st.dialog("Project details", width="large")
def ventana_proyecto(p: dict) -> None:
    """Toda la información del proyecto y las personas que participan, con su foto."""
    equipo = equipo_de(p)
    dia = lambda t: f"{_fecha_dia(t):%b} {_fecha_dia(t).day}, {_fecha_dia(t).year}" if t else "Present"   # noqa: E731
    datos = [("Start", dia(p["inicio"]) if p.get("inicio") else "–"), ("End", dia(p.get("fin"))),
             ("Duration", duracion_proyecto(p).split(" · ")[-1] or "–"), ("Led by", nombre(p["lider"]))]
    gente = "".join(
        f'<div>{avatar(c, 48, oscuro=c == p["lider"])}<div><b>{escape(nombre(c))}</b>'
        f'{" <span class=fb-chip>Leader</span>" if c == p["lider"] else ""}<small>{escape(puesto(c))}</small>'
        f'</div></div>' for c in equipo)
    html(f'<div class="fb-pdet"><div class="cab">{logo_proyecto(p, 72)}<div class="t">'
         f'<b>{escape(p.get("nombre", ""))}</b><span>{escape(p.get("cliente", ""))}</span></div>{chip_proyecto(p)}</div>'
         f'<div class="datos">{"".join(f"<div><small>{t}</small>{escape(v)}</div>" for t, v in datos)}</div>'
         f'<h5>About the project</h5></div>')
    # La descripción va aparte: html() junta las líneas y se perderían los saltos que escribió el líder
    descripcion = escape(p.get("descripcion") or "No description yet.").replace("\n", "<br>")
    html(f'<div class="fb-pdet"><div class="desc">{descripcion}</div><h5>Team · {len(equipo)} people</h5>'
         f'<div class="gente">{gente}</div></div>')


def lista_proyectos(proyectos: list[dict], clave: str, acciones=None) -> None:
    """Tarjetas de proyecto de dos en dos; al picar una se abre ventana_proyecto.
    "clave" distingue las listas de una misma página. "acciones(p)" dibuja botones dentro de la tarjeta."""
    with st.container(key=f"proylista_{clave}"):
        for i in range(0, len(proyectos), 2):
            for col, p in zip(st.columns(2, gap="medium"), proyectos[i:i + 2]):
                with col, st.container(key=f"proycard_{clave}_{p['id']}"):
                    html(tarjeta_proyecto(p))
                    if st.button(f"Open {p['nombre']}", key=f"proyabrir_{clave}_{p['id']}"):
                        ventana_proyecto(p)
                    if acciones:
                        with st.container(key=f"proyacc_{clave}_{p['id']}", horizontal=True,
                                          horizontal_alignment="right", gap="small"):
                            acciones(p)


def proyectos_de(correo: str) -> list[dict]:
    """Proyectos en los que la persona participó o que lidera, del más reciente al más antiguo."""
    lista = [p for p in almacen.cargar()["proyectos"] if correo == p["lider"] or correo in p.get("equipo", [])]
    # Primero los que siguen (sin fecha de fin), luego por fecha de fin más reciente
    return sorted(lista, key=lambda p: (p.get("fin") or "9999-12-31", p.get("inicio") or ""), reverse=True)


def chip_estado_hr(estado: str) -> str:
    clase = {"Pending": "pend", "In progress": "prog", "Attended": "ok", "Not attended": "no"}.get(estado, "")
    return f'<span class="fb-chip {clase}">{estado}</span>'
