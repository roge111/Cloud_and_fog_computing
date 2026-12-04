# Инженерный отчет по практической работе
Тема: Управление ресурсами и жесткими квотами на Edge-узлах (MINC / MicroShift)
Студент: Батаргин Егор Александрович (группа P3430)
Дата: 17.11.2026

## 1. Индивидуальный опыт и трудности при развертывании стенда
При выполнении Этапа 0 (подготовка стенда) я столкнулся с несколькими трудностями на своей ОС (Ubuntu):

Установка Podman: Podman был установлен из стандартного репозитория (apt install podman). Проверка sudo podman info | grep -i rootless подтвердила режим rootless: false, что соответствует требованиям MINC.

Зависание при скачивании образов: Первый запуск sudo podman run hello-world завис на этапе Trying to pull.... Оказалось, что образ просто долго скачивается из Docker Hub (проблема сети/скорости). Решилось ожиданием.

Установка утилиты minc: Команда minc --version выдавала ошибку, так как в данной версии утилиты используется синтаксис minc version.

Установка oc: Утилита oc не ставится через apt. Пришлось скачивать бинарник вручную с официального зеркала OpenShift (mirror.openshift.com) и перемещать в `/usr/local/bin/`.

Настройка доступа: Изначально oc get nodes выдавал ошибку Missing or incomplete configuration info. Проблема решилась генерацией конфигурации через 

```
minc generate-kubeconfig.
```

Политики безопасности (PSA): При создании первого пода возникла ошибка violates PodSecurity "restricted:latest". Так как лабораторная работа подразумевает запуск тестовых (небезопасных) контейнеров, я ослабил политику для тестового неймспейса командой: 
```
oc label namespace edge-test pod-security.kubernetes.io/enforce=privileged --overwrite
```

## 2. Логи OOM-Kill (Этап 1)
При запуске пода memory-hog-pod без ограничений ресурсов, он быстро исчерпал доступную память узла. Kubelet зафиксировал сбой и перезапустил под (Restart Count: 3). Фрагмент вывода `oc describe pod memory-hog-pod -n edge-test`:
```
text
    Last State:     Terminated
      Reason:       OOMKilled
      Exit Code:    137
      Started:      Tue, 17 Nov 2026 20:08:28 +0300
      Finished:     Tue, 17 Nov 2026 20:08:40 +0300
    Ready:          False
    Restart Count:  3
```
Код выхода 137 (128 + 9) означает, что процесс был принудительно завершен сигналом SIGKILL от OOM-killer ядра Linux.

## 3. Настройка QoS (Этап 2)
При создании пода limited-pod с явно заданными requests и limits (причем они не равны друг другу), под получил класс обслуживания Burstable. Команда `oc get pod limited-pod -n edge-test -o jsonpath='{.status.qosClass}'` вернула Burstable.

## 4. Установка и проверка ResourceQuota (Этап 3)
Была создана квота edge-env-quota для ограничения суммарного потребления ресурсов в namespace edge-test.
На момент проверки квота уже учитывала запущенный под limited-pod:

```
Resource         Used   Hard
--------         ----   ----
limits.cpu       500m   1
limits.memory    128Mi  512Mi
pods             1      3
requests.cpu     100m   500m
requests.memory  64Mi   256Mi
```

При попытке развернуть второй под (big-pod), запрашивающий 400Mi памяти, API-сервер MINC заблокировал создание, вернув ошибку Forbidden:

```
Error from server (Forbidden): error when creating "big-pod.yaml": pods "big-pod" is forbidden: exceeded quota: edge-env-quota, requested: limits.memory=400Mi,requests.memory=400Mi, used: limits.memory=128Mi,requests.memory=64Mi, limited: limits.memory=512Mi,requests.memory=256Mi
```
Это доказывает, что механизм квот работает и предотвращает перегрузку Edge-узла сторонними или неконтролируемыми процессами.

## 5. Анализ квот: Requests vs Limits, Memory vs CPU

Requests (Запросы) — это гарантированный объем ресурсов, который планировщик (Scheduler) резервирует на узле для конкретного пода. Если узел не может предоставить запрошенный requests, под не будет запущен (статус Pending). Requests также влияют на распределение ресурсов при нехватке.

Limits (Лимиты) — это жесткий потолок (максимум) потребления ресурсов.

Почему превышение limits.memory убивает процесс, а limits.cpu — только замедляет?

Память (RAM) — это невозобновляемый ресурс. Ядро Linux не может «попросить» приложение подождать, если память закончилась. Если контейнер пытается выделить памяти больше, чем позволяет limits.memory, срабатывает механизм ядра OOM-killer (Out-Of-Memory), который мгновенно убивает процесс (SIGKILL, Exit Code 137), чтобы спасти операционную систему узла от зависания.

Процессор (CPU) — это возобновляемый ресурс (кванты времени). Если контейнер пытается использовать больше CPU, чем указано в limits.cpu, CFS (Completely Fair Scheduler) в ядре Linux просто перестает выделять ему процессорное время до наступления следующего кванта. Контейнер не умирает, а испытывает троттлинг — его выполнение искусственно замедляется, но он продолжает работать.