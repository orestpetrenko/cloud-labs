# Архітектура конвеєра IoT-даних

```
                ┌──────────────────────────────── AWS eu-central-1 ─────────────────────────────────┐
                │                                                                                   │
 ┌──────────┐   │  ┌──────────────┐  POST /measurements  ┌──────────────┐ SendMessage ┌───────────┐  │
 │ emulator │──────│ API Gateway  │─────────────────────>│ iot-receiver │────────────>│    SQS    │  │
 │ (ноутбук │ x-api│  HTTP API    │                      │   (Lambda)   │             │  iot-     │  │
 │ / Docker)│ -key │   iot-api    │                      └──────────────┘             │measurements│ │
 └──────────┘   │  │              │                                                   └─────┬─────┘  │
                │  │              │                                     event source mapping │ пачки │
                │  │              │                                                         v  по 10 │
                │  │              │                      ┌─ VPC (приватні підмережі) ─────────────┐  │
 ┌──────────┐   │  │              │ GET /sensors/{id}/   │ ┌──────────────┐    ┌───────────────┐  │  │
 │  клієнт  │──────│              │──── history ────────>│ │ iot-history  │    │ iot-processor │  │  │
 │  (curl)  │   │  └──────────────┘                      │ │   (Lambda)   │    │   (Lambda)    │  │  │
 └──────────┘   │                                        │ └──────┬───────┘    └───────┬───────┘  │  │
                │                                        │   SELECT│      INSERT ON CONFLICT      │  │
                │                                        │        v                    v          │  │
                │                                        │      ┌──────────────────────────┐     │  │
                │                                        │      │ RDS PostgreSQL           │     │  │
                │                                        │      │ posts-api-db.measurements│     │  │
                │                                        │      └──────────────────────────┘     │  │
                │                                        └────────────────────────────────────────┘  │
                │   CloudWatch Logs: /aws/lambda/iot-receiver, iot-processor, iot-history          │
                └───────────────────────────────────────────────────────────────────────────────────┘
```

| Компонент | Призначення |
|---|---|
| **emulator** | Python-програма, 3 датчики (temperature, humidity, light) з інтервалами 50/70/100 мс; єдиний компонент поза serverless |
| **API Gateway HTTP API `iot-api`** | публічна HTTPS-адреса, маршрути `POST /measurements` і `GET /sensors/{sensor_id}/history`, обмеження 100 запитів/с |
| **Lambda `iot-receiver`** | перевіряє `x-api-key` і поля, кладе повідомлення в чергу, відповідає `202` / `400` / `401`; права лише на `sqs:SendMessage` |
| **SQS `iot-measurements`** | буфер між приймачем і обробником; visibility timeout 60 с, зберігання 4 доби |
| **Lambda `iot-processor`** | тригер від черги, пачки по 10; правила за `sensor_type`: діапазон, відхилення, аномалія, перерахунок одиниць; ідемпотентний запис у базу; не більше 2 екземплярів |
| **Lambda `iot-history`** | читання історії датчика з фільтром за часом і лімітом |
| **Lambda layer `iot-pg8000`** | драйвер PostgreSQL для функцій, які працюють з базою |
| **RDS PostgreSQL `posts-api-db`** | база з лабораторних 1-2, таблиця `measurements` |
| **Security group `iot-functions-sg`** | група функцій у VPC; лише їй відкритий порт 5432 бази |
| **CloudWatch Logs** | журнали функцій: `BATCH`, `ANOMALY`, `DUPLICATE`, `HISTORY` |

Детальніше: [INGEST.md](INGEST.md), [PROCESSING.md](PROCESSING.md), [DATA.md](DATA.md).