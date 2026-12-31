FROM python:3.11-slim
RUN apt-get update && apt-get install -y --no-install-recommends blender ffmpeg libgl1 libxrender1 libxext6 libxi6 libxxf86vm1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
RUN mkdir -p /app/output
ENV OUTPUT_DIR=/app/output
EXPOSE 10000
ENV PORT=10000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-10000}"]
