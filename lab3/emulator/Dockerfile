FROM python:3.12.8-slim-bookworm

ENV PYTHONUNBUFFERED=1
WORKDIR /app

RUN useradd --create-home --uid 1000 emulator

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY emulator.py .

USER emulator
CMD ["python", "emulator.py"]