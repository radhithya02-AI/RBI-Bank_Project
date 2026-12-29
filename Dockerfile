# Step 1 builds the website. Step 2 is the small image that runs, without Node or test tools.
FROM node:22-slim AS website
WORKDIR /site
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/app backend/app
COPY --from=website /site/dist frontend/dist
# Run as an ordinary user, who may write only to the data folder
RUN useradd --create-home runner && mkdir -p backend/data && chown runner backend/data
USER runner
WORKDIR /srv/app/backend
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn app.api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
