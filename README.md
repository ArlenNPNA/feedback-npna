# Feedback NPNA · Borrador (demo)

Prototipo en Streamlit de la plataforma de feedback, para mostrar el flujo antes de mandarla a hacer.
**Todo el contenido (personas y feedback) es ficticio.**

## Qué hace

1. **Inicio de sesión** con correo @npna.com + contraseña.
2. **Inicio**: bienvenida y "¿Qué tipo de feedback quieres dar?" (Recognition, Anecdote o Quarterly), más las solicitudes que te han hecho y tu resumen.
3. **Give feedback**
   - *Recognition*: eliges 1 competencia y dices por qué. Abajo, "My stars": tus estrellitas (cada reconocimiento que recibes te da una ★) y los últimos que te dieron. Solo se ven tus resultados, sin comparativa del equipo.
   - *Anecdote*: eliges 1, 2 o las competencias que quieras; cada una abre su tarjeta con un slider del 1 al 5 vs. lo esperado para su rol (el "?" explica cada valor), "qué hace bien" y "qué puede mejorar".
   - *Quarterly*: las mismas 5 preguntas cada trimestre, con indicador de avance.
4. **Requests**: pedirle feedback (solo Anecdote o Quarterly; Recognition no se pide) a una o varias personas y responder lo que te piden.
5. **My results**: "Average by competency" (barra = promedio; cada punto = una calificación, con el detalle al pasar el cursor o dar clic), reconocimientos, quarterlies con el avance de cada trimestre y el feedback que tú has dado. Se puede filtrar por trimestre.
6. **Career path**: Individual Career Path con el Progression Framework: rol actual y siguiente paso, autoevaluación, competencias (tu calificación vs. el promedio de tu feedback), metas SMART y notas para la sesión con tu líder. Abajo, un buzón para mandarle a HR en qué te gustaría participar, qué quieres lograr y con quién te gustaría trabajar.
7. **Projects** (líderes: Manager I en adelante): registran sus proyectos con cliente, logo, descripción, fechas y equipo. A cada persona le aparecen en My results, abajo de las anécdotas.
8. **HR** (solo la gente en `"hr"` de `config.json`): buzón con estatus (Pending / In progress / Attended / Not attended) y nota para la persona, el progreso de todos en una tabla y el detalle visual de cada persona.

Para el demo, el menú del avatar tiene **View as (demo)**: Employee, Leader o HR, para enseñar cada vista con la misma cuenta.

Las calificaciones salen de las anécdotas (son las que llevan escala 1-5). Se promedian, no se acumulan.

## Archivos

| Archivo | Para qué |
|---|---|
| `app.py` | Inicio de sesión y navegación |
| `paginas/` | Una página por pantalla |
| `config.json` | **Aquí se editan** competencias, escala (y qué significa cada valor), tipos, preguntas del quarterly y directorio de prueba |
| `progression.json` | Roles, niveles, competencias por rol y guía de la sesión del Individual Career Path (de los decks) |
| `comun.py` | Estilo extra de esta app, barra superior y barritas de resultados |
| `almacen.py` | Guarda el feedback en `datos/feedback.json` |
| `datos/semilla_demo.json` | Feedback de ejemplo (se carga la primera vez o con "Reset demo data") |
| `estilo_npna.py`, `assets/`, `.streamlit/config.toml` | El mismo kit visual del quiz de diseño |

## Correrla en tu compu

```bash
pip install -r requirements.txt
streamlit run app.py
```

Entra con `arlen.martinez@npna.com` y la contraseña `npna-demo`.
Para probar como otra persona, usa cualquier correo de `config.json`.

## Subirla a GitHub y Streamlit Cloud

1. Crea el repo (privado) en GitHub, por ejemplo `ArlenNPNA/feedback-npna-demo`.
2. Desde esta carpeta:
   ```bash
   git init
   git add .
   git commit -m "Borrador app de feedback"
   git branch -M main
   git remote add origin https://github.com/ArlenNPNA/feedback-npna-demo.git
   git push -u origin main
   ```
3. En share.streamlit.io → *Create app* → el repo → archivo principal `app.py`.
4. Opcional: en *Settings → Secrets* pon `APP_PASSWORD = "..."` (ver `secrets_ejemplo.toml`) para cambiar la contraseña de demo.

## Límites del demo (para el proveedor)

- El inicio de sesión es con contraseña compartida; la versión real debería usar Google/Microsoft SSO.
- Los datos viven en un archivo JSON que se borra cuando Streamlit Cloud reinicia la app; la versión real necesita base de datos.
- Por ahora quien recibe feedback ve el nombre de quien se lo dio, y cada quien ve solo sus resultados (no hay vista de manager/HR).
