# Feedback NPNA · Borrador (demo)

Prototipo en Streamlit de la plataforma de feedback, para mostrar el flujo antes de mandarla a hacer.
**Todo el contenido (personas y feedback) es ficticio.**

## Qué hace

1. **Inicio de sesión** con correo @npna.com + contraseña.
2. **Inicio**: bienvenida y "¿Qué tipo de feedback quieres dar?" (Recognition, Anecdote o Quarterly), más las solicitudes que te han hecho y tu resumen.
3. **Give feedback**
   - *Recognition*: eliges 1 competencia y dices por qué.
   - *Anecdote*: eliges 1, 2 o las competencias que quieras; cada una abre su tarjeta con calificación del 1 al 5 vs. lo esperado para su rol, "qué hace bien" y "qué puede mejorar".
   - *Quarterly*: las mismas 5 preguntas cada trimestre.
4. **Requests**: pedirle feedback a una o varias personas y responder lo que te piden (al responder, la solicitud se marca como completada).
5. **My results**: promedio del 1 al 5 por competencia (barritas), tabla con lo que te dio cada persona en cada anécdota, reconocimientos, quarterlies y el feedback que tú has dado. Se puede filtrar por trimestre.

Las calificaciones salen de las anécdotas (son las que llevan escala 1-5). Se promedian, no se acumulan.

## Archivos

| Archivo | Para qué |
|---|---|
| `app.py` | Inicio de sesión y navegación |
| `paginas/` | Una página por pantalla |
| `config.json` | **Aquí se editan** competencias, escala, tipos, preguntas del quarterly y directorio de prueba |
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
