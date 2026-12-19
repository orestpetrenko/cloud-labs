# Лабораторна робота 3 - обробка даних з IoT-сенсорів serverless-функціями

Емулятор трьох датчиків надсилає вимірювання на HTTP API, функція-приймач кладе їх у чергу SQS, функція-обробник з тригером від черги перевіряє дані і записує в PostgreSQL, окрема функція повертає історію датчика.

```
emulator -> API Gateway -> Lambda iot-receiver -> SQS -> Lambda iot-processor -> RDS PostgreSQL
client   -> API Gateway -> Lambda iot-history  ---------------------------------> RDS PostgreSQL
```

Схема з призначенням компонентів - [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Публічна адреса

- Приймач: `POST https://bypvixhyo2.execute-api.eu-central-1.amazonaws.com/measurements`
- Історія: `GET https://bypvixhyo2.execute-api.eu-central-1.amazonaws.com/sensors/{sensor_id}/history`

Обидва маршрути вимагають заголовок `x-api-key`. Після `terraform destroy` адреса перестає працювати; поточна - `terraform output api_url`.

## Структура

```
lab3/
├── README.md
├── emulator/          емулятор датчиків + Dockerfile + локальний приймач для перевірки
├── functions/
│   ├── receiver/      приймач: перевірка ключа і полів, SendMessage у SQS
│   ├── processor/     обробник: тригер від SQS, правила за типом, запис у базу
│   └── history/       історія: GET /sensors/{sensor_id}/history
├── terraform/         уся інфраструктура лабораторної 3
└── docs/              ARCHITECTURE, INGEST, PROCESSING, DATA
```

## Розгортання

Потрібні розгорнуті ресурси лабораторних 1-2 (каталог `../terraform`): Terraform лабораторної 3 знаходить базу `posts-api-db` і її VPC за назвою.

1. Створити `lab3/terraform/terraform.tfvars` (не в репозиторії):
   ```hcl
   api_key     = "<випадковий ключ>"
   db_password = "<пароль бази з лабораторної 1>"
   ```
2. Зібрати шар з драйвером бази:
   ```
   cd lab3/terraform
   python -m pip install pg8000==1.31.8 -t build/layer/python
   ```
3. Розгорнути:
   ```
   terraform init
   terraform apply
   ```

## Запуск емулятора

```
$env:TARGET_URL = terraform output -raw ingest_url
$env:API_KEY = "<ключ з terraform.tfvars>"
$env:DURATION_SECONDS = "300"
python ../emulator/emulator.py
```

Журнал обробника в реальному часі:
```
aws logs tail /aws/lambda/iot-processor --follow --format short
```

Деталі емулятора і запуск у Docker - [emulator/README.md](emulator/README.md).

## Видалення

```
cd lab3/terraform
terraform destroy
```

Видалення функцій у VPC може тривати 10-20 хвилин (AWS звільняє мережеві інтерфейси). Ресурси лабораторних 1-2 видаляються окремо в `../terraform`.