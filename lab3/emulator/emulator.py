"""Емулятор трьох IoT-датчиків: температура, вологість, освітленість.

Кожен датчик працює в окремому потоці зі своєю частотою і надсилає
кожне вимірювання окремим POST-запитом на адресу приймача.
"""
import json
import logging
import os
import random
import threading
import time
from datetime import datetime, timezone

import requests

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("emulator")

# ---------- конфігурація зі змінних середовища ----------
TARGET_URL = os.environ["TARGET_URL"]              # адреса приймача
API_KEY = os.environ["API_KEY"]                    # ключ доступу
DURATION = int(os.getenv("DURATION_SECONDS", "600"))  # скільки працювати
REPORT_EVERY = 5                                   # як часто писати підсумок у журнал


def interval_ms(name, default):
    """Інтервал між надсиланнями, мс; дозволено від 20 до 100."""
    value = int(os.getenv(name, str(default)))
    if not 20 <= value <= 100:
        raise SystemExit(f"{name}={value}: інтервал має бути від 20 до 100 мс")
    return value


# три датчики різного типу, кожен зі своїм параметром і координатами (Львів)
SENSORS = [
    {"sensor_id": "temp-lviv-01", "sensor_type": "temperature", "unit": "C",
     "lat": 49.8419, "lon": 24.0315, "base": 21.0, "noise": 0.3,
     "interval_ms": interval_ms("TEMPERATURE_INTERVAL_MS", 50)},
    {"sensor_id": "hum-lviv-01", "sensor_type": "humidity", "unit": "%",
     "lat": 49.8350, "lon": 24.0140, "base": 55.0, "noise": 1.0,
     "interval_ms": interval_ms("HUMIDITY_INTERVAL_MS", 70)},
    {"sensor_id": "light-lviv-01", "sensor_type": "light", "unit": "lx",
     "lat": 49.8440, "lon": 24.0260, "base": 400.0, "noise": 25.0,
     "interval_ms": interval_ms("LIGHT_INTERVAL_MS", 100)},
]

stats = {"sent": 0, "errors": 0}
stats_lock = threading.Lock()
stop = threading.Event()


def next_value(sensor, current):
    """Випадкове блукання навколо базового значення."""
    value = current + random.gauss(0, sensor["noise"])
    value += (sensor["base"] - value) * 0.05  # тягнемо назад до бази
    return value


def run_sensor(sensor):
    session = requests.Session()  # одне з'єднання на датчик (keep-alive)
    headers = {"x-api-key": API_KEY, "Content-Type": "application/json"}
    value = sensor["base"]

    while not stop.is_set():
        value = next_value(sensor, value)
        sent_value = value
        # приблизно 1 вимірювання з 200 - аномалія, щоб перевірити обробку
        if random.random() < 0.005:
            sent_value = value * 5

        message = {
            "sensor_id": sensor["sensor_id"],
            "sensor_type": sensor["sensor_type"],
            "value": round(sent_value, 2),
            "unit": sensor["unit"],
            "location": {"lat": sensor["lat"], "lon": sensor["lon"]},
            "measured_at": datetime.now(timezone.utc)
            .isoformat(timespec="milliseconds").replace("+00:00", "Z"),
        }

        try:
            response = session.post(TARGET_URL, data=json.dumps(message),
                                    headers=headers, timeout=5)
            ok = response.status_code == 202
            if not ok:
                log.warning("%s: HTTP %s %s", sensor["sensor_id"],
                            response.status_code, response.text[:200])
        except requests.RequestException as error:
            ok = False
            log.warning("%s: %s", sensor["sensor_id"], error)

        with stats_lock:
            stats["sent" if ok else "errors"] += 1

        stop.wait(sensor["interval_ms"] / 1000)


def main():
    log.info("Старт: %d датчики, адреса %s, тривалість %d с",
             len(SENSORS), TARGET_URL, DURATION)
    for s in SENSORS:
        log.info("  %s (%s): кожні %d мс", s["sensor_id"], s["sensor_type"], s["interval_ms"])

    threads = [threading.Thread(target=run_sensor, args=(s,), daemon=True) for s in SENSORS]
    for t in threads:
        t.start()

    started = time.monotonic()
    try:
        while time.monotonic() - started < DURATION:
            time.sleep(REPORT_EVERY)
            with stats_lock:
                log.info("надіслано: %d, помилок: %d", stats["sent"], stats["errors"])
    except KeyboardInterrupt:
        log.info("зупинка за Ctrl+C")

    stop.set()
    for t in threads:
        t.join(timeout=6)
    log.info("ПІДСУМОК: надіслано %d, помилок %d", stats["sent"], stats["errors"])


if __name__ == "__main__":
    main()