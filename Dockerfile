# 1. Build the React page.
FROM node:22-slim AS page
WORKDIR /page
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build && VITE_PREVIEW=1 npx vite build --outDir site

# 2. The Flask app with RAGatouille.
# The full image, not -slim: RAGatouille compiles its search code (g++) and needs git.
FROM python:3.12
WORKDIR /app
COPY requirements.txt ./
# The CPU build of PyTorch: the default one for Linux adds several GB of GPU files.
ARG TORCH_INDEX=https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir torch==2.5.1 --index-url $TORCH_INDEX \
    && pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=page /page/dist frontend/dist
COPY --from=page /page/site site
# One real search downloads the ColBERT model and compiles the search code, so the
# container starts ready. It also stops the build if search is broken.
RUN python -c "from backend.search import SearchEngine; assert SearchEngine().search('Which roads are closed?')"
ENV HF_HUB_OFFLINE=1 HOST=0.0.0.0 PORT=5007 PYTHONUNBUFFERED=1
EXPOSE 5007
HEALTHCHECK --interval=10s --timeout=5s --start-period=120s \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:5007/api/about')"
CMD ["python", "app.py"]
