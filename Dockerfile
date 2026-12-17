# конкретна версія Python, не latest
FROM python:3.11.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# окремий користувач, щоб застосунок не працював від root
RUN useradd --create-home --uid 1000 appuser

# спочатку тільки залежності - цей шар кешується
# і не перезбирається, якщо змінився лише код
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# потім сам код
COPY app ./app

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]