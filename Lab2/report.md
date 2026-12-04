# Отчёт по ЛР2. Корреляция трёх источников
Студент: Батаргин Егор Александрович (335189), группа OTV1 · Стек: ELK + Prometheus + Jaeger
---
## 0. Стенд
Вывод scripts/preflight.sh (сохранён в evidence/preflight.txt):

```
== preflight 2026-11-19T02:32:38Z ==
Linux egor-LL5FAW 7.0.0-38-generic ... x86_64
[ ok ] docker: Docker version 29.9.1, build dfc520d
[ ok ] docker compose: 5.6.0
[ ok ] память Docker: 15376 МиБ
...
ИТОГ: окружение готово
```
Стенд запустился с первого раза: да. Потребовалась только первичная загрузка образов (около 4 минут).

## 1. Источники
Логи (Kibana → Discover, data view app-logs)
Запрос: service : "gateway" and status >= 500. В период инцидента найдено 1507 записей. Пример записи:

```
{
  "@timestamp": "2026-11-19T02:45:07.451Z",
  "service": "gateway",
  "status": 504,
  "duration_ms": 4003,
  "trace_id": "6e9fec512c33cab819ee7eb6dc5f6fd3",
  "path": "/api/users/17/history"
}
```
Метрики (Prometheus → Graph)
Запрос: max_over_time(db_pool_in_use[15m]). На графике виден резкий скачок до значения 30.00 в 02:44 UTC (инстанс orders:3002), что означает полное исчерпание пула соединений сервиса orders.

Трейсы (Jaeger UI)
По `trace_id=6e9fec512c33cab819ee7eb6dc5f6fd3` найден трейс GET /api/users/17/history (длительность 21.14s). Цепочка спанов: gateway → orders. Внутри orders видны спаны pg-pool.connect длительностью 1.92s и 19.21s, но спана pg.query нет.

Ответы на вопросы:

В POST /api/checkout участвуют: gateway (принимает запрос) → orders (резервирует заказ) → payments (оплата). Также задействованы postgres (запись заказа) и redis (кэш истории).

Упавший запрос не дошёл до PostgreSQL. Он упал в orders на этапе получения соединения из пула (pg-pool.connect), до фактического выполнения SQL-запроса.

## 2. Timeline
Опорные точки времени взяты из evidence/loadgen_result.json и логов (время в UTC).

02:44:04 — Начало всплеска нагрузки (RPS 42) [metric] — sum(rate(http_requests_total[1m])) начинает расти; слой: пользователи.

02:44:08 — Пул соединений orders исчерпан до 30 [metric] — max_over_time(db_pool_in_use[15m]) фиксирует скачок до 30.00; слой: ресурсы/ПО.

02:44:08 — Первый 5xx у пользователей [log] — Kibana фиксирует status: 504 и duration_ms: 4003; слой: пользователи.

02:44:08 — Трейс упавшего запроса [trace] — 6e9fec512c33cab819ee7eb6dc5f6fd3 в Jaeger: ожидание pg-pool.connect 19.21s, спана pg.query нет (до БД не дошло).

## 3. Расхождения между источниками
Класс: metric_scrape_gap (разрыв метрической выборки).

Механизм: В config/prometheus.yml задан scrape_interval: 60s, а всплеск нагрузки длится 1596 / 42 ≈ 38 секунд. Метрики снимаются реже, чем развивается инцидент. Поэтому на графике db_pool_in_use пик выглядит как «полка», и точное время начала деградации по метрикам определить сложно.

Доказательство: Логи и трейсы показали точное время (02:44:08) и длительность (4 сек и 19 сек). Метрики же показывают лишь факт того, что пул был заполнен (30/30), но из-за редкого скрейпинга могут упустить пиковые значения длительности ожидания.

Влияние на расследование: По одним метрикам можно недооценить масштаб и момент пика. Поэтому ведущую роль сыграли логи и трейсы, а метрики использовались для подтверждения утилизации пула.

## 4. Исправление
Первопричина инцидента — отсутствие индекса по orders.user_id при 1 500 000 строк, что приводило к Seq Scan и удержанию соединений пула. Усугубляющим фактором был лимит CPU для PostgreSQL (0.5), который не справлялся с нагрузкой.

Шаги исправления:

Добавлен индекс в БД (в текущий volume и в config/db/init.sql для воспроизводимости):

```
CREATE INDEX CONCURRENTLY IF NOT EXISTS idx_orders_user_id ON orders(user_id);
Проверка: EXPLAIN ANALYZE показал Index Only Scan using idx_orders_user_id, время выполнения — 2.425 мс.
```

Увеличен лимит CPU для PostgreSQL в docker-compose.yml:

```
# было: cpus: 0.5
# стало: cpus: 2.0
```
Устранено расхождение metric_scrape_gap: в config/prometheus.yml изменен scrape_interval с 60s на 15s.

Оптимизирован пул соединений: ORDERS_DB_POOL_MAX увеличен с 30 до 40 (в .env).

Результаты повторного прогона (--phase after):

| Метрика | До (before) | После (after) |
|---|---|---|
| n_5xx | 1507 | 0 |
| users_affected | 100 | 0 |
| p95_ms | 4004 | 711 |

## 5. Выводы
Чтобы такой инцидент обнаруживался раньше и расследовался быстрее:

Настроить оповещения на ранние сигналы: рост db_pool_waiting и db_pool_in_use, рост доли slow query в логах.

Увеличить частоту скрейпинга метрик (до 15s), чтобы не пропускать короткие всплески.

Использовать pg_stat_statements для мониторинга планов запросов и своевременного добавления индексов.

Настроить дашборды RED (Rate, Errors, Duration) по всем сервисам.

Бонус: правило оповещения Prometheus:

```
groups:
  - name: lab2-alerts
    rules:
      - alert: OrdersDbPoolExhaustion
        expr: max_over_time(db_pool_waiting[5m]) > 0
        for: 1m
        labels: { severity: critical }
        annotations:
          summary: "orders: запросы ждут соединение с БД"
```