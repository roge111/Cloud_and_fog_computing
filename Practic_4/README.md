# Практическая работа №4 
по теме: "Docker Swarm"
---
Выполнил: Батаргин Егор Александрович
Группа: P3430
ИСУ: 335189
---
## Этап 0 (Подготовка и инициализация кластера)

Сначала надо инфициализировать лоакльный одноузловой Swarm-кластер. 
```
docker swarm init --advertise-addr 127.0.0.1
```
Однако у меня возникла следующая ошибка

```
permission denied while trying to connect to the docker API at unix:///var/run/docker.sock
```

Это ошибка доступа. То есть я пытаюсь управлять Docker в роли обычного пользователя. Добавим пользователя в группу docker

```
sudo usermod -aG docker $USER
```
И применим изменения в текущей сессии

```
newgrp docker
```


Повторяем команду и получаем следующее сообщение:
```
Swarm initialized: current node (rvd0fmfp64ag1zrqfypypxl90) is now a manager.

To add a worker to this swarm, run the following command:

    docker swarm join --token SWMTKN-1-2niuuezjcxfitglk9hk7j5q1a09a2bgmlj5nx6beyr6q1p0vpe-d5xkswz53au13end8qmzruxfw 127.0.0.1:2377

To add a manager to this swarm, run 'docker swarm join-token manager' and follow the instructions.
```

Теперь выполним команду создания директории `swarm-lab` и сохраним в нее `docker-stack.yml`:
```
docker stack deploy -c docker-stack.yml web-stack
```


В ответ получим 

```
Since --detach=false was not specified, tasks will be created in the background.
In a future release, --detach=false will become the default.
Creating network web-stack_default
Creating service web-stack_app-node
```

Проверим запуск

```
docker stack services web-stack
docker stack ps web-stack
```

```
ID             NAME                 MODE         REPLICAS   IMAGE                        PORTS
tutfd3al0ku6   web-stack_app-node   replicated   3/3        hashicorp/http-echo:latest   *:8080->5678/tcp
ID             NAME                   IMAGE                        NODE          DESIRED STATE   CURRENT STATE           ERROR     PORTS
yda4b9ef037f   web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 5 minutes ago             
ky3jvapttixl   web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 5 minutes ago             
adycxpbgq6go   web-stack_app-node.3   hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 5 minutes ago             
```


Или так можно проверить:

```
docker stack services web-stack
docker service ps web-stack_app-node
```
Вывод:

```
ID             NAME                 MODE         REPLICAS   IMAGE                        PORTS
tutfd3al0ku6   web-stack_app-node   replicated   3/3        hashicorp/http-echo:latest   *:8080->5678/tcp
ID             NAME                   IMAGE                        NODE          DESIRED STATE   CURRENT STATE           ERROR     PORTS
yda4b9ef037f   web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 8 minutes ago             
ky3jvapttixl   web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 8 minutes ago             
adycxpbgq6go   web-stack_app-node.3   hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 8 minutes ago 
```


## Этап 1 (Исследование Routing Mesh и Балансировки)

Проверим работу балансировщика

```
for i in {1..10}; do curl -s http://localhost:8080; echo ""; done
```

Вывод следующий:

```
Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}

Hello from Swarm! Container ID: {{.Container.ID}}
```

Проблема в том, что переменная {{.Container.ID}} не подставляется, потому что http-echo получает её как обычный текст.

То есть Swarm передаёт контейнеру буквальную строку `-text=Hello from Swarm! Container ID: {{.Container.ID}}`, и `http-echo` честно выводит её как есть.

Образ `hashicorp/http-echo` не поддерживает динамическую подстановку переменных окружения в текст ответа. Поэтому для демонстрации работы балансировщика использовался стандартный текст. Работа Ingress Mesh подтверждается тем, что сервис имеет 3 запущенные реплики (задачи), и при отказе одной из них (принудительной остановке) сервис остаётся доступным, а Swarm перераспределяет нагрузку.


## Этап 2 (Масштабирование)

