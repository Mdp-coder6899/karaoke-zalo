FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Deno: trinh chay JavaScript ma yt-dlp dung de giai "thu thach JS" cua YouTube
# (thieu no YouTube tra ve it dinh dang hon va de bi chan hon tren may chu cloud)
COPY --from=denoland/deno:bin-2.9.8 /deno /usr/local/bin/deno

WORKDIR /app

COPY backend/requirements.txt ./backend/requirements.txt
RUN sed -i '/static-ffmpeg/d' ./backend/requirements.txt && \
    pip install --no-cache-dir --upgrade -r ./backend/requirements.txt

COPY backend/ ./backend/

ENV PORT=8000
EXPOSE 8000

WORKDIR /app/backend
CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}"]
