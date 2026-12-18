# Imagen para Cloud Run. Ver README → "Publicarla en Google Cloud".
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PORT=8080
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

# Los Secrets (login de Google, base de datos, MODO_DEMO) se montan desde Secret Manager
# en /secrets/secrets.toml; al arrancar se copian a donde Streamlit los busca.
CMD ["sh", "-c", "[ -f /secrets/secrets.toml ] && cp /secrets/secrets.toml .streamlit/secrets.toml; exec streamlit run app.py --server.port=$PORT --server.address=0.0.0.0 --server.headless=true --browser.gatherUsageStats=false"]
