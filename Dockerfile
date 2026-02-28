FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 3000

CMD ["gunicorn", "-w", "1", "--threads", "2", "-k", "gthread", "-t", "60", "-b", "0.0.0.0:3000", "app:app"]