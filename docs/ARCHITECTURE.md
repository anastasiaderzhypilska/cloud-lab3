# Архітектура системи

Система реалізує serverless-конвеєр обробки даних IoT-сенсорів на платформі AWS.

## Схема архітектури

```mermaid
flowchart TD
    A[IoT Emulator] -->|HTTP POST| B[API Gateway]
    B --> C[Lambda Ingest]
    C --> D[Amazon SQS]
    D --> E[Lambda Processing]
    E --> F[(RDS PostgreSQL)]
    G[Client] -->|HTTP GET| B
    B --> H[Lambda History]
    H --> F
    D --> I[Dead Letter Queue]
```

## Компоненти системи

- Emulator — генерація вимірювань трьох датчиків.
- API Gateway — приймання HTTP-запитів.
- Lambda Ingest — валідація даних.
- Amazon SQS — асинхронна передача повідомлень.
- Lambda Processing — обробка вимірювань.
- PostgreSQL — збереження результатів.
- Lambda History — отримання історії вимірювань.
- CloudWatch — журналювання.
- Terraform — автоматизоване розгортання.

## Безпека

API захищене ключем x-api-key.
База даних не має публічного доступу.
Доступ обмежено Security Groups.

Регіон AWS: eu-north-1.
