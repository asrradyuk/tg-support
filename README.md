# Telegram support

Пользователь пишет в бота, операторы отвечают из мини-приложения. Три отдельных
сервиса, каждый поднимается и работает независимо:

- `bot/` — принимает сообщения пользователей (aiogram, long-polling) и отдаёт их в API.
- `api/` — источник правды: чаты, сообщения, статусы, claim/lock, доставка ответов
  пользователю (FastAPI + SQLAlchemy).
- `frontend/` — мини-приложение оператора (React + Vite).

Пользователь общается с ботом; ответ оператора API отправляет обратно в Telegram
напрямую через Bot API. Бот и API оба знают токен, но делают разные вещи: бот —
только входящие, API — только исходящие.

## Как гоняются сообщения

```
пользователь ──► bot ──► POST /internal/incoming ──► api (пишет в БД)
оператор ──► miniapp ──► POST /chats/{id}/messages ──► api ──► Telegram sendMessage ──► пользователь
```

## Claim / lock

Чтобы два оператора не отвечали в один тред, чат «берётся» атомарным UPDATE:

```sql
UPDATE chats SET assigned_operator_id = :op, status = 'in_progress'
WHERE id = :id AND assigned_operator_id IS NULL
```

Если строк обновилось 0 — значит, чат уже кто-то взял, оператор получает `409`.
Гонки нет: решает одна транзакция БД, а не «прочитал → проверил → записал».
Писать в чат может только тот, за кем он закреплён; `release` возвращает чат в общий
пул, `close` завершает обращение.

## Auth операторов

В Telegram мини-приложение отдаёт подписанную строку `initData`, API проверяет её
подпись (HMAC-SHA256 на секрете из токена бота) и сверяет id пользователя со списком
`OPERATOR_IDS`. Публичного доступа нет — чужой id подпись не пройдёт.

## Запуск через Docker

Нужен токен бота от [@BotFather](https://t.me/BotFather) и ваш Telegram id
(узнать — у [@userinfobot](https://t.me/userinfobot)).

```bash
cp .env.example .env      # впишите BOT_TOKEN, OPERATOR_IDS, INTERNAL_TOKEN
docker compose up --build
```

Поднимутся `api` (на :8000) и `bot`. Мини-приложение собирается отдельно (см. ниже) —
готовый билд заливаете на любой https-хостинг и указываете его URL боту как Web App
(в @BotFather → Bot Settings → Menu Button).

## Запуск вручную (dev, без Telegram)

Удобно проверить логику операторов, не поднимая реальный бот и https-туннель.
API запускается в `DEV_MODE`: вместо подписи принимает заголовок `X-Dev-Operator`,
а ответы пользователю не уходят в Telegram, только логируются.

```bash
# API
cd api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
DEV_MODE=1 OPERATOR_IDS=501,502 uvicorn app.main:app --reload
```

```bash
# Frontend
cd frontend
cp .env.example .env      # VITE_DEV_OPERATOR должен быть из OPERATOR_IDS
npm install
npm run dev               # http://localhost:5173
```

Входящее сообщение «от пользователя» без бота можно сымитировать:

```bash
curl -X POST localhost:8000/internal/incoming \
  -H "X-Internal-Token: dev-internal" -H "Content-Type: application/json" \
  -d '{"user_id": 111, "first_name": "Тест", "text": "здравствуйте"}'
```

Дальше открываете мини-апп, берёте чат в работу и отвечаете. Чтобы проверить
claim/lock, откройте вторую вкладку с другим `VITE_DEV_OPERATOR` и попробуйте взять
тот же чат.

## Эндпоинты API

| Метод | Путь | Назначение |
|-------|------|-----------|
| POST | `/internal/incoming` | входящее от бота (защищён `X-Internal-Token`) |
| GET  | `/chats?status=` | список чатов |
| GET  | `/chats/{id}?after=` | чат и сообщения (`after` — для инкрементального опроса) |
| POST | `/chats/{id}/claim` | взять в работу |
| POST | `/chats/{id}/release` | вернуть в общий пул |
| POST | `/chats/{id}/messages` | ответ оператора |
| POST | `/chats/{id}/close` | закрыть обращение |

## Что осознанно не делалось

По ТЗ вне скоупа: оплаты, аналитика, мультиязык, вложения. Мини-апп обновляется
опросом (2–3 c) — для объёмов поддержки этого хватает; при росте нагрузки первым
шагом имеет смысл заменить опрос на SSE/WebSocket. БД по умолчанию SQLite ради
простого локального запуска; на Postgres переключается одной переменной
`DATABASE_URL` без правок кода.