Выполним масштабирование вверх

```
docker service scale web-stack_app-node=6
```

И выполним проверку:

```
docker service ps web-stack_app-node
```

Общий результат следующий

```
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/Practic_4$ docker service scale web-stack_app-node=6
web-stack_app-node scaled to 6
overall progress: 6 out of 6 tasks 
1/6: running   
2/6: running   
3/6: running   
4/6: running   
5/6: running   
6/6: running   
verify: Service web-stack_app-node converged 
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/Practic_4$ docker service ps web-stack_app-node
ID             NAME                       IMAGE                        NODE          DESIRED STATE   CURRENT STATE             ERROR                         PORTS
3bpo6lvkdqm4   web-stack_app-node.1       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 8 seconds ago                                   
s3qmo7q1p2fs    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 13 seconds ago     "task: non-zero exit (127)"   
n8oy7tbrcr5t    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 18 seconds ago     "task: non-zero exit (127)"   
uf5bbvjmaax9    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 24 seconds ago     "task: non-zero exit (127)"   
irstktxojwnb    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 30 seconds ago     "task: non-zero exit (127)"   
ebfwtbff02qi   web-stack_app-node.2       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 7 seconds ago                                   
ii89kdcvrriu    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 13 seconds ago     "task: non-zero exit (127)"   
k7wrmbdhdvyd    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 18 seconds ago     "task: non-zero exit (127)"   
u6os2hszj05l    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 24 seconds ago     "task: non-zero exit (127)"   
t556iymxisbf    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 29 seconds ago     "task: non-zero exit (127)"   
i7wc03xsq21v   web-stack_app-node.3       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 10 seconds ago                                  
wl0p9dc2bk0i    \_ web-stack_app-node.3   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Shutdown 10 seconds ago                                 
cqt2so4b1bv2   web-stack_app-node.4       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 6 seconds ago                                   
2nqt2kn27llt    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 14 seconds ago     "task: non-zero exit (127)"   
gxpucycnptbs    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 20 seconds ago     "task: non-zero exit (127)"   
4107sj0qbm0a    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 26 seconds ago     "task: non-zero exit (127)"   
ok2xtsahpjnj    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 32 seconds ago     "task: non-zero exit (127)"   
iipbbqn1ux3t   web-stack_app-node.5       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 6 seconds ago                                   
cgu829rixcg5   web-stack_app-node.6       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running 6 seconds ago                                   

```

Теперь выполним масштабирование вниз

```
docker service scale web-stack_app-node=2
```

И сразу проверку:

```
docker service ps web-stack_app-node
```
Общий результат:

```
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/Practic_4$ docker service scale web-stack_app-node=2
web-stack_app-node scaled to 2
overall progress: 2 out of 2 tasks 
1/2: running   
2/2: running   
verify: Service web-stack_app-node converged 
egor@egor-LL5FAW:~/ITMO_Univers/Облачные и туманные вычисления/Practic_4$ docker service ps web-stack_app-node
ID             NAME                       IMAGE                        NODE          DESIRED STATE   CURRENT STATE                 ERROR                         PORTS
3bpo6lvkdqm4   web-stack_app-node.1       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running about a minute ago                                  
s3qmo7q1p2fs    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed about a minute ago     "task: non-zero exit (127)"   
n8oy7tbrcr5t    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed about a minute ago     "task: non-zero exit (127)"   
uf5bbvjmaax9    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
irstktxojwnb    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
ebfwtbff02qi   web-stack_app-node.2       hashicorp/http-echo:latest   egor-LL5FAW   Running         Running about a minute ago                                  
ii89kdcvrriu    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed about a minute ago     "task: non-zero exit (127)"   
k7wrmbdhdvyd    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed about a minute ago     "task: non-zero exit (127)"   
u6os2hszj05l    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
t556iymxisbf    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
wl0p9dc2bk0i   web-stack_app-node.3       hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Shutdown about a minute ago                                 
2nqt2kn27llt   web-stack_app-node.4       hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed about a minute ago     "task: non-zero exit (127)"   
gxpucycnptbs    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
4107sj0qbm0a    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
ok2xtsahpjnj    \_ web-stack_app-node.4   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Failed 2 minutes ago          "task: non-zero exit (127)"   
```

Что видно:

- В самом верху остались только 2 задачи (.1 и .2) в статусе Running — это те контейнеры, которые продолжают работать.
- Все остальные задачи (.3, .4 и дубликаты падавших ранее) получили статус Shutdown и Complete (или Failed, если падали до этого).
-Команда завершилась с сообщением converged.

## Этап 3 ( Хаос-инженерия и Петля согласования (Reconciliation Loop))

Вернем число реплик до 3-х

```
docker service scale web-stack_app-node=3
```

Запускаем мониторинг во втором окне

```
sudo watch -n 1 docker service ps web-stack_app-node
```
Команда `watch` будет обновлять список задач каждую секунду. Вы увидите, как статусы меняются в реальном времени


 C помощью `docker ps | grep web-stack` найдем ID работающего контейнера

 ```
 3fb420b99621   hashicorp/http-echo:latest   "/http-echo '-text=H…"   About a minute ago   Up About a minute   5678/tcp   web-stack_app-node.3.vm0tpb6pxzm3z92fpzlvq0dlt
bed38ce1da49   hashicorp/http-echo:latest   "/http-echo '-text=H…"   5 minutes ago        Up 5 minutes       5678/tcp   web-stack_app-node.2.ebfwtbff02qicj2ev07cm3psw
b169c4bad121   hashicorp/http-echo:latest   "/http-echo '-text=H…"   5 minutes ago        Up 5 minutes       5678/tcp   web-stack_app-node.1.3bpo6lvkdqm4knppe4e9bncci
```

И убьем:
```
docker rm -f 3fb420b99621
```

Результат:

```
ID             NAME                       IMAGE                        NODE          DESIRED STATE   CU
RRENT STATE                ERROR                         PORTS
3bpo6lvkdqm4   web-stack_app-node.1       hashicorp/http-echo:latest   egor-LL5FAW   Running         Ru
nning 8 minutes ago
s3qmo7q1p2fs    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
n8oy7tbrcr5t    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
uf5bbvjmaax9    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
irstktxojwnb    \_ web-stack_app-node.1   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
ebfwtbff02qi   web-stack_app-node.2       hashicorp/http-echo:latest   egor-LL5FAW   Running         Ru
nning 8 minutes ago
ii89kdcvrriu    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
k7wrmbdhdvyd    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
u6os2hszj05l    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
t556iymxisbf    \_ web-stack_app-node.2   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled 8 minutes ago         "task: non-zero exit (127)"
z32wpgl7lbo7   web-stack_app-node.3       hashicorp/http-echo:latest   egor-LL5FAW   Running         Ru
nning about a minute ago
vm0tpb6pxzm3    \_ web-stack_app-node.3   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Fa
iled about a minute ago    "task: non-zero exit (137)"
wl0p9dc2bk0i    \_ web-stack_app-node.3   hashicorp/http-echo:latest   egor-LL5FAW   Shutdown        Sh
utdown 8 minutes ago
```

Обращаем внимание на строку следующую:

```
vm0tpb6pxzm3 \_ web-stack_app-node.3 ... Failed about a minute ago "task: non-zero exit (137)"
```
Это убитый контейнер. Swarm увидел, что вы применили силу (-f), процесс получил сигнал SIGKILL, поэтому код выхода 137 (128 + 9)

## Этап 4 (Итог/Отчет)

### 1. Индивидуальный опыт и решение проблем (Баги)

В ходе выполнения работы я столкнулся с рядом нетривиальных задач и ошибок, которые потребовали изучения документации и понимания того, как устроен Docker Swarm «под капотом»:

