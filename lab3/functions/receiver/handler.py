"""Функція-приймач: перевіряє ключ і поля, кладе вимірювання в чергу SQS.

Сама нічого не обробляє і в базу не пише - лише складає в чергу.
"""
import base64
import hmac
import json
import math
import os
from datetime import datetime, timedelta

import boto3

sqs = boto3.client("sqs")  # створюється один раз і живе між викликами

QUEUE_URL = os.environ["QUEUE_URL"]
API_KEY = os.environ["API_KEY"]
SENSOR_TYPES = {"temperature", "humidity", "light"}


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def is_number(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def is_utc_iso(value):
    if not isinstance(value, str):
        return False
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return dt.utcoffset() == timedelta(0)  # без часового поясу або не UTC - помилка


def validate(m):
    if not isinstance(m, dict):
        return ["тіло запиту має бути JSON-об'єктом"]
    errors = []
    if not isinstance(m.get("sensor_id"), str) or not m["sensor_id"].strip():
        errors.append("sensor_id: обов'язковий непорожній рядок")
    if m.get("sensor_type") not in SENSOR_TYPES:
        errors.append(f"sensor_type: має бути одним з {sorted(SENSOR_TYPES)}")
    if not is_number(m.get("value")):
        errors.append("value: обов'язкове число")
    if not isinstance(m.get("unit"), str) or not m["unit"]:
        errors.append("unit: обов'язковий рядок")
    loc = m.get("location")
    if not isinstance(loc, dict) or not is_number(loc.get("lat")) or not is_number(loc.get("lon")):
        errors.append("location: об'єкт з числовими полями lat і lon")
    elif not (-90 <= loc["lat"] <= 90 and -180 <= loc["lon"] <= 180):
        errors.append("location: lat має бути в [-90, 90], lon - в [-180, 180]")
    if not is_utc_iso(m.get("measured_at")):
        errors.append("measured_at: час ISO 8601 в UTC, наприклад 2026-12-18T14:00:00.000Z")
    return errors


def handler(event, context):
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not hmac.compare_digest(headers.get("x-api-key", ""), API_KEY):
        return respond(401, {"error": "невірний або відсутній x-api-key"})

    body = event.get("body") or ""
    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8")
    try:
        message = json.loads(body)
    except ValueError:
        return respond(400, {"error": "тіло запиту не є коректним JSON"})

    errors = validate(message)
    if errors:
        return respond(400, {"error": "помилка валідації", "details": errors})

    # передаємо далі лише відомі поля
    clean = {k: message[k] for k in
             ("sensor_id", "sensor_type", "value", "unit", "location", "measured_at")}
    result = sqs.send_message(
        QueueUrl=QUEUE_URL,
        MessageBody=json.dumps(clean),
        MessageAttributes={"sensor_type": {"DataType": "String",
                                           "StringValue": clean["sensor_type"]}},
    )
    return respond(202, {"message_id": result["MessageId"]})