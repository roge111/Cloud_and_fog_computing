# Отчёт по ЛР3. Docker Swarm: диагностика и устранение неисправности

**Студент:** Батаргин Егор Александрович (335189), группа OTV1

**Топология:** 5 менеджеров, 0 воркеров. Storage driver: `vfs`.

**Стек:** `shop` (redis, frontend, payment-processor).

---

## 1. Развертывание кластера

Для выполнения задания был поднят кластер из 5 нод с помощью Docker-in-Docker (DinD). Все ноды — менеджеры, в соответствии с `topology.md`.

Команды для инициализации (первая нода):

```bash
docker swarm init --advertise-addr 172.21.0.2
docker swarm join-token manager
```

Команды для присоединения остальных нод (на примере node2):

```bash
docker exec -it node2 sh
docker swarm join --token SWMTKN-1-6c0mp8z24psjh1l6b8v5f6ajrtgistrwwa29uwcuhldi2r7a6e-byfvc391f8e8fl859f9kgu4nl 172.21.0.2:2377
```

Проверка статуса кластера:

```text
/ # docker node ls
ID                            HOSTNAME       STATUS    AVAILABILITY   MANAGER STATUS   ENGINE VERSION
ucyzpso9ignnnixua4yfzy5if     0b39e2ca97ed   Ready     Active         Reachable        29.10.0
2prplfcryqp6tqwvlpfe51fpl     4f1f5b65fb65   Ready     Active         Reachable        29.10.0
kbx83q1du5t0nc71w8fr7dj9q *   8d3b5056561c   Ready     Active         Leader           29.10.0
ki560hcuaiprzyt243876okjg     a159e39bb016   Ready     Active         Reachable        29.10.0
6j4g6e3taybhcup4ld5d63ki4     d059f4e8e510   Ready     Active         Reachable        29.10.0
```

## 2. Обнаружение проблемы

После деплоя стека командой:

```bash
docker stack deploy -c stack.yml shop
```

Была выполнена проверка статуса сервисов:

```bash
docker stack services shop
```

Результат первого деплоя:

```text
ID             NAME                     MODE         REPLICAS   IMAGE                       PORTS
z5ejv7f3knkw   shop_frontend            replicated   0/3        yourrepo/flask-counter:v1   *:8080->5000/tcp
tpt2k8hetkz1   shop_payment-processor   replicated   0/2        yourrepo/payment-stub:v1
g0epp6u4n8l0   shop_redis               replicated   0/1        redis:7-alpine
```

Диагностика `shop_redis`:

```bash
docker service ps shop_redis
```

Вывод:

```text
ID             NAME           IMAGE            NODE      DESIRED STATE   CURRENT STATE                ERROR                              PORTS
l1zvlwpkmlmk   shop_redis.1   redis:7-alpine             Running         Pending about a minute ago   "no suitable node (scheduling …"
```

Диагностика `shop_frontend`:

```bash
docker service ps shop_frontend
```

Вывод (фрагмент):

```text
ID             NAME                  IMAGE                       NODE           DESIRED STATE   CURRENT STATE             ERROR                              PORTS
ytuxpqhqqyq4   shop_frontend.1       yourrepo/flask-counter:v1   4f1f5b65fb65   Ready           Rejected 1 second ago     "pull access denied for yourre…"
```

## 3. Причина неисправности

### Причина 1 (встроенная ловушка)

В файле `stack.yml` для сервиса `redis` задано ограничение размещения:

```yaml
placement:
  constraints:
    - node.role == worker
```

Однако по условию задания (`topology.md`) в кластере 0 воркеров — все 5 нод являются менеджерами. Планировщик Swarm не может найти ноду с ролью `worker`, поэтому задача остается в статусе `Pending` с ошибкой `no suitable node`.

### Причина 2 (техническая)

Образы `yourrepo/flask-counter:v1` и `yourrepo/payment-stub:v1` являются заглушками и не существуют в Docker Hub, поэтому задачи не могут быть запущены (`pull access denied`).

## 4. Исправление

**Шаг 1.** Удалено ограничение `placement` для сервиса `redis` (теперь он может запускаться на менеджерах).

**Шаг 2.** Образы-заглушки заменены на реальные для проверки работоспособности кластера:

- `frontend`: `yourrepo/flask-counter:v1` → `nginx:alpine` (порт изменен с 5000 на 80);
- `payment-processor`: `yourrepo/payment-stub:v1` → `busybox` (команда `sleep 3600`).

Исправленный `stack.yml`:

```yaml
version: "3.8"

services:
  redis:
    image: redis:7-alpine
    networks:
      - backend
    deploy:
      replicas: 1
      # constraint node.role == worker удален

  frontend:
    image: nginx:alpine
    ports:
      - "8080:80"
    networks:
      - backend
    deploy:
      replicas: 3
      update_config:
        parallelism: 2
        failure_action: rollback
        order: start-first

  payment-processor:
    image: busybox
    command: ["sleep", "3600"]
    labels:
      - "com.company.data-class=payment-sensitive"
    networks:
      - backend
    deploy:
      replicas: 2

networks:
  backend:
    driver: overlay
    driver_opts: {}
```

Повторный деплой:

```bash
docker cp stack.yml node1:/stack.yml
docker exec -it node1 sh
docker stack deploy -c /stack.yml shop
```

Результат после исправления:

```text
ID             NAME                     MODE         REPLICAS   IMAGE            PORTS
z5ejv7f3knkw   shop_frontend            replicated   3/3        nginx:alpine     *:8080->80/tcp
tpt2k8hetkz1   shop_payment-processor   replicated   2/2        busybox:latest
g0epp6u4n8l0   shop_redis               replicated   1/1        redis:7-alpine
```

Все сервисы запущены, кластер работает.

## 5. Выводы

В ходе лабораторной работы был развернут кластер Docker Swarm из 5 менеджеров (без воркеров) и задеплоен стек `shop`. С помощью диагностических команд (`docker service ps`, `docker node ls`) была обнаружена встроенная неисправность: сервис `redis` имел constraint `node.role == worker`, но в кластере не было воркеров. После удаления constraint и замены несуществующих образов на реальные стек успешно запустился.

**Навыки:** работа с Docker Swarm, диагностика планировщика (`Pending`, `Rejected`), понимание ролей нод и constraints, деплой стека через `docker stack deploy`.
