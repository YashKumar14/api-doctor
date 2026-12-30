FROM node:24-bookworm-slim AS ui
WORKDIR /ui
COPY frontend/package*.json ./
RUN npm ci --legacy-peer-deps
COPY frontend/ .
RUN npm run build

FROM python:3.13-slim-bookworm AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /slot /a /b && chown 10001:10001 /slot /a /b
COPY backend/protocol.py backend/isolation.py .
RUN apt-get update && apt-get install -y --no-install-recommends libseccomp2 && pip install pyseccomp==0.1.2

FROM base AS worker
COPY demo-api/ .
USER 10001:10001
CMD ["python","worker.py"]

FROM base AS api
COPY backend/*.py .
COPY backend/contracts contracts/
COPY --from=ui /ui/dist dist
USER 10001:10001
CMD ["python","serve.py"]
