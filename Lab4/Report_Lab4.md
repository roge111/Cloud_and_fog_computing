# Отчёт по ЛР4. Kubernetes: диагностика и устранение неисправности проб (probes)

**Студент:** Батаргин Егор Александрович (335189), группа OTV1

**Кластер:** minikube, драйвер docker, 1 нода (control-plane).

**Стек:** `hang-app` (Deployment `nginx:alpine`, 2 реплики) + Service `hang-service`.

---

## 1. Развертывание кластера

Kubernetes-кластер был развернут локально с помощью minikube с драйвером Docker.

```bash
curl -LO https://storage.googleapis.com/minikube/releases/latest/minikube_latest_amd64.deb
sudo dpkg -i minikube_latest_amd64.deb
minikube start --driver=docker
```

Проверка статуса кластера:

```bash
kubectl get nodes
```

```text
NAME       STATUS   ROLES           AGE   VERSION
minikube   Ready    control-plane   2m    v1.37.0
```

Версия kubectl: `Client Version: v1.31.14`.

## 2. Развертывание неисправного манифеста

Были созданы манифесты Deployment и Service. Встроенная ловушка: пробы контейнера настроены через `tcpSocket`, что делает их слепыми к зависанию прикладного процесса.

`broken_manifest.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hang-app
spec:
  replicas: 2
  selector:
    matchLabels: {app: probe-demo}
  template:
    metadata:
      labels: {app: probe-demo}
    spec:
      containers:
      - name: app
        image: nginx:alpine
        ports: [{containerPort: 80}]
        livenessProbe:
          tcpSocket:
            port: 80
          periodSeconds: 5
          failureThreshold: 2
        readinessProbe:
          tcpSocket:
            port: 80
          periodSeconds: 3
          failureThreshold: 2
---
apiVersion: v1
kind: Service
metadata:
  name: hang-service
spec:
  selector: {app: probe-demo}
  ports: [{port: 80, targetPort: 80}]
```

Деплой и наблюдение:

```bash
kubectl apply -f broken_manifest.yaml
kubectl get pods -l app=probe-demo -w
```

```text
NAME                        READY   STATUS              RESTARTS   AGE
hang-app-84fb49d95f-48xcq   0/1     ContainerCreating   0          0s
hang-app-84fb49d95f-x5sff   0/1     ContainerCreating   0          0s
hang-app-84fb49d95f-x5sff   1/1     Running             0          14s
hang-app-84fb49d95f-48xcq   1/1     Running             0          15s
```

## 3. Воспроизведение неисправности: зависание приложения

Для имитации зависания приложения процессы nginx были заморожены сигналом `SIGSTOP`:

```bash
POD=$(kubectl get pod -l app=probe-demo -o jsonpath='{.items[0].metadata.name}')
kubectl exec $POD -- sh -c 'kill -STOP $(pgrep nginx)'
```

Проверка состояний процессов:

```bash
kubectl exec $POD -- sh -c 'ps -o pid,stat,comm'
```

```text
PID   STAT COMMAND
    1 S    nginx
   30 T    nginx
   31 T    nginx
   ... (все worker-процессы в состоянии T — stopped)
   41 T    nginx
   69 R    ps
```

**Примечание:** master-процесс nginx (PID 1) остаётся в состоянии `S`: ядро Linux не применяет stop-сигналы к PID 1 внутри контейнера (защита init-процесса). Замораживаются все worker-процессы — для обработки HTTP-запросов некому, приложение фактически мертво. Слушающий сокет при этом продолжает жить на уровне ядра — именно это делает tcpSocket-пробу слепой.

## 4. Демонстрация «слепоты» tcpSocket-проб

Проверка статуса подов и endpoints после заморозки:

```bash
kubectl get pods -l app=probe-demo
kubectl get endpointslices -l kubernetes.io/service-name=hang-service
```

```text
NAME                        READY   STATUS    RESTARTS   AGE
hang-app-84fb49d95f-48xcq   1/1     Running   0          4m5s
hang-app-84fb49d95f-x5sff   1/1     Running   0          4m5s

NAME                 ADDRESSTYPE   PORTS   ENDPOINTS               AGE
hang-service-czkfb   IPv4          80      10.244.0.3,10.244.0.4   4m5s
```

Kubernetes не заметил зависания: поды «здоровы», замороженная реплика осталась в балансировке.

Прямой запрос в замороженный под:

```bash
POD_IP=$(kubectl get pod $POD -o jsonpath='{.status.podIP}')
kubectl run test --rm -it --image=curlimages/curl -- curl -m 3 http://$POD_IP
```

```text
curl: (28) Operation timed out after 3001 milliseconds with 0 bytes received
```

TCP-рукопожатие ядро завершает (сокет жив), но HTTP-ответа нет — подтверждение зависания приложения при «зелёных» пробах.

Эффект на уровне сервиса (часть запросов попадает в мёртвую реплику):

```bash
kubectl run test2 --rm -it --image=curlimages/curl -- \
  sh -c 'for i in $(seq 1 6); do curl -m 3 -s -o /dev/null -w "%{http_code}\n" http://hang-service; done'
```

```text
000
200
200
200
200
200
```

