FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV DATA_DIR=/data/db BACKUP_DIR=/data/backups LOG_DIR=/data/logs WEB_HOST=0.0.0.0
VOLUME ["/data"]
EXPOSE 8080
CMD ["python", "bot.py"]
