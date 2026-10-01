# Гоша — рофл-бот для Telegram

Бот на нейросетях через OpenRouter (бесплатные модели). Характер — в файле `character.txt`.

## Запуск на Render (бесплатно)

- **Language:** Python 3
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `python bot.py`
- **Instance Type:** Free
- **Environment Variables:**
  - `TELEGRAM_TOKEN` — токен бота от @BotFather
  - `AI_KEY` — ключ OpenRouter (`sk-or-v1-...`)
  - `REPLY_EVERY` — бот сам влезает после каждых N сообщений (например `8`, `0` — выключено)
  - `PYTHONUNBUFFERED` — `1`

Бот сам открывает веб-страничку на порту Render и раз в 10 минут заходит на неё, чтобы бесплатный сервер не засыпал.

## Игры

/games — меню. Лох дня (/loh), пара дня (/para), викторина (/quiz), крокодил (/croc),
казино (/slot, /dice, /darts, /basket + ставка), /balance, /bonus, /top.

Чтобы очки не обнулялись при перезапусках Render, задай `STATE_CHAT_ID` — свой Telegram id
(напиши боту в личку /myid). Бот будет хранить сохранения в закреплённом файле в этом чате.
`TZ_OFFSET` — часовой пояс для «лоха дня» (по умолчанию 5).

Ключи сюда **не** загружать — только в Environment Variables на Render.