Первый запрос завис в мёртвой реплике (000 — таймаут), остальные попали в живую. Пользовательский трафик деградирует, при этом все проверки Kubernetes «зелёные».

## 5. Причина неисправности

Проба `tcpSocket` проверяет только возможность установить TCP-соединение на порт 80. TCP-handshake обрабатывается ядром ОС: слушающий сокет принадлежит ядру и остаётся открытым даже когда все пользовательские процессы контейнера заморожены (`SIGSTOP`). Следовательно, tcpSocket-проба валидирует доступность ядра/сетевого стека, а не работоспособность приложения.

## 6. Исправление

Пробы заменены на `httpGet` с коротким таймаутом — проба требует реального HTTP-ответа от рабочего процесса nginx.

`fixed_manifest.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: hang-app
spec:
  replicas: 2
  selector:
    matchLabels: {app: probe-demo}
  template:
    metadata:
      labels: {app: probe-demo}
    spec:
      containers:
      - name: app
        image: nginx:alpine
        ports: [{containerPort: 80}]
        livenessProbe:
          httpGet:
            path: /
            port: 80
          periodSeconds: 5
          timeoutSeconds: 2
          failureThreshold: 2
        readinessProbe:
          httpGet:
            path: /
            port: 80
          periodSeconds: 3
          timeoutSeconds: 2
          failureThreshold: 2
---
apiVersion: v1
kind: Service
metadata:
  name: hang-service
spec:
  selector: {app: probe-demo}
  ports: [{port: 80, targetPort: 80}]
```

Повторный деплой:

```bash
kubectl apply -f fixed_manifest.yaml
kubectl rollout status deployment/hang-app
```

```text
deployment.apps/hang-app configured
service/hang-service unchanged
deployment "hang-app" successfully rolled out
```

## 7. Проверка исправленного манифеста

Заморозка выполняется повторно на новом поде:

```bash
POD=$(kubectl get pod -l app=probe-demo -o jsonpath='{.items[0].metadata.name}')
kubectl exec $POD -- sh -c 'kill -STOP $(pgrep nginx)'
```

На этот раз Kubernetes обнаруживает зависание за секунды: readiness-проба не получает HTTP-ответ, под выводится из балансировки:

```bash
kubectl get pods -l app=probe-demo
```

```text
NAME                        READY   STATUS    RESTARTS   AGE
hang-app-6497d56879-g4dsg   0/1     Running   0          42s
hang-app-6497d56879-vnpd6   1/1     Running   0          41s
```

Через ~10 секунд liveness-проба исчерпывает `failureThreshold` и kubelet перезапускает контейнер:

```text
NAME                        READY   STATUS    RESTARTS      AGE
hang-app-6497d56879-g4dsg   1/1     Running   1 (54s ago)   101s
hang-app-6497d56879-vnpd6   1/1     Running   0             100s
```

События проб из `kubectl describe pod` (документированное подтверждение работы httpGet):

```text
Warning  Unhealthy  108s (x2 over 113s)  kubelet  Liveness probe failed: Get "http://10.244.0.7:80/": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
Normal   Killing    108s                 kubelet  Container app failed liveness probe, will be restarted
Warning  Unhealthy  79s (x13 over 113s)  kubelet  Readiness probe failed: Get "http://10.244.0.7:80/": context deadline exceeded (Client.Timeout exceeded while awaiting headers)
Normal   Created    78s (x2 over 2m5s)   kubelet  Container created
Normal   Started    78s (x2 over 2m5s)   kubelet  Container started
```

Хронология: readiness-проба 13 раз не дождалась HTTP-ответа (`context deadline exceeded`) и держала под вне балансировки; liveness-проба дважды превысила таймаут — kubelet убил и перезапустил контейнер (`Killing`), после чего под вернулся в `1/1`. `SIGSTOP` не переживает перезапуск контейнера — nginx снова работоспособен.

## 8. Выводы

В ходе лабораторной работы был развернут minikube-кластер и исследован антипаттерн конфигурации Kubernetes-проб. Было воспроизведено зависание приложения (заморозка nginx-воркеров сигналом `SIGSTOP`) и продемонстрировано, что проба `tcpSocket` неспособна его обнаружить: слушающий сокет живёт в ядре, TCP-handshake завершается успешно, под остаётся «здоровым» и в балансировке, а пользовательские запросы в мёртвую реплику зависают по таймауту. После замены проб на `httpGet` то же зависание детектируется за секунды: readiness выводит реплику из балансировки, liveness перезапускает контейнер.

Ключевой вывод: **tcpSocket-проба валидирует сетевой стек (ядро), а не приложение** — любые зависания пользовательского пространства (deadlock, SIGSTOP, исчерпание воркеров) для неё невидимы. `httpGet`-проба требует полноценного HTTP-ответа от рабочего процесса и корректно детектирует зависание. Для production-сервисов рекомендуется: указывать `timeoutSeconds` явно (меньше ожидаемого времени ответа), настраивать readiness для вывода из балансировки и liveness — для перезапуска, и никогда не считать TCP-доступность признаком здоровья прикладной логики.

**Навыки:** работа с Kubernetes-кластером (minikube), деплой Deployment и Service, понимание механики liveness/readiness-проб, диагностика через `kubectl describe pod`, `endpointslices`, имитация отказов через `SIGSTOP`.
