### Вариант C: «Слепая TCP-проба при зависании процесса»

* **Суть антипаттерна:** Приложение зависло (deadlock / остановка основного потока), но сокет в ядре ОС остался открытым и принимает TCP-рукопожатия. Инженер использовал `tcpSocket` для проверки здоровья, из-за чего Kubernetes считает мертвый под полностью здоровым.
* **Исходный манифест (`broken_manifest.yaml`):**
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


* **Инъекция сбоя:** Заморозьте рабочие процессы внутри одного из подов сигналом `SIGSTOP`:
```bash
POD=$(kubectl get pod -l app=probe-demo -o jsonpath='{.items[0].metadata.name}')
kubectl exec $POD -- kill -STOP 1

```


*(Примечание: если PID 1 защищен от `SIGSTOP` в конкретной версии ядра, заморозьте дочерний worker-процесс: `kubectl exec $POD -- sh -c 'kill -STOP $(pgrep -n nginx)'`).*
* **Ожидаемый эффект:** Проверьте доступность через временный curl-под (`kubectl run test --rm -it --image=curlimages/curl -- curl -m 3 http://hang-service`): запрос к зависшему поду виснет по таймауту, но пробы остаются зелеными (`READY 1/1`, `RESTARTS 0`), а под не удаляется из `EndpointSlice`.
* **Задача на исправление:** Замените слепые `tcpSocket` проверки на полноценные прикладные HTTP-пробы (`httpGet` на путь `/` с `timeoutSeconds: 2`), которые требуют реального ответа от рабочего потока веб-сервера.