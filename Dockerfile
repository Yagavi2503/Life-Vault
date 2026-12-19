FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends tesseract-ocr && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN useradd --create-home --uid 10001 freshtrack && mkdir /data && chown freshtrack:freshtrack /data
USER freshtrack
ENV DATABASE=/data/freshtrack.db PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["gunicorn","--bind","0.0.0.0:8000","--workers","1","--threads","4","--timeout","60","app:app"]
