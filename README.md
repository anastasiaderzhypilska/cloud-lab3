# Лабораторна робота №3

## Serverless-обробка даних IoT

Мета роботи — розробити хмарну систему
приймання, обробки та збереження даних IoT.

## Технології

- Python
- Docker
- Terraform
- Amazon API Gateway
- AWS Lambda
- Amazon SQS
- Amazon RDS PostgreSQL
- Amazon CloudWatch

## Структура проєкту

- emulator/ — емулятор IoT-датчиків.
- functions/ingest/ — приймання даних.
- functions/processing/ — обробка вимірювань.
- functions/history/ — API історії.
- functions/layers/ — залежності Lambda.
- terraform/ — хмарна інфраструктура.
- docs/ — технічна документація.

## Підготовка Lambda Layer

```bash
mkdir -p functions/layers/postgres/python

docker run --rm --platform linux/amd64 \
  -v "$PWD/functions/layers/postgres/python:/out" \
  python:3.12-slim \
  pip install psycopg2-binary==2.9.10 -t /out
```

## Розгортання

```bash
cd terraform
terraform init
terraform validate
terraform plan
terraform apply
```

## Запуск емулятора

```bash
export API_ENDPOINT="$(terraform output -raw api_endpoint)"
export API_KEY="$(terraform output -raw api_key)"

cd ../emulator
python3 main.py --duration 300
```

## Документація

- [Архітектура](docs/ARCHITECTURE.md)
- [Приймання даних](docs/INGEST.md)
- [Обробка даних](docs/PROCESSING.md)
- [Збереження даних](docs/DATA.md)
- [Емулятор](emulator/README.md)

## Видалення ресурсів

```bash
cd terraform
terraform destroy
```

Видалення ресурсів дозволяє уникнути
подальших витрат на інфраструктуру AWS.
