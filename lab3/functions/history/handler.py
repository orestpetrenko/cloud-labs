"""Функція історії: GET /sensors/{sensor_id}/history?from=...&to=...&limit=...

Повертає вимірювання датчика у зворотному хронологічному порядку.
"""
import hmac
import json
import logging
import os
import ssl
from datetime import datetime, timezone

import pg8000.native
from pg8000.exceptions import InterfaceError

log = logging.getLogger()
log.setLevel(logging.INFO)

API_KEY = os.environ["API_KEY"]
DEFAULT_LIMIT = 100
MAX_LIMIT = 1000
COLUMNS = ["sensor_id", "sensor_type", "measured_at", "value", "unit", "lat", "lon",
           "converted_value", "converted_unit", "delta", "in_range", "is_anomaly",
           "processed_at"]

_conn = None


def get_conn():
    global _conn
    if _conn is None:
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        _conn = pg8000.native.Connection(
            host=os.environ["DB_HOST"], port=int(os.environ["DB_PORT"]),
            database=os.environ["DB_NAME"], user=os.environ["DB_USER"],
            password=os.environ["DB_PASSWORD"], ssl_context=ctx, timeout=10,
        )
    return _conn


def respond(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def parse_time(name, value):
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{name}: очікується час ISO 8601, наприклад 2026-12-19T09:48:00Z")
    if dt.utcoffset() is None:
        raise ValueError(f"{name}: вкажіть часовий пояс, наприклад 2026-12-19T09:48:00Z")
    return dt


def iso(dt):
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def to_item(row):
    item = dict(zip(COLUMNS, row))
    item["measured_at"] = iso(item["measured_at"])
    item["processed_at"] = iso(item["processed_at"])
    item["location"] = {"lat": item.pop("lat"), "lon": item.pop("lon")}
    return item


def handler(event, context):
    global _conn
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    if not hmac.compare_digest(headers.get("x-api-key", ""), API_KEY):
        return respond(401, {"error": "невірний або відсутній x-api-key"})

    sensor_id = (event.get("pathParameters") or {}).get("sensor_id", "")
    params = event.get("queryStringParameters") or {}

    try:
        t_from = parse_time("from", params["from"]) if "from" in params else None
        t_to = parse_time("to", params["to"]) if "to" in params else None
        try:
            limit = int(params.get("limit", DEFAULT_LIMIT))
        except ValueError:
            raise ValueError("limit: має бути цілим числом")
        if not 1 <= limit <= MAX_LIMIT:
            raise ValueError(f"limit: від 1 до {MAX_LIMIT}")
        if t_from and t_to and t_from > t_to:
            raise ValueError("from не може бути пізніше за to")
    except ValueError as error:
        return respond(400, {"error": str(error)})

    sql = f"SELECT {', '.join(COLUMNS)} FROM measurements WHERE sensor_id = :sid"
    args = {"sid": sensor_id, "limit": limit}
    if t_from:
        sql += " AND measured_at >= :t_from"
        args["t_from"] = t_from
    if t_to:
        sql += " AND measured_at <= :t_to"
        args["t_to"] = t_to
    sql += " ORDER BY measured_at DESC LIMIT :limit"

    try:
        rows = get_conn().run(sql, **args)
    except (InterfaceError, OSError):
        _conn = None  # з'єднання обірвалось - пробуємо ще раз з новим
        rows = get_conn().run(sql, **args)

    log.info("HISTORY %s from=%s to=%s limit=%d -> %d рядків",
             sensor_id, params.get("from"), params.get("to"), limit, len(rows))
    return respond(200, [to_item(r) for r in rows])