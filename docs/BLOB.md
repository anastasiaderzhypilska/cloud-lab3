# Збереження зображень в Amazon S3

## Призначення

Amazon S3 використовується для збереження зображень, отриманих від емулятора камери.
У базах даних зберігаються лише метадані та ключі об’єктів.

## Емулятор камери

- Ідентифікатор: camera-001.
- Формат: PNG.
- Роздільна здатність: 320x240.
- Інтервал генерації: 10–30 секунд.
- Максимальний розмір: 1048576 байтів.

## Завантаження зображення

1. Камера надсилає POST /camera/upload-url.
2. Lambda генерує Presigned PUT URL.
3. Камера завантажує зображення безпосередньо в S3.
4. Метадані надсилаються через POST /measurements.
5. SQS передає повідомлення до Processing Lambda.
6. Метадані зберігаються у PostgreSQL та DynamoDB.

## Діаграма послідовності

```mermaid
sequenceDiagram
    participant C as Camera
    participant A as API Gateway
    participant L as Presigned Lambda
    participant S as Amazon S3
    participant Q as SQS
    participant P as Processing Lambda
    participant D as PostgreSQL
    participant N as DynamoDB
    C->>A: POST /camera/upload-url
    A->>L: Request
    L-->>A: Presigned PUT URL
    A-->>C: Upload URL
    C->>S: PUT image
    S-->>C: HTTP 200
    C->>A: POST /measurements
    A->>Q: Ingest Lambda
    Q->>P: Process message
    P->>D: Save metadata
    P->>N: Save raw data
```

## Безпека

- S3 bucket приватний.
- Публічний доступ заблокований.
- Presigned URL діють 300 секунд.
- API захищено ключем x-api-key.
- Для Lambda налаштовано IAM permissions.

## Отримання зображень

GET /sensors/camera-001/history?limit=1

API повертає метадані та Presigned GET URL для перегляду зображення.

## Результати тестування

- Дата: 02.12.2026.
- Завантаження в S3: HTTP 200.
- Розмір зображення: 230778 байтів.
- Метадані отримано з PostgreSQL та DynamoDB.
- Зображення успішно відкрито через Presigned GET URL.
- Перевірено завантаження одного зображення.

## Додаткове тестування

- Успішно завантажено три зображення.
- Інтервали між завантаженнями: 10 та 29 секунд.
- Усі три повідомлення з метаданими прийнято.
- Ingest Lambda перевіряє наявність об’єкта через HeadObject.
- Перевіряється розмір та Content-Type об’єкта.
- Запит із неіснуючим ключем S3 повертає HTTP 400.
