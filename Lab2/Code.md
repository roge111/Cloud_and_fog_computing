```
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/lab2_335189$ bash scripts/preflight.sh
== preflight 2026-11-19T02:32:38Z ==
Linux egor-LL5FAW 7.0.0-38-generic #38~24.04.4-Ubuntu SMP PREEMPT_DYNAMIC Mon Sep 14 16:37:11 UTC 2 x86_64 x86_64 x86_64 GNU/Linux
[ ok ] docker: Docker version 29.9.1, build dfc520d
[ ok ] docker compose: 5.6.0
[ ok ] память Docker: 15376 МиБ
архитектура: x86_64
[ ok ] vm.max_map_count=1048576
[ ok ] порт 3001 свободен
[ ok ] порт 5601 свободен
[ ok ] порт 8081 свободен
[ ok ] порт 9090 свободен
[ ok ] порт 9200 свободен
[ ok ] порт 16686 свободен
[ ok ] curl найден
[ ok ] python3 найден
ИТОГ: окружение готово
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/lab2_335189$ bash scripts/up.sh   
[+] up 92/92
 ✔ Image docker.elastic.co/kibana/kibana:8.13.4                Pulled     201.6s
 ✔ Image docker.elastic.co/elasticsearch/elasticsearch:8.13.4  Pulled     220.5s
 ✔ Image prom/prometheus:v2.53.0                               Pulled      42.0s
 ✔ Image redis:7.2-alpine                                      Pulled      42.0s
 ✔ Image postgres:16.4-alpine                                  Pulled      40.4s
 ✔ Image oliver006/redis_exporter:v1.62.0                      Pulled      35.0s
 ✔ Image docker.elastic.co/beats/filebeat:8.13.4               Pulled      92.2s
 ✔ Image jaegertracing/all-in-one:1.58.1                       Pulled      42.1s
 ✔ Image gcr.io/cadvisor/cadvisor:v0.49.1                      Pulled      64.1s
 ✔ Image quay.io/prometheuscommunity/postgres-exporter:v0.15.0 Pulled      38.9s
[+] Building 29.1s (17/17) FINISHED                                             
 => [internal] load local bake definitions                                 0.0s
 => => reading from stdin 1.76kB                                           0.0s
 => [orders internal] load build definition from Dockerfile                0.0s
 => => transferring dockerfile: 241B                                       0.0s
 => [gateway internal] load metadata for docker.io/library/node:20-alpine  1.7s
 => [gateway internal] load .dockerignore                                  0.0s
 => => transferring context: 53B                                           0.0s
 => [payments 1/6] FROM docker.io/library/node:20-alpine@sha256:fb4cd12c  10.2s
 => => resolve docker.io/library/node:20-alpine@sha256:fb4cd12c85ee03686f  0.0s
 => => sha256:fff4e2c1b189bf87d63ad8bd07f7f4eb288d6f2b6a07a8b 445B / 445B  0.3s
 => => sha256:b2cbbfe903b0821005780971ddc5892edcc4ce74c5a 1.26MB / 1.26MB  1.3s
 => => sha256:4feea04c154301db6f4a496efa397b3db96603b1c 43.23MB / 43.23MB  8.7s
 => => sha256:6a0ac1617861a677b045b7ff88545213ec31c0ff087 3.86MB / 3.86MB  2.2s
 => => extracting sha256:6a0ac1617861a677b045b7ff88545213ec31c0ff08763195  0.1s
 => => extracting sha256:4feea04c154301db6f4a496efa397b3db96603b1c009c797  1.3s
 => => extracting sha256:b2cbbfe903b0821005780971ddc5892edcc4ce74c5a48d82  0.0s
 => => extracting sha256:fff4e2c1b189bf87d63ad8bd07f7f4eb288d6f2b6a07a8bb  0.0s
 => [orders internal] load build context                                   0.1s
 => => transferring context: 105.98kB                                      0.0s
 => [orders 2/6] RUN apk add --no-cache tzdata                             2.9s
 => [orders 3/6] WORKDIR /app                                              0.1s
 => [payments 4/6] COPY package.json package-lock.json ./                  0.1s
 => [orders 5/6] RUN npm ci --omit=dev                                     6.4s
 => [orders 6/6] COPY . .                                                  0.2s
 => [gateway] exporting to image                                           7.0s
 => => exporting layers                                                    2.9s
 => => exporting manifest sha256:6d35de98eb17a5502c20a2e811f1b953a099e232  0.0s
 => => exporting config sha256:15a1da80a885b92111013100a7303780df3d34f93f  0.0s
 => => exporting attestation manifest sha256:2c26486281648ddd3b321a20bc03  0.1s
 => => exporting manifest list sha256:34a76f5be712dd69efa37eb7491accc7442  0.0s
 => => naming to docker.io/library/lab2-app:local                          0.0s
 => => unpacking to docker.io/library/lab2-app:local                       4.0s
 => [payments] exporting to image                                          7.0s
 => => exporting layers                                                    2.9s
 => => exporting manifest sha256:fc631fddebeeef8c4da868ddeb0504a0114f4528  0.0s
 => => exporting config sha256:062e2745bad10242bae79912c7d7da875a2704c93a  0.0s
 => => exporting attestation manifest sha256:6a3dec8b45bdd4a1f1cc06214cb5  0.1s
 => => exporting manifest list sha256:6f359e384a2402b3fd4bd22a124cea97e24  0.0s
 => => naming to docker.io/library/lab2-app:local                          0.0s
 => => unpacking to docker.io/library/lab2-app:local                       4.0s
 => [orders] exporting to image                                            7.0s
 => => exporting layers                                                    2.9s
 => => exporting manifest sha256:d8a547090b71779e36179738a9c09c4dfe77e96c  0.0s
 => => exporting config sha256:e8a0c2290dfbd8955959d5b8aeae0e37a244d116fc  0.0s
 => => exporting attestation manifest sha256:33eef9c6bb7b9047731949747e22  0.1s
 => => exporting manifest list sha256:3789a91681bfede06477d1930f2f5cb5460  0.0s
 => => naming to docker.io/library/lab2-app:local                          0.0s
 => => unpacking to docker.io/library/lab2-app:local                       3.9s
 => [payments] resolving provenance for metadata file                      0.1s
 => [gateway] resolving provenance for metadata file                       0.1s
 => [orders] resolving provenance for metadata file                        0.0s
[+] up 109/109
 ✔ Image docker.elastic.co/kibana/kibana:8.13.4                Pulled     201.6s
 ✔ Image docker.elastic.co/elasticsearch/elasticsearch:8.13.4  Pulled     220.5s
 ✔ Image prom/prometheus:v2.53.0                               Pulled      42.0s
 ✔ Image redis:7.2-alpine                                      Pulled      42.0s
 ✔ Image postgres:16.4-alpine                                  Pulled      40.4s
 ✔ Image oliver006/redis_exporter:v1.62.0                      Pulled      35.0s
 ✔ Image docker.elastic.co/beats/filebeat:8.13.4               Pulled      92.2s
 ✔ Image jaegertracing/all-in-one:1.58.1                       Pulled      42.1s
 ✔ Image gcr.io/cadvisor/cadvisor:v0.49.1                      Pulled      64.1s
 ✔ Image quay.io/prometheuscommunity/postgres-exporter:v0.15.0 Pulled      38.9s
 ✔ Image lab2-app:local                                        Built       29.2s
 ✔ Network lab2_default                                        Created      0.1s
 ✔ Volume lab2_applogs                                         Created      0.0s
 ✔ Volume lab2_esdata                                          Created      0.0s
 ✔ Container lab2-prometheus-1                                 Healthy     18.4s
 ✔ Container lab2-redis-1                                      Healthy     18.4s
 ✔ Container lab2-payments-1                                   Healthy     18.4s
 ✔ Container lab2-cadvisor-1                                   Healthy     31.4s
 ✔ Container lab2-elasticsearch-1                              Healthy     18.4s
 ✔ Container lab2-jaeger-1                                     Healthy     18.4s
 ✔ Container lab2-postgres-1                                   Healthy     18.4s
 ... 6 more
Kibana data view: HTTP 200
Стенд готов. Адреса интерфейсов: см. variant.md
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/lab2_335189$ bash scripts/run_incident.sh 
[+] run 4/4
 ✔ Container lab2-gateway-1  Running                                        0.0s
 ✔ Container lab2-postgres-1 Healthy                                        0.5s
 ✔ Container lab2-orders-1   Healthy                                        1.0s
 ✔ Container lab2-redis-1    Healthy                                        0.5s
Container lab2-gateway-1 Waiting 
Container lab2-gateway-1 Healthy 
Container lab2-loadgen-run-463a54a4ff5a Creating 
Container lab2-loadgen-run-463a54a4ff5a Created 
Прогрев кэша: 100 пользователей...
Фаза before: 2285 запросов (спокойная фаза 380, всплеск 1596, хвост 309). Ожидаемая длительность ≈ 87 с.
  отправлено 200/2285, ответов 196
  отправлено 400/2285, ответов 381
  отправлено 600/2285, ответов 500
  отправлено 800/2285, ответов 727
  отправлено 1000/2285, ответов 915
  отправлено 1200/2285, ответов 1120
  отправлено 1400/2285, ответов 1316
  отправлено 1600/2285, ответов 1508
  отправлено 1800/2285, ответов 1715
  отправлено 2000/2285, ответов 1965
  отправлено 2200/2285, ответов 2169

Готово: запросов 2285, ошибок 1507, p95 4004 мс. Результат: /evidence/loadgen_result.json

=== ТИКЕТ ===
Обращение в поддержку: около 02:44 UTC часть пользователей получила ошибки 5xx.
Установите причину и восстановите цепочку событий по трём источникам (трейсы, логи, метрики).
=============
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/lab2_335189$ 


evidence/loadgen_result.json
{
  "phase": "before",
  "run_id": "before-mwmy6fb3-b52e16",
  "seed_tag": "44a70ceab6fcb993",
  "n_total": 2285,
  "n_5xx": 1507,
  "users_affected": 100,
  "first_5xx_utc": "2026-11-19T02:44:08Z",
  "start_utc": "2026-11-19T02:43:37Z",
  "end_utc": "2026-11-19T02:45:07Z",
  "burst_start_utc": "2026-11-19T02:44:04Z",
  "p95_ms": 4004,
  "sig": "33ec3c6c73c9058ee59d86583689b462aecd44b288c146519b09e1d7baa1a21f"
}egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/lab2_335189$ 



```