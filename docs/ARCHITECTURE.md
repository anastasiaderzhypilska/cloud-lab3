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
    E --> J[(DynamoDB)]
    H --> J
    K[Camera Emulator] --> B
    B --> L[Lambda Presigned]
    L -->|PUT URL| K
    K -->|Upload image| M[(Amazon S3)]
    H -.->|Presigned GET URL| G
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

## Додаткові компоненти

- DynamoDB — збереження сирих вимірювань.
- Amazon S3 — приватне сховище зображень.
- Lambda Presigned — генерація підписаних URL.
- Camera Emulator — генерація та завантаження зображень.
- VPC Gateway Endpoints — доступ до DynamoDB та S3.

Одна Processing Lambda обробляє всі типи датчиків.
Це дозволяє використовувати спільну чергу, правила обробки та механізм повторних спроб.