- **Проблема прав доступа (Permission denied):** При попытке инициализировать Swarm и запустить мониторинг в новом окне терминала возникла ошибка `permission denied while trying to connect to the docker API`. Это связано с тем, что новая сессия терминала не подхватила права группы `docker`.

  **Решение:** Я применил команду `newgrp docker` (или использовал `sudo`), чтобы обновить права текущей сессии.

- **Синтаксис YAML и подстановка переменных:** Изначально в файле [`docker-stack.yml`](docker-stack.yml) для вывода ID контейнера использовалась конструкция `{{.Container.ID}}`. Однако выяснилось, что Swarm не подставляет шаблоны в текст команды `command`. При попытке обойти это через переменные окружения и вызов оболочки `sh -c`, контейнеры падали с ошибкой `exit (127)` (command not found).

  **Решение:** Я выяснил, что минималистичный образ `hashicorp/http-echo` не содержит оболочки `sh` и не умеет подставлять переменные окружения в свой текст. Поэтому для стабилизации работы я вернул простой текстовый вывод (`Hello from Swarm!`), а для доказательства работы балансировщика использовал косвенные методы (мониторинг задач и проверку доступности).

- **Разница между ID контейнера и ID задачи:** При выполнении хаос-инженерии (удалении контейнера) я обратил внимание, что ID, который показывала команда `docker ps` (ID контейнера), не совпадал с ID в `docker service ps` (ID задачи).

  **Решение/Вывод:** Я понял, что Swarm оперирует абстракцией «Задача» (Task), внутри которой уже запускается контейнер. Поэтому при падении контейнера задача получает статус `Failed`, а Swarm создает новую задачу, чтобы восполнить потерю.

### 2. Логи состояний (Этап 3: Хаос-инженерия)

Для проверки петли согласования я принудительно удалил один из работающих контейнеров с помощью команды `docker rm -f`. Ниже представлен вывод команды `docker service ps web-stack_app-node`, зафиксировавший этот момент:

> **Примечание:** Вставьте сюда скриншот или скопированный текст из файла `ID NAME IMAGE.txt`.

**Анализ лога:** В выводе видно, что задача `web-stack_app-node.3` (ID контейнера, который я убил) получила статус `Shutdown` с ошибкой `task: non-zero exit (137)` — это подтверждает принудительное завершение процесса (SIGKILL). Буквально через несколько секунд над ней появилась новая задача с другим ID (`z32wpgl7lbo7`), которая перешла в статус `Running`. Это наглядно демонстрирует, что Swarm мгновенно обнаружил сбой и восстановил желаемое количество реплик (Desired State = 3).

### 3. Вывод: почему Desired State удобнее `docker run`?

Традиционный запуск контейнеров через `docker run` — это **императивный подход**: мы говорим системе «запусти вот этот контейнер прямо сейчас». Если контейнер упадет ночью, он останется лежать, пока администратор не придет и не запустит его вручную.

Docker Swarm использует **декларативный подход (Desired State)**. Мы описываем в YAML-файле, как должна выглядеть система в идеале (например, «всегда должно работать 3 копии приложения, с ограничением памяти 128М и обновлением по одной»).

Swarm берет на себя всю рутину по поддержанию этого состояния:

- **Самовосстановление (Self-healing):** Упал контейнер или сломалась нода — Swarm сам создаст новый за секунды (как мы видели в Этапе 3).
- **Масштабирование:** Нам не нужно вручную прописывать запуск каждого нового контейнера, достаточно просто сказать «хочу 6 реплик» (как в Этапе 2).
- **Балансировка нагрузки:** Swarm автоматически распределяет трафик (через Ingress Mesh) между всеми запущенными репликами.
- **Единое управление:** Мы управляем не отдельными контейнерами, а «сервисом» целиком. Нам не важно, на какой именно физической машине он запустится — Swarm сам найдет подходящую ноду с достаточным количеством ресурсов.

Таким образом, декларативный подход позволяет инженеру думать о бизнес-логике и архитектуре приложения, а не тратить время на ручной перезапуск упавших процессов.

