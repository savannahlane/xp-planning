# Serves only the dashboard. The repo holds customer names and ARR in data/, tiering/,
# reference/ and the workbook, so the image copies nothing but the page and its assets.
FROM python:3.12-slim

WORKDIR /site
COPY index.html ./
COPY assets/ ./assets/

EXPOSE 8080
CMD ["sh", "-c", "exec python -m http.server ${PORT:-8080} --bind 0.0.0.0"]
