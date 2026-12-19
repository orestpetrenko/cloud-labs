"""Функція-обробник: отримує пачку повідомлень із SQS, обробляє кожне
за типом датчика і записує результат у PostgreSQL.

Ідемпотентність: первинний ключ (sensor_id, measured_at) +
INSERT ... ON CONFLICT DO NOTHING - повторна доставка не створює дубля.
"""
import json
import logging
import os
import ssl

import pg8000.native
from pg8000.exceptions import InterfaceError

log = logging.getLogger()
log.setLevel(logging.INFO)

SCHEMA = """
CREATE TABLE IF NOT EXISTS measurements (
    sensor_id       TEXT             NOT NULL,
    measured_at     TIMESTAMPTZ      NOT NULL,
    sensor_type     TEXT             NOT NULL
                    CHECK (sensor_type IN ('temperature', 'humidity', 'light')),
    value           DOUBLE PRECISION NOT NULL,
    unit            TEXT             NOT NULL,
    lat             DOUBLE PRECISION NOT NULL,
    lon             DOUBLE PRECISION NOT NULL,
    converted_value DOUBLE PRECISION,
    converted_unit  TEXT,
    delta           DOUBLE PRECISION,
    in_range        BOOLEAN          NOT NULL,
    is_anomaly      BOOLEAN          NOT NULL,
    message_id      TEXT             NOT NULL,
    processed_at    TIMESTAMPTZ      NOT NULL DEFAULT now(),
    PRIMARY KEY (sensor_id, measured_at)
)
"""

# правила обробки для кожного типу датчика
RULES = {
    "temperature": {"min": -40, "max": 60, "max_jump": 5.0,
                    "convert": lambda v: (round(v * 9 / 5 + 32, 2), "F")},
    "humidity":    {"min": 0, "max": 100, "max_jump": 15.0,
                    "convert": None},
    "light":       {"min": 0, "max": 100000, "max_jump": 300.0,
                    "convert": lambda v: (round(v / 10.764, 2), "fc")},
}

_conn = None  # з'єднання живе між викликами одного екземпляра функції


def get_conn():
    global _conn
    if _conn is None:
        # трафік шифрується; сертифікат не перевіряємо - база доступна лише всередині VPC
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        _conn = pg8000.native.Connection(
            host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]),
            database=os.environ["DB_NAME"], user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], ssl_context=ctx, timeout=10,
        )
        try:
            _conn.run(SCHEMA)
        except Exception:
            log.warning("CREATE TABLE не вдався (можливо, таблицю щойно створив інший екземпляр)")
    return _conn


def process(conn, record):
    m = json.loads(record["body"])
    rules = RULES[m["sensor_type"]]  # невідомий тип -> KeyError -> повідомлення не оброблене
    value = float(m["value"])

    # попереднє нормальне вимірювання цього датчика
    prev = conn.run(
        "SELECT value FROM measurements "
        "WHERE sensor_id = :sid AND measured_at < CAST(:ts AS timestamptz) AND NOT is_anomaly "
        "ORDER BY measured_at DESC LIMIT 1",
        sid=m["sensor_id"], ts=m["measured_at"],
    )
    delta = round(value - prev[0][0], 3) if prev else None

    in_range = rules["min"] <= value <= rules["max"]
    is_anomaly = (not in_range) or (delta is not None and abs(delta) > rules["max_jump"])
    converted_value, converted_unit = rules["convert"](value) if rules["convert"] else (None, None)

    inserted = conn.run(
        "INSERT INTO measurements (sensor_id, measured_at, sensor_type, value, unit, lat, lon, "
        "converted_value, converted_unit, delta, in_range, is_anomaly, message_id) "
        "VALUES (:sid, CAST(:ts AS timestamptz), :stype, :value, :unit, :lat, :lon, "
        ":cval, :cunit, :delta, :in_range, :is_anomaly, :mid) "
        "ON CONFLICT (sensor_id, measured_at) DO NOTHING RETURNING sensor_id",
        sid=m["sensor_id"], ts=m["measured_at"], stype=m["sensor_type"], value=value,
        unit=m["unit"], lat=m["location"]["lat"], lon=m["location"]["lon"],
        cval=converted_value, cunit=converted_unit, delta=delta,
        in_range=in_range, is_anomaly=is_anomaly, mid=record["messageId"],
    )
    if not inserted:
        log.info("DUPLICATE пропущено: %s %s", m["sensor_id"], m["measured_at"])
        return "duplicate"
    if is_anomaly:
        log.warning("ANOMALY %s %s value=%s delta=%s in_range=%s",
                    m["sensor_id"], m["measured_at"], value, delta, in_range)
        return "anomaly"
    return "ok"


def handler(event, context):
    global _conn
    counts = {"ok": 0, "anomaly": 0, "duplicate": 0, "failed": 0}
    failures = []

    for record in event["Records"]:
        try:
            counts[process(get_conn(), record)] += 1
        except Exception as error:
            log.exception("FAILED повідомлення %s", record["messageId"])
            counts["failed"] += 1
            failures.append({"itemIdentifier": record["messageId"]})
            if isinstance(error, (InterfaceError, OSError)):
                _conn = None  # проблема зі з'єднанням - наступного разу підключимось заново

    log.info("BATCH %d повідомлень: %s", len(event["Records"]), counts)
    # невдалі повідомлення повертаються в чергу, вдалі - видаляються
    return {"batchItemFailures": failures}