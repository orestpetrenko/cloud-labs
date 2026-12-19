# Емулятор IoT-датчиків

Емулює три датчики різного типу; кожен у своєму потоці надсилає вимірювання окремим POST-запитом із заголовком `x-api-key`.

| Датчик | Тип | Одиниця | Інтервал за замовчуванням |
|---|---|---|---|
| temp-lviv-01 | temperature | C | 50 мс |
| hum-lviv-01 | humidity | % | 70 мс |
| light-lviv-01 | light | lx | 100 мс |

## Конфігурація (змінні середовища)

| Змінна | Обов'язкова | Опис |
|---|---|---|
| `TARGET_URL` | так | адреса приймача |
| `API_KEY` | так | ключ доступу (заголовок `x-api-key`) |
| `TEMPERATURE_INTERVAL_MS`, `HUMIDITY_INTERVAL_MS`, `LIGHT_INTERVAL_MS` | ні | інтервал між надсиланнями, 20–100 мс |
| `DURATION_SECONDS` | ні | тривалість роботи, за замовчуванням 600 с |

Приклад повідомлення:

```json
{"sensor_id": "temp-lviv-01", "sensor_type": "temperature", "value": 21.37, "unit": "C",
 "location": {"lat": 49.8419, "lon": 24.0315}, "measured_at": "2026-12-18T14:43:32.318Z"}
```

Кожні 5 секунд емулятор пише в журнал кількість надісланих повідомлень і помилок, а наприкінці виводить підсумок. Приблизно одне вимірювання з 200 навмисно аномальне (значення ×5), щоб перевірити обробку.

## Локальний запуск (PowerShell)

```
pip install -r lab3/emulator/requirements.txt
python lab3/emulator/local_receiver.py          # перший термінал: локальний приймач
$env:TARGET_URL="http://127.0.0.1:8080/ingest"; $env:API_KEY="local-test-key"; $env:DURATION_SECONDS="30"
python lab3/emulator/emulator.py                # другий термінал
```

## Запуск у Docker

```
docker build -t sensor-emulator lab3/emulator
docker run --rm -e TARGET_URL=http://host.docker.internal:8080/ingest -e API_KEY=local-test-key -e DURATION_SECONDS=30 sensor-emulator
```