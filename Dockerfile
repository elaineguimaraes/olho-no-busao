# Imagem única (para painéis que buildam um Dockerfile): portal + API + webhook num container, porta 8000.
# O HTTPS fica com o proxy do painel. Alternativa com Caddy próprio: docker-compose.yml + infra/.

# 1. Portal (React)
FROM node:22-alpine AS portal
WORKDIR /portal
COPY portal/package*.json ./
RUN npm ci
COPY portal ./
# Mesmo domínio da API: chamadas relativas (/api/...)
ENV VITE_API_URL=""
# Supabase Auth (login dos servidores) e WhatsApp do atendente: públicos, embutidos no JS no build.
# No painel, cadastre como variáveis de build (build args) com os mesmos nomes.
ARG VITE_SUPABASE_URL=""
ARG VITE_SUPABASE_ANON_KEY=""
ARG VITE_WHATSAPP_NUMERO=""
ENV VITE_SUPABASE_URL=$VITE_SUPABASE_URL VITE_SUPABASE_ANON_KEY=$VITE_SUPABASE_ANON_KEY VITE_WHATSAPP_NUMERO=$VITE_WHATSAPP_NUMERO
RUN npm run build

# 2. API
FROM python:3.13-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORTAL_DIST=/srv/portal_dist
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Dataset oficial da SMTR (público), baixado no build: GTFS, histórico para calibrar e casos.
RUN python -c "import io,tarfile,urllib.request; \
b=urllib.request.urlopen('https://codeload.github.com/jucmaluco/builders-day-rio/tar.gz/refs/heads/main').read(); \
tarfile.open(fileobj=io.BytesIO(b)).extractall('/tmp/ds')" \
 && mkdir -p data && mv /tmp/ds/builders-day-rio-main data/builders-day-rio && rm -rf /tmp/ds
COPY app ./app
# Scripts da entrega (importar_alertas, montar_entrega, validar_entrega) e os eventos do detector
COPY scripts ./scripts
COPY eventos.csv ./
COPY --from=portal /portal/dist /srv/portal_dist
EXPOSE 8000
# Calibra o motor (cerca de 2 s) e sobe. 1 worker: a sessão do WhatsApp vive em memória (anonimato).
# Sem log de acesso: IP + horário do POST permitiria reidentificar quem denunciou.
CMD ["sh", "-c", "python -m app.motor.calibracao && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1 --no-access-log --proxy-headers --forwarded-allow-ips '*'"]
