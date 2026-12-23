# Feedback NPNA

Plataforma de feedback de NPNA en Streamlit. Se entra con la cuenta de Google de NPNA (solo **@npna.com**) y todo queda guardado en una base de datos Postgres, para tener el historial por años.

Mientras `MODO_DEMO = true`, se usan datos ficticios para probar.

## Qué hace

1. **Inicio de sesión con Google**, solo cuentas @npna.com (ver "Quién puede entrar").
2. **Inicio**: bienvenida y "¿Qué tipo de feedback quieres dar?" (Recognition, Anecdote o Quarterly), más las solicitudes que te han hecho y tu resumen.
3. **Give feedback**
   - *Recognition*: eliges 1 competencia y dices por qué. Abajo, "My stars": tus estrellitas (cada reconocimiento que recibes te da una ★) y los últimos que te dieron. Solo se ven tus resultados, sin comparativa del equipo.
   - *Anecdote*: eliges 1, 2 o las competencias que quieras; cada una abre su tarjeta con un slider del 1 al 5 vs. lo esperado para su rol (el "?" explica cada valor), "qué hace bien" y "qué puede mejorar".
   - *Quarterly*: las mismas 5 preguntas cada trimestre, con indicador de avance.
4. **Requests**: pedirle feedback (solo Anecdote o Quarterly; Recognition no se pide) a una o varias personas y responder lo que te piden.
5. **My results**: "Average by competency" (barra = promedio; cada punto = una calificación, con el detalle al pasar el cursor o dar clic), reconocimientos, quarterlies con el avance de cada trimestre y el feedback que tú has dado. Se puede filtrar por trimestre.
6. **Career path**: Individual Career Path con el Progression Framework: rol actual y siguiente paso, autoevaluación, competencias (tu calificación vs. el promedio de tu feedback), metas SMART y notas para la sesión con tu líder. Abajo, un buzón para mandarle a HR en qué te gustaría participar, qué quieres lograr y con quién te gustaría trabajar.
7. **Projects** (líderes: Manager I en adelante, según el rol que asigna HR): registran sus proyectos con cliente, logo, descripción, fechas y equipo. A cada persona le aparecen en My results, abajo de las anécdotas. Al picar una tarjeta se abre toda la información del proyecto y su equipo.
8. **HR** (solo la gente en `"hr"` de `config.json` o con *HR access* en Directory): buzón con estatus (Pending / In progress / Attended / Not attended) y nota para la persona, un buscador para ver el progreso, el career path y las anécdotas de una persona (la tabla con el progreso de todos está oculta hasta prender *Show everyone's progress*) y el directorio (**Directory**): dar de alta personas y asignar puesto, rol y accesos.

Las fotos de perfil son las de la cuenta de Google: se guardan cuando cada persona entra con *Sign in with Google*. Antes de eso se ven sus iniciales.

Con `MODO_DEMO = true`, el menú del avatar tiene **Act as (demo)** (usar la app como otra persona del directorio), **View as (demo)** (Employee, Leader o HR) y **Delete test data**. Con `MODO_DEMO = false` no aparecen y cada quien es solo quien es.

Las calificaciones salen de las anécdotas (son las que llevan escala 1-5). Se promedian, no se acumulan.

## Archivos

| Archivo | Para qué |
|---|---|
| `app.py` | Inicio de sesión y navegación |
| `paginas/` | Una página por pantalla |
| `config.json` | **Aquí se editan** competencias, escala (y qué significa cada valor), tipos, preguntas del quarterly y directorio de prueba |
| `progression.json` | Roles, niveles, competencias por rol y guía de la sesión del Individual Career Path (de los decks) |
| `comun.py` | Estilo extra de esta app, barra superior y barritas de resultados |
| `almacen.py` | Guarda todo en la base de datos (Postgres en producción, `datos/feedback.db` en tu compu) |
| `datos_cli.py` | Respaldar, importar, recargar la semilla o vaciar la base desde la terminal |
| `datos/semilla_demo.json` | Feedback de ejemplo (se carga la primera vez en modo demo o con "Delete test data") |
| `Dockerfile` | Para publicarla en Google Cloud Run |
| `secrets_ejemplo.toml` | Plantilla de los Secrets: modo demo, base de datos y login con Google |
| `estilo_npna.py`, `assets/`, `.streamlit/config.toml` | El mismo kit visual del quiz de diseño |

## Quién puede entrar

Solo cuentas de Google de NPNA, con dos candados:

1. **En Google:** el OAuth client está en modo **Internal**, así que Google solo deja entrar cuentas del Workspace de npna.com.
2. **En la app** (`comun.py → correo_npna`): el correo debe terminar en `@npna.com`, estar verificado por Google y pertenecer al Workspace de npna.com (dato `hd`). Si no, aparece "Only @npna.com accounts can use this app".

Si los Secrets no tienen la sección `[auth]`, nadie entra (salvo en `MODO_DEMO` en tu compu, con correo + contraseña de demo).
Quien entra por primera vez aparece en el directorio aunque no esté en `config.json`; HR le pone puesto y rol en **HR → Directory**. También puede dar de alta a alguien antes de que entre.
Lo que HR guarda en Directory tiene prioridad sobre `config.json`. Lo que se guarda ahí con `MODO_DEMO = true` deja de contar al apagar el modo demo.

## Correrla en tu compu

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp secrets_ejemplo.toml .streamlit/secrets.toml   # y edítalo
.venv/bin/streamlit run app.py
```

- Sin `[auth]` y con `MODO_DEMO = true`: entras con `arlen.martinez@npna.com` y la contraseña `npna-demo`.
- Con `[auth]` (ver abajo): entras con tu cuenta de Google. Agrega `http://localhost:8501/oauth2callback` como redirect URI del OAuth client.
- La base local es `datos/feedback.db`. La primera vez se llena con tu `datos/feedback.json` anterior (si existe) o con la semilla.

## Configurar el login con Google (una vez)

1. [console.cloud.google.com](https://console.cloud.google.com) con tu cuenta de NPNA → crea o elige el proyecto (ej. `feedback-npna`).
2. **Google Auth Platform → Branding**: nombre "NPNA Feedback", correo de soporte.
3. **Audience**: **Internal** (solo npna.com).
4. **Clients → Create client** → *Web application*. En *Authorized redirect URIs*:
   - `http://localhost:8501/oauth2callback` (tu compu)
   - `https://TU-URL-DE-CLOUD-RUN/oauth2callback` (cuando ya esté publicada)
5. Copia el *Client ID* y *Client secret* a la sección `[auth.google]` de los Secrets (ver `secrets_ejemplo.toml`).

## Publicarla en Google Cloud (no se duerme y los datos duran)

Cloud Run con una instancia siempre prendida + Cloud SQL (Postgres) con respaldos diarios. Aprox. US$20–25 al mes.
Necesitas [gcloud](https://cloud.google.com/sdk/docs/install) y un proyecto con facturación. Cambia `PROYECTO` por el tuyo.

```bash
gcloud config set project PROYECTO
gcloud services enable run.googleapis.com sqladmin.googleapis.com secretmanager.googleapis.com \
    cloudbuild.googleapis.com artifactregistry.googleapis.com

# 1) Base de datos con respaldos diarios (30 días) y recuperación a cualquier minuto
gcloud sql instances create feedback-npna --database-version=POSTGRES_16 --edition=ENTERPRISE \
    --tier=db-f1-micro --region=us-central1 --backup-start-time=08:00 --retained-backups-count=30 \
    --enable-point-in-time-recovery --deletion-protection
gcloud sql databases create feedback --instance=feedback-npna
gcloud sql users create app --instance=feedback-npna --password='UNA-CONTRASEÑA-LARGA'

# 2) Secrets: crea secrets-produccion.toml (NO lo subas a GitHub) con MODO_DEMO, DATABASE_URL y [auth]
#    DATABASE_URL = "postgresql://app:UNA-CONTRASEÑA-LARGA@/feedback?host=/cloudsql/PROYECTO:us-central1:feedback-npna"
gcloud secrets create feedback-secrets --data-file=secrets-produccion.toml

# 3) Permisos para la cuenta de servicio de Cloud Run
NUM=$(gcloud projects describe PROYECTO --format='value(projectNumber)')
for rol in roles/secretmanager.secretAccessor roles/cloudsql.client; do
  gcloud projects add-iam-policy-binding PROYECTO --member="serviceAccount:$NUM-compute@developer.gserviceaccount.com" --role=$rol
done

# 4) Publicar (desde esta carpeta)
gcloud run deploy feedback-npna --source . --region=us-central1 --allow-unauthenticated \
    --min-instances=1 --max-instances=1 --session-affinity --timeout=3600 --memory=1Gi \
    --add-cloudsql-instances=PROYECTO:us-central1:feedback-npna \
    --set-secrets=/secrets/secrets.toml=feedback-secrets:latest
```

- `--allow-unauthenticated` deja abrir la página; el login de Google de la app es el que decide quién entra.
- `--min-instances=1` es lo que evita que se duerma.
- Con la URL que te da el paso 4: ponla en `redirect_uri` del secret (`https://.../oauth2callback`) y en el OAuth client, sube la nueva versión del secret (`gcloud secrets versions add feedback-secrets --data-file=secrets-produccion.toml`) y vuelve a correr el paso 4.
- Para publicar cambios del código: vuelve a correr el paso 4.

## Antes de compartirla con el equipo

1. Respaldo por si acaso: `python datos_cli.py exportar`
2. En el secret, `MODO_DEMO = false`, y publica de nuevo.
3. Vacía la base: `python datos_cli.py vaciar` (contra la base de producción; con el [Cloud SQL Auth Proxy](https://cloud.google.com/sql/docs/postgres/sql-proxy) y su `DATABASE_URL`).
4. En `config.json`, revisa que `hr` tenga a la primera persona de HR; ella asigna lo demás en **HR → Directory**.

## Respaldos

- Cloud SQL guarda un respaldo diario (30 días) y deja regresar la base a cualquier minuto de los últimos días.
- Para tener una copia tuya: `python datos_cli.py exportar respaldo.json`.
- `--deletion-protection` evita borrar la instancia por accidente.
