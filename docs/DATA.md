# Збереження даних

Для збереження вимірювань використовується
Amazon RDS PostgreSQL 16.

## Структура таблиці measurements

| Поле | Тип |
|---|---|
| measurement_id | VARCHAR(64), PRIMARY KEY |
| sensor_id | TEXT |
| sensor_type | TEXT |
| value | DOUBLE PRECISION |
| unit | TEXT |
| latitude | DOUBLE PRECISION |
| longitude | DOUBLE PRECISION |
| measured_at | TIMESTAMPTZ |
| processed_data | JSONB |

Для оптимізації запитів створено індекс
за sensor_id та measured_at.

## API історії

GET /sensors/{sensor_id}/history

Параметри запиту:

- from — початок часового діапазону.
- to — кінець часового діапазону.
- limit — кількість записів від 1 до 1000.

Результати сортуються від найновіших
до найстаріших вимірювань.

Доступ захищено API-ключем.

## Особливості реалізації

Через обмеження AWS Free Plan створення
RDS Proxy недоступне.

Використовується пряме приватне підключення
Lambda до PostgreSQL через VPC та Security Groups.

Максимальна паралельність Lambda Processing
обмежена двома екземплярами.

## Результати тестування

Отримання історії вимірювань підтверджено.
Повторне вимірювання збережено лише один раз.
Запит без API-ключа повертає HTTP 403.

## Вибір структури бази даних

Для всіх типів датчиків використовується одна таблиця measurements.
Спільні поля зберігаються в окремих колонках, а специфічні результати обробки — у JSONB.
Це дозволяє додавати нові типи датчиків без створення окремих таблиць.

## Приклад SQL-запиту

    SELECT * FROM measurements
    WHERE sensor_id = 'temp-001'
    ORDER BY measured_at DESC LIMIT 10;

## Вибір джерела даних

- source=postgres — оброблені вимірювання, за замовчуванням.
- source=dynamodb — сирі вимірювання.

Зображення зберігаються в Amazon S3, а в базах даних — їхні метадані.
Для перегляду зображень API історії генерує Presigned GET URL.
