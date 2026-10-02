# -*- coding: utf-8 -*-
"""
Игры Гоши: «Лох дня», «Пара дня», викторина, крокодил и казино на кубиках Telegram.

Очки, монеты и статистика хранятся в state.json рядом с ботом. Если задан STATE_CHAT_ID
(id личного чата хозяйки с ботом), копия сохраняется ещё и в закреплённое сообщение
в этом чате - так данные переживают перезапуски на бесплатном Render.
"""

import html
import json
import os
import random
import re
import threading
import time
import uuid
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

START_COINS = 500
DAILY_BONUS = 300
DEFAULT_BET = 50
QUIZ_SECONDS = 60
CROC_SECONDS = 300
QUIZ_REWARD = 50
CROC_REWARD = 100
STATE_FILE_NAME = "gosha_state.json"
AUTOSAVE_SECONDS = 60

# ---------------------------------------------------------------- тексты

LOH_STEPS = [
    "🔍 Так-так, запускаю поиск главного лоха беседы...",
    "📡 Сканирую историю сообщений... Боже, какой кринж.",
    "🧮 Сверяю с базой данных позора...",
    "🧪 Беру анализы на тупость...",
    "🛰 Спутник наведён, цель почти найдена...",
    "🥁 Барабанная дробь...",
]
LOH_CANNED = [
    "Поздравляю, это заслуженно.",
    "Никто не удивлён. Вообще никто.",
    "Носи этот титул с гордостью — больше гордиться всё равно нечем.",
    "Мама бы тобой гордилась. Шучу, не гордилась бы.",
    "Можешь не благодарить, ты это заработал(а) честным трудом.",
]
PARA_CANNED = [
    "Совет да любовь, хотя бы до завтра.",
    "Свадьба в субботу, подарки — деньгами.",
    "Вместе вы — почти одна нормальная личность.",
    "Химия между вами такая, что хочется вызвать МЧС.",
    "Горько! Ну, в основном вам двоим.",
]
QUIZ_WRONG = [
    "Мимо 🤡", "Неправильно, гений.", "Не-а. Позорище.", "Ты серьёзно? Нет.",
    "Садись, два.", "Мозг не завезли? Неправильно.",
]
CASINO_LOSE = [
    "Слил. Как и всё в своей жизни.",
    "Казино всегда побеждает, а ты — никогда.",
    "Нищета всё ближе 🤑",
    "Может, тебе лучше в шашки?",
    "Минус деньги, плюс жизненный опыт. Хотя нет, опыта тоже ноль.",
    "Ахахаха. Ещё разок? Мне нравится смотреть.",
]
CASINO_WIN = [
    "Повезло, не привыкай.",
    "Надо же, хоть где-то тебе фартит.",
    "Забирай, пока я добрый.",
    "Случайность. Не обольщайся.",
]
CASINO_JACKPOT = [
    "ДЖЕКПОТ!!! Ты что, продал(а) душу? 🎰🎰🎰",
    "ДЖЕКПОТ! Ладно, признаю, это было красиво.",
]
CASINO_REFUND = [
    "Ставка вернулась. Ни рыба ни мясо — прям как ты.",
    "Вничью. Скучно.",
]

QUIZ_BANK = [
    ("Какая планета Солнечной системы самая большая?", ["Юпитер", "Сатурн", "Нептун", "Земля"]),
    ("Сколько костей обычно у взрослого человека?", ["206", "186", "256", "300"]),
    ("Какой город — столица Австралии?", ["Канберра", "Сидней", "Мельбурн", "Перт"]),
    ("Какой газ растения поглощают при фотосинтезе?", ["Углекислый газ", "Кислород", "Азот", "Гелий"]),
    ("Кто написал «Преступление и наказание»?", ["Достоевский", "Толстой", "Чехов", "Гоголь"]),
    ("Какое озеро — самое глубокое в мире?", ["Байкал", "Танганьика", "Виктория", "Ладожское"]),
    ("Сколько сердец у осьминога?", ["3", "1", "2", "8"]),
    ("Какой химический символ у золота?", ["Au", "Ag", "Gd", "Go"]),
    ("В каком году человек впервые полетел в космос?", ["1961", "1957", "1969", "1965"]),
    ("Какой океан самый большой?", ["Тихий", "Атлантический", "Индийский", "Северный Ледовитый"]),
    ("Сколько игроков одной команды на поле в футболе?", ["11", "10", "9", "12"]),
    ("Какое животное самое быстрое на суше?", ["Гепард", "Лев", "Антилопа", "Борзая"]),
    ("Сколько минут в сутках?", ["1440", "1240", "1600", "1340"]),
    ("Кто нарисовал «Мону Лизу»?", ["Леонардо да Винчи", "Микеланджело", "Рафаэль", "Ван Гог"]),
    ("Какая планета самая маленькая в Солнечной системе?", ["Меркурий", "Марс", "Венера", "Земля"]),
    ("Какая валюта в Японии?", ["Иена", "Юань", "Вона", "Рупия"]),
    ("Сколько струн у классической гитары?", ["6", "7", "4", "12"]),
    ("В какой стране находится Мачу-Пикчу?", ["Перу", "Мексика", "Чили", "Боливия"]),
    ("Кто автор книг о Гарри Поттере?", ["Джоан Роулинг", "Джон Толкин", "Стивен Кинг", "Нил Гейман"]),
    ("Какого цвета кровь у осьминога?", ["Голубая", "Красная", "Зелёная", "Прозрачная"]),
    ("Сколько ног у паука?", ["8", "6", "10", "12"]),
    ("Какой природный минерал самый твёрдый?", ["Алмаз", "Кварц", "Топаз", "Гранат"]),
    ("Какой город — столица Казахстана?", ["Астана", "Алматы", "Шымкент", "Караганда"]),
    ("Какое млекопитающее умеет по-настоящему летать?", ["Летучая мышь", "Пингвин", "Страус", "Кенгуру"]),
    ("Сколько дней в високосном году?", ["366", "365", "364", "367"]),
    ("Какой элемент обозначается буквой O?", ["Кислород", "Осмий", "Олово", "Золото"]),
]

CROC_WORDS = [
    "холодильник", "пельмень", "сосиска", "водолаз", "вертолёт", "пылесос", "бутерброд",
    "шаурма", "будильник", "носок", "радуга", "кактус", "пингвин", "микроволновка",
    "зарплата", "дедлайн", "сессия", "похмелье", "самокат", "унитаз", "ёжик", "балкон",
    "лифт", "огурец", "арбуз", "бабушка", "свадьба", "понедельник", "отпуск", "таракан",
    "подушка", "шпаргалка", "экзамен", "троллейбус", "маршрутка", "кальян", "караоке",
    "галстук", "каблук", "помада", "зеркало", "сериал", "смартфон", "зарядка", "наушники",
    "блогер", "подписчик", "селфи", "динозавр", "единорог", "русалка", "вампир", "зомби",
    "пират", "космонавт", "ракета", "комар", "медуза", "акула", "жираф", "верблюд",
    "попугай", "хомяк", "черепаха", "улитка", "пчела", "муравей", "сугроб", "снеговик",
    "ёлка", "фейерверк", "мандарин", "оливье", "шашлык", "мангал", "палатка", "рюкзак",
    "компас", "сокровище", "банкомат", "кредит", "ипотека", "налог", "начальник",
    "стажёр", "охранник", "таксист", "курьер", "очередь", "пробка", "светофор",
    "шлагбаум", "парковка", "гараж", "дача", "картошка", "грядка", "лопата", "батут",
    "аквапарк", "американские горки", "колесо обозрения", "фокусник", "клоун", "цирк",
    "дирижёр", "барабан", "гитара", "микрофон", "наручники", "детектив", "привидение",
    "скелет", "мумия", "пирамида", "вулкан", "айсберг", "пустыня", "оазис", "кенгуру",
    "коала", "панда", "ленивец", "енот", "сова", "дятел", "павлин", "фламинго",
    "лавина", "торнадо", "молния", "тапочки", "пижама", "халат", "фен", "утюг",
    "стиральная машина", "сковородка", "блендер", "тостер", "чайник", "кофемашина",
]

DICE_GAMES = {
    # команда: (эмодзи, сколько ждать анимацию, название)
    "dice": ("🎲", 3.5, "кубик"),
    "slot": ("🎰", 2.5, "слоты"),
    "darts": ("🎯", 3.0, "дартс"),
    "basket": ("🏀", 4.0, "баскетбол"),
}
SLOT_SYMBOLS = ["BAR", "🍇", "🍋", "7️⃣"]

ALIASES = {
    "лох дня": "loh", "лохдня": "loh", "кто лох": "loh", "кто сегодня лох": "loh",
    "пара дня": "para", "кто пара": "para",
    "викторина": "quiz",
    "крокодил": "croc",
    "баланс": "balance", "бонус": "bonus",
    "игры": "games", "казино": "games",
    "рейтинг": "top",
    "подсказка": "hint", "сдаюсь": "giveup",
}

GAMES_HELP = (
    "🎮 <b>Игры Гоши</b>\n\n"
    "🤡 /loh — лох дня\n"
    "💘 /para — пара дня\n"
    "🧠 /quiz — викторина (можно с темой: /quiz аниме)\n"
    "🐊 /croc — крокодил (/hint — подсказка, /giveup — сдаться)\n\n"
    "🎰 <b>Казино</b> — добавь ставку, например /slot 100:\n"
    "/slot — слоты, /dice — кубик, /darts — дартс, /basket — баскетбол\n"
    "💰 /balance — баланс, /bonus — ежедневные {bonus} монет\n\n"
    "🏆 /top — рейтинги беседы\n\n"
    "Можно и словами: «лох дня», «пара дня», «викторина», «крокодил», «баланс»."
)

GAME_COMMANDS = [
    ("games", "Игры Гоши"),
    ("loh", "Лох дня"),
    ("para", "Пара дня"),
    ("quiz", "Викторина"),
    ("croc", "Крокодил"),
    ("hint", "Подсказка в крокодиле"),
    ("slot", "Слоты (ставка)"),
    ("dice", "Кубик (ставка)"),
    ("darts", "Дартс (ставка)"),
    ("basket", "Баскетбол (ставка)"),
    ("balance", "Мой баланс"),
    ("bonus", "Ежедневный бонус"),
    ("top", "Рейтинги беседы"),
]


# ---------------------------------------------------------------- мелочи


def plural(n, one, few, many):
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def coins_word(n):
    return "{} {}".format(n, plural(n, "монета", "монеты", "монет"))


def norm_word(text):
    return (text or "").lower().replace("ё", "е")


def tokens(text):
    return re.findall(r"[a-zа-я]+", norm_word(text))


def croc_matches(word, text):
    """Угадано ли слово (с учётом падежей). Для слов из нескольких частей - все части подряд."""
    target = tokens(word)
    guess = tokens(text)
    if not target or not guess:
        return False

    def same(w, t):
        if t == w:
            return True
        if len(w) <= 3:
            return False
        stem = w if len(w) == 4 else (w[:-1] if len(w) == 5 else w[:-2])
        return t.startswith(stem) and abs(len(t) - len(w)) <= 2

    n = len(target)
    for i in range(len(guess) - n + 1):
        if all(same(target[j], guess[i + j]) for j in range(n)):
            return True
    return False


def word_leaks(word, text):
    """Проболтался ли Гоша - есть ли загаданное слово (или его корень) в объяснении."""
    t = norm_word(text)
    for part in tokens(word):
        root = part[: max(3, len(part) - 2)]
        if len(root) >= 3 and root in t:
            return True
    return False


def extract_json(text):
    m = re.search(r"\{.*\}", text or "", flags=re.S)
    if not m:
        return None
    raw = m.group(0)
    for candidate in (raw, re.sub(r",\s*([}\]])", r"\1", raw)):
        try:
            return json.loads(candidate)
        except ValueError:
            continue
    return None


def mention(uid, name):
    return '<a href="tg://user?id={}">{}</a>'.format(int(uid), html.escape(name or "Кто-то"))


def user_name(user):
    if not user:
        return "Кто-то"
    name = " ".join(p for p in (user.get("first_name"), user.get("last_name")) if p)
    return name or user.get("username") or "Кто-то"


# ---------------------------------------------------------------- хранилище


class TelegramBackup:
    """Копия сохранений в закреплённом сообщении личного чата с ботом."""

    def __init__(self, token, chat_id, ssl_ctx=None, user_agent="GoshaBot", log=print):
        self.token = token
        self.chat_id = chat_id
        self.ssl_ctx = ssl_ctx
        self.ua = user_agent
        self.log = log
        self.msg_id = None

    # --- низкий уровень

    def _request(self, url, data=None, headers=None, timeout=60):
        h = {"User-Agent": self.ua}
        h.update(headers or {})
        req = urllib.request.Request(url, data=data, headers=h, method="POST" if data is not None else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=self.ssl_ctx) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            return e.read()

    def _api(self, method, fields=None, files=None):
        url = "https://api.telegram.org/bot{}/{}".format(self.token, method)
        if files:
            body, ctype = build_multipart(fields or {}, files)
            raw = self._request(url, body, {"Content-Type": ctype})
        else:
            raw = self._request(url, json.dumps(fields or {}).encode("utf-8"),
                                {"Content-Type": "application/json"})
        res = json.loads(raw.decode("utf-8"))
        if not res.get("ok"):
            raise RuntimeError("{} {}".format(res.get("error_code"), res.get("description")))
        return res.get("result")

    # --- сохранение / загрузка

    def restore(self):
        chat = self._api("getChat", {"chat_id": self.chat_id})
        pinned = (chat or {}).get("pinned_message") or {}
        doc = pinned.get("document") or {}
        if doc.get("file_name") != STATE_FILE_NAME:
            return None
        self.msg_id = pinned.get("message_id")
        info = self._api("getFile", {"file_id": doc["file_id"]})
        raw = self._request("https://api.telegram.org/file/bot{}/{}".format(self.token, info["file_path"]))
        return json.loads(raw.decode("utf-8"))

    def save(self, payload):
        files = {"doc": (STATE_FILE_NAME, payload, "application/json")}
        if self.msg_id:
            try:
                self._api("editMessageMedia", {
                    "chat_id": str(self.chat_id),
                    "message_id": str(self.msg_id),
                    "media": json.dumps({"type": "document", "media": "attach://doc",
                                         "caption": "💾 Сохранения Гоши. Не удаляй и не открепляй."}),
                }, files)
                return
            except RuntimeError as e:
                if "not modified" in str(e).lower():
                    return
                self.log("Сохранение: не смог обновить старое сообщение ({}), создаю новое".format(e))
        msg = self._api("sendDocument", {
            "chat_id": str(self.chat_id),
            "caption": "💾 Сохранения Гоши. Не удаляй и не открепляй.",
            "disable_notification": "true",
        }, {"document": files["doc"]})
        self.msg_id = msg["message_id"]
        try:
            self._api("pinChatMessage", {"chat_id": self.chat_id, "message_id": self.msg_id,
                                         "disable_notification": True})
        except RuntimeError as e:
            self.log("Сохранение: не смог закрепить сообщение: {}".format(e))


def build_multipart(fields, files):
    boundary = "----gosha" + uuid.uuid4().hex
    parts = []
    for name, value in fields.items():
        parts.append("--{}\r\nContent-Disposition: form-data; name=\"{}\"\r\n\r\n".format(boundary, name).encode()
                     + str(value).encode("utf-8") + b"\r\n")
    for name, (filename, data, ctype) in files.items():
        parts.append(("--{}\r\nContent-Disposition: form-data; name=\"{}\"; filename=\"{}\"\r\n"
                      "Content-Type: {}\r\n\r\n").format(boundary, name, filename, ctype).encode()
                     + data + b"\r\n")
    body = b"".join(parts) + "--{}--\r\n".format(boundary).encode()
    return body, "multipart/form-data; boundary=" + boundary


class Store:
    def __init__(self, path, backup=None, log=print):
        self.path = path
        self.backup = backup
        self.log = log
        self.lock = threading.RLock()
        self.data = {"v": 1, "chats": {}}
        self.dirty = False
        self.last_flush = 0.0
        self._thread = None

    def load(self):
        candidates = []
        try:
            with open(self.path, encoding="utf-8") as f:
                candidates.append(("файла", json.load(f)))
        except (OSError, ValueError):
            pass
        if self.backup:
            try:
                data = self.backup.restore()
                if data:
                    candidates.append(("Telegram", data))
                else:
                    self.log("Сохранений в Telegram пока нет - начну с нуля и создам их")
            except Exception as e:
                self.log("Не смог загрузить сохранения из Telegram: {}".format(e))
        good = [(src, d) for src, d in candidates if isinstance(d, dict) and isinstance(d.get("chats"), dict)]
        if good:
            src, best = max(good, key=lambda x: x[1].get("saved_at", 0))
            with self.lock:
                self.data = best
            self.log("✓ Игры: загрузил сохранения из {} ({} {})".format(
                src, len(best["chats"]), plural(len(best["chats"]), "беседа", "беседы", "бесед")))

    def chat(self, chat_id):
        """Данные беседы. Вызывать под self.lock."""
        return self.data["chats"].setdefault(str(chat_id), {})

    def touch(self):
        self.dirty = True

    def flush(self, force=False):
        with self.lock:
            if not self.dirty and not force:
                return
            self.data["saved_at"] = time.time()
            payload = json.dumps(self.data, ensure_ascii=False).encode("utf-8")
            self.dirty = False
            self.last_flush = time.time()
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "wb") as f:
                f.write(payload)
            os.replace(tmp, self.path)
        except OSError as e:
            self.log("Не смог записать {}: {}".format(self.path, e))
        if self.backup:
            try:
                self.backup.save(payload)
            except Exception as e:
                self.log("Не смог сохранить игры в Telegram: {}".format(e))
                self.dirty = True

    def start_autosave(self, every=AUTOSAVE_SECONDS):
        def loop():
            while True:
                time.sleep(10)
                if self.dirty and time.time() - self.last_flush >= every:
                    self.flush()
        self._thread = threading.Thread(target=loop, daemon=True)
        self._thread.start()


# ---------------------------------------------------------------- игры


class Games:
    def __init__(self, bot, cfg, log=print, ssl_ctx=None, user_agent="GoshaBot", base_dir="."):
        self.bot = bot
        self.tg = bot.tg
        self.log = log
        try:
            self.tz = float(cfg.get("TZ_OFFSET") or 5)
        except ValueError:
            self.tz = 5.0
        backup = None
        state_chat = (cfg.get("STATE_CHAT_ID") or "").strip()
        if state_chat:
            backup = TelegramBackup(cfg.get("TELEGRAM_TOKEN"), state_chat, ssl_ctx, user_agent, log)
        self.store = Store(os.path.join(base_dir, "state.json"), backup, log)
        self.glock = threading.RLock()
        self.quizzes = {}   # chat_id -> активный вопрос
        self.crocs = {}     # chat_id -> активный крокодил
        self.qcounter = 0

    def start(self):
        self.store.load()
        self.store.start_autosave()

    # --- общие помощники

    def today(self):
        return (datetime.now(timezone.utc) + timedelta(hours=self.tz)).date().isoformat()

    def pfx(self, html_text):
        if not self.bot.prefix:
            return html_text
        return html.escape(self.bot.with_prefix("")) + html_text

    def send(self, chat_id, html_text, reply_to=None, markup=None, thread_id=None):
        params = {
            "chat_id": chat_id,
            "text": self.pfx(html_text),
            "parse_mode": "HTML",
            "link_preview_options": {"is_disabled": True},
        }
        if reply_to:
            params["reply_parameters"] = {"message_id": reply_to, "allow_sending_without_reply": True}
        if thread_id:
            params["message_thread_id"] = thread_id
        if markup:
            params["reply_markup"] = markup
        for attempt in range(3):
            try:
                return self.tg.call("sendMessage", **params)
            except Exception as e:
                retry = (getattr(e, "parameters", None) or {}).get("retry_after")
                if getattr(e, "code", None) == 429 and retry and attempt < 2:
                    time.sleep(min(float(retry), 30))
                    continue
                self.log("Игры: не смог отправить сообщение: {}".format(e))
                return None

    def reply(self, msg, html_text, markup=None):
        chat = msg.get("chat") or {}
        group = chat.get("type") != "private"
        thread = msg.get("message_thread_id") if msg.get("is_topic_message") else None
        return self.send(chat.get("id"), html_text, msg.get("message_id") if group else None, markup, thread)

    def edit(self, chat_id, message_id, html_text, markup=None):
        try:
            self.tg.call("editMessageText", chat_id=chat_id, message_id=message_id,
                         text=self.pfx(html_text), parse_mode="HTML",
                         link_preview_options={"is_disabled": True},
                         reply_markup=markup or {"inline_keyboard": []})
        except Exception as e:
            if "not modified" not in str(e).lower():
                self.log("Игры: не смог изменить сообщение: {}".format(e))

    def typing(self, chat_id):
        try:
            self.tg.call("sendChatAction", _timeout=10, chat_id=chat_id, action="typing")
        except Exception:
            pass

    def ai_line(self, chat, instruction, max_tokens=250):
        """Короткая реплика нейросети в характере Гоши с учётом разговора в беседе."""
        try:
            messages = self.bot.build_messages(chat.get("id"), chat)
            task = "[Задание от системы, а не от участника беседы]\n" + instruction
            if len(messages) > 1 and messages[-1]["role"] == "user":
                messages[-1] = dict(messages[-1], content=messages[-1]["content"] + "\n\n" + task)
            else:
                messages.append({"role": "user", "content": task})
            text = self.bot.ai.chat(messages, max_tokens=max_tokens)
            text = self.bot.strip_prefix((text or "").strip())
            return text or None
        except Exception as e:
            self.log("Игры: нейросеть не ответила ({})".format(getattr(e, "hint", "") or e))
            return None

    # --- участники

    def track(self, msg):
        chat = msg.get("chat") or {}
        if chat.get("type") == "private":
            return
        with self.store.lock:
            c = self.store.chat(chat.get("id"))
            members = c.setdefault("members", {})
            changed = False
            people = [msg.get("from")] + list(msg.get("new_chat_members") or [])
            for u in people:
                if not u or u.get("is_bot"):
                    continue
                uid = str(u["id"])
                entry = {"name": user_name(u), "username": u.get("username") or ""}
                old = members.get(uid) or {}
                if old.get("name") != entry["name"] or old.get("username") != entry["username"]:
                    changed = True
                entry["seen"] = int(time.time())
                members[uid] = entry
            left = msg.get("left_chat_member")
            if left and str(left.get("id")) in members:
                members.pop(str(left["id"]), None)
                changed = True
            if changed or random.random() < 0.05:
                self.store.touch()

    def tagged(self, uid, name):
        """Имя с пометкой хозяйки/уважаемого - чтобы нейросеть знала, с кем говорит."""
        tag = getattr(self.bot, "tagged_name", None)
        return tag(uid, name) if tag else name

    def name_of(self, c, uid):
        return ((c.get("members") or {}).get(str(uid)) or {}).get("name") or "Кто-то"

    def remember_user(self, c, user):
        if not user or user.get("is_bot"):
            return
        c.setdefault("members", {}).setdefault(str(user["id"]), {
            "name": user_name(user), "username": user.get("username") or "", "seen": int(time.time())})

    # --- маршрутизация

    COMMANDS = {"games", "loh", "para", "quiz", "croc", "hint", "giveup", "balance", "bal",
                "bonus", "top"} | set(DICE_GAMES)

    def handle_command(self, cmd, rest, msg):
        if cmd not in self.COMMANDS:
            return False
        try:
            self.run(cmd, rest, msg)
        except Exception as e:
            self.log("Игры: ошибка в /{}: {!r}".format(cmd, e))
        return True

    def handle_text(self, msg, text):
        """Догадки в крокодиле и игры словами («лох дня»). True - сообщение обработано игрой."""
        chat_id = (msg.get("chat") or {}).get("id")
        with self.glock:
            croc = self.crocs.get(chat_id)
        if croc and croc_matches(croc["word"], text):
            self.croc_win(msg, croc)
            return True
        phrase = text.strip()
        if self.bot.trigger_re:
            m = self.bot.trigger_re.match(phrase)
            if m:
                phrase = phrase[m.end():]
        if self.bot.mention_re:
            phrase = self.bot.mention_re.sub("", phrase)
        phrase = re.sub(r"[^\w\s]", "", norm_word(phrase)).strip()
        phrase = re.sub(r"\s+", " ", phrase)
        cmd = ALIASES.get(phrase)
        if not cmd:
            return False
        if cmd in ("hint", "giveup") and not croc:
            return False  # «сдаюсь» без игры - это просто разговор
        return self.handle_command(cmd, "", msg)

    def run(self, cmd, rest, msg):
        if cmd == "games":
            return self.reply(msg, GAMES_HELP.format(bonus=DAILY_BONUS))
        if cmd == "loh":
            return self.loh(msg)
        if cmd == "para":
            return self.para(msg)
        if cmd == "quiz":
            return self.quiz_start(msg, rest)
        if cmd == "croc":
            return self.croc_start(msg)
        if cmd == "hint":
            return self.croc_hint(msg)
        if cmd == "giveup":
            return self.croc_giveup(msg)
        if cmd in ("balance", "bal"):
            return self.balance(msg)
        if cmd == "bonus":
            return self.bonus(msg)
        if cmd == "top":
            return self.top(msg)
        if cmd in DICE_GAMES:
            return self.casino(msg, cmd, rest)

    # ============================================================ лох и пара дня

    def loh(self, msg):
        chat = msg.get("chat") or {}
        if chat.get("type") == "private":
            return self.reply(msg, "Лох дня выбирается в беседах. А в личке лох и так понятно кто 🙃")
        day = self.today()
        with self.store.lock:
            c = self.store.chat(chat["id"])
            done = c.get("loh") or {}
            if done.get("day") == day:
                uid = done.get("uid")
                return self.reply(msg, "🤡 Лох дня уже выбран — {}. Смирись, до завтра титул занят.".format(
                    mention(uid, self.name_of(c, uid))))
            members = [uid for uid in (c.get("members") or {})]
            if not members:
                return self.reply(msg, "Я тут ещё никого не знаю. Попишите в беседу, а потом выберем лоха.")
            uid = random.choice(members)
            c["loh"] = {"day": day, "uid": uid}
            counts = c.setdefault("loh_count", {})
            counts[uid] = counts.get(uid, 0) + 1
            times = counts[uid]
            name = self.name_of(c, uid)
            self.store.touch()
        for step in random.sample(LOH_STEPS, 3):
            self.reply(msg, html.escape(step))
            time.sleep(1.3)
        self.typing(chat["id"])
        roast = self.ai_line(chat, (
            "Ты только что выбрал участника «{}» лохом дня в этой беседе. Напиши к этому один-два "
            "хлёстких подкола в своём стиле — можно припомнить, что он(а) писал(а) в беседе. "
            "Не пиши само объявление «лох дня — имя», его уже написали. Только комментарий.").format(
                self.tagged(uid, name)))
        text = "🤡 <b>Лох дня</b> — {}!\n\n{}\n\n<i>Это уже {}-й раз. Почёт и уважение.</i>".format(
            mention(uid, name), html.escape(roast or random.choice(LOH_CANNED)), times)
        self.reply(msg, text)

    def para(self, msg):
        chat = msg.get("chat") or {}
        if chat.get("type") == "private":
            return self.reply(msg, "Пара дня — это для бесед. В личке ты можешь встречаться только со мной.")
        day = self.today()
        with self.store.lock:
            c = self.store.chat(chat["id"])
            done = c.get("para") or {}
            if done.get("day") == day:
                a, b = done.get("a"), done.get("b")
                return self.reply(msg, "💘 Пара дня уже выбрана: {} + {}. Не мешайте им.".format(
                    mention(a, self.name_of(c, a)), mention(b, self.name_of(c, b))))
            members = list((c.get("members") or {}))
            if len(members) < 2:
                return self.reply(msg, "Я знаю тут слишком мало людей для пары. Пусть ещё кто-нибудь напишет.")
            a, b = random.sample(members, 2)
            c["para"] = {"day": day, "a": a, "b": b}
            na, nb = self.name_of(c, a), self.name_of(c, b)
            self.store.touch()
        self.reply(msg, "💘 Купидон заряжает лук...")
        time.sleep(1.5)
        self.typing(chat["id"])
        line = self.ai_line(chat, (
            "Ты только что объявил «{}» и «{}» парой дня в этой беседе. Напиши к этому одну-две "
            "смешные ехидные фразы про них как про пару, без пошлости. Не повторяй само объявление. "
            "Только комментарий.").format(self.tagged(a, na), self.tagged(b, nb)))
        self.reply(msg, "💘 <b>Пара дня</b>: {} + {}!\n\n{}".format(
            mention(a, na), mention(b, nb), html.escape(line or random.choice(PARA_CANNED))))

    # ============================================================ викторина

    def make_question(self, chat_id, topic):
        with self.store.lock:
            recent = list(self.store.chat(chat_id).get("quiz_recent") or [])[-15:]
        about = " на тему «{}»".format(topic) if topic else " на любую интересную тему"
        prompt = (
            "Придумай один вопрос для весёлой викторины на русском{}. Средняя сложность, "
            "только факты, в которых ты абсолютно уверен. Ответь строго одним JSON без пояснений:\n"
            '{{"question": "вопрос", "options": ["правильный ответ", "неправильный", "неправильный", '
            '"неправильный"], "fact": "короткий интересный факт по теме"}}\n'
            "Правильный ответ всегда первым в options, все варианты разные и короткие (до 40 символов)."
        ).format(about)
        if recent:
            prompt += "\nНе повторяй эти вопросы: " + " | ".join(recent)
        try:
            text = self.bot.ai.chat([
                {"role": "system", "content": "Ты составляешь вопросы для викторины. Отвечаешь только JSON."},
                {"role": "user", "content": prompt},
            ], max_tokens=500)
            data = extract_json(text)
            q = str(data.get("question") or "").strip()
            opts = [str(o).strip()[:60] for o in (data.get("options") or [])]
            if q and len(opts) == 4 and all(opts) and len(set(o.lower() for o in opts)) == 4:
                return q, opts, str(data.get("fact") or "").strip()
            self.log("Викторина: нейросеть прислала кривой вопрос, беру из запаса")
        except Exception as e:
            self.log("Викторина: нейросеть не ответила ({}), беру вопрос из запаса".format(
                getattr(e, "hint", "") or e))
        pool = [x for x in QUIZ_BANK if x[0] not in recent] or QUIZ_BANK
        q, opts = random.choice(pool)
        return q, list(opts), ""

    def quiz_start(self, msg, topic):
        chat = msg.get("chat") or {}
        chat_id = chat.get("id")
        with self.glock:
            if chat_id in self.quizzes:
                return self.reply(msg, "Сначала ответьте на текущий вопрос, торопыги ☝️")
            self.quizzes[chat_id] = {"pending": True}
        try:
            self.typing(chat_id)
            q, opts, fact = self.make_question(chat_id, topic.strip()[:50])
            correct_text = opts[0]
            order = list(range(4))
            random.shuffle(order)
            shuffled = [opts[i] for i in order]
            correct = shuffled.index(correct_text)
            with self.glock:
                self.qcounter += 1
                qid = "{:x}".format(self.qcounter)
            base = "🧠 <b>Викторина</b>\n\n{}\n\n<i>Кто первым ответит правильно — +1 очко и {}. {} секунд!</i>".format(
                html.escape(q), coins_word(QUIZ_REWARD), QUIZ_SECONDS)
            markup = {"inline_keyboard": [[{"text": o, "callback_data": "qz:{}:{}".format(qid, i)}]
                                          for i, o in enumerate(shuffled)]}
            sent = self.reply(msg, base, markup)
            if not sent:
                raise RuntimeError("не отправилось")
            quiz = {"id": qid, "chat_id": chat_id, "message_id": sent["message_id"], "base": base,
                    "options": shuffled, "correct": correct, "fact": fact, "answered": {},
                    "done": False, "question": q}
            with self.glock:
                self.quizzes[chat_id] = quiz
            with self.store.lock:
                c = self.store.chat(chat_id)
                c["quiz_recent"] = (list(c.get("quiz_recent") or []) + [q])[-30:]
                self.store.touch()
            timer = threading.Timer(QUIZ_SECONDS, self.quiz_finish, args=(chat_id, qid, None))
            timer.daemon = True
            quiz["timer"] = timer
            timer.start()
        except Exception as e:
            with self.glock:
                if (self.quizzes.get(chat_id) or {}).get("pending"):
                    self.quizzes.pop(chat_id, None)
            self.log("Викторина: {!r}".format(e))

    def on_callback(self, cq):
        data = cq.get("data") or ""
        user = cq.get("from") or {}
        if not data.startswith("qz:"):
            return self.answer_cb(cq, "")
        try:
            _, qid, idx = data.split(":")
            idx = int(idx)
        except ValueError:
            return self.answer_cb(cq, "")
        chat_id = ((cq.get("message") or {}).get("chat") or {}).get("id")
        with self.glock:
            quiz = self.quizzes.get(chat_id)
            if not quiz or quiz.get("id") != qid or quiz.get("done"):
                return self.answer_cb(cq, "Поздно, вопрос уже закрыт 🐢")
            uid = str(user.get("id"))
            if uid in quiz["answered"]:
                return self.answer_cb(cq, "Ты уже ответил(а). Одна попытка, умник.")
            quiz["answered"][uid] = (user_name(user), idx)
            right = idx == quiz["correct"]
        with self.store.lock:
            self.remember_user(self.store.chat(chat_id), user)
        if not right:
            return self.answer_cb(cq, random.choice(QUIZ_WRONG))
        self.answer_cb(cq, "Правильно! +1 очко и {} 🎉".format(coins_word(QUIZ_REWARD)))
        self.quiz_finish(chat_id, qid, user)

    def answer_cb(self, cq, text):
        try:
            self.tg.call("answerCallbackQuery", callback_query_id=cq.get("id"), text=text or None)
        except Exception:
            pass

    def quiz_finish(self, chat_id, qid, winner):
        with self.glock:
            quiz = self.quizzes.get(chat_id)
            if not quiz or quiz.get("id") != qid or quiz.get("done"):
                return
            quiz["done"] = True
            self.quizzes.pop(chat_id, None)
            timer = quiz.get("timer")
        if timer and winner:
            timer.cancel()
        right = quiz["options"][quiz["correct"]]
        losers = [name for uid, (name, i) in quiz["answered"].items() if i != quiz["correct"]]
        lines = [quiz["base"], ""]
        if winner:
            uid = str(winner["id"])
            with self.store.lock:
                c = self.store.chat(chat_id)
                pts = c.setdefault("points", {})
                pts[uid] = pts.get(uid, 0) + 1
                coins = c.setdefault("coins", {})
                coins[uid] = coins.get(uid, START_COINS) + QUIZ_REWARD
                total = pts[uid]
                self.store.touch()
            lines.append("✅ Правильный ответ: <b>{}</b>".format(html.escape(right)))
            lines.append("🏆 Первым(ой) угадал(а) {} — +1 очко (всего {}) и {}.".format(
                mention(uid, user_name(winner)), total, coins_word(QUIZ_REWARD)))
        else:
            lines.append("⏰ Время вышло, никто не угадал. Правильный ответ: <b>{}</b>".format(html.escape(right)))
        if losers:
            lines.append("🤡 Промахнулись: {}".format(html.escape(", ".join(losers))))
        if quiz.get("fact"):
            lines.append("\n💡 {}".format(html.escape(quiz["fact"])))
        lines.append("\nЕщё вопрос — /quiz")
        self.edit(chat_id, quiz["message_id"], "\n".join(lines))

    # ============================================================ крокодил

    def croc_start(self, msg):
        chat = msg.get("chat") or {}
        chat_id = chat.get("id")
        with self.glock:
            current = self.crocs.get(chat_id)
            if current:
                return self.reply(msg, "Слово уже загадано! Подсказка: {}\n/hint — ещё подсказка, "
                                       "/giveup — сдаться".format(self.croc_pattern(current)))
            self.crocs[chat_id] = {"pending": True, "word": "\u0000"}
        try:
            with self.store.lock:
                c = self.store.chat(chat_id)
                recent = set(c.get("croc_recent") or [])
                pool = [w for w in CROC_WORDS if w not in recent] or CROC_WORDS
                word = random.choice(pool)
                c["croc_recent"] = (list(c.get("croc_recent") or []) + [word])[-80:]
                self.store.touch()
            self.typing(chat_id)
            explanation = None
            for _ in range(2):
                text = self.ai_line(chat, (
                    "Ты ведёшь игру «Крокодил» в этой беседе. Объясни слово «{}» так, чтобы его можно было "
                    "угадать: 2–3 предложения в своём стиле. Строго нельзя писать само слово, однокоренные "
                    "слова, его перевод и сколько в нём букв. Только объяснение, без вступлений.").format(word),
                    max_tokens=300)
                if text and not word_leaks(word, text):
                    explanation = text
                    break
            if not explanation:
                explanation = "мне лень объяснять. начинается на «{}», гадайте, умники".format(
                    word[0].upper())
            letters = len(word.replace(" ", ""))
            words_info = " ({} слова)".format(len(word.split())) if " " in word else ""
            text = ("🐊 <b>Крокодил</b>\n\nЯ загадал слово из {} {}{}. Вот описание:\n\n{}\n\n"
                    "<i>Пишите догадки прямо в чат. /hint — подсказка, /giveup — сдаться. "
                    "Угадавший получит +1 очко и {}. На всё {} минут.</i>").format(
                letters, plural(letters, "буквы", "букв", "букв"), words_info,
                html.escape(explanation), coins_word(CROC_REWARD), CROC_SECONDS // 60)
            sent = self.reply(msg, text)
            croc = {"word": word, "revealed": set(), "chat_id": chat_id, "started": time.time(),
                    "thread_id": msg.get("message_thread_id") if msg.get("is_topic_message") else None,
                    "message_id": (sent or {}).get("message_id")}
            token = object()
            croc["token"] = token
            with self.glock:
                self.crocs[chat_id] = croc
            timer = threading.Timer(CROC_SECONDS, self.croc_timeout, args=(chat_id, token))
            timer.daemon = True
            croc["timer"] = timer
            timer.start()
        except Exception as e:
            with self.glock:
                if (self.crocs.get(chat_id) or {}).get("pending"):
                    self.crocs.pop(chat_id, None)
            self.log("Крокодил: {!r}".format(e))

    def croc_pattern(self, croc):
        out = []
        for i, ch in enumerate(croc["word"]):
            if ch == " ":
                out.append("   ")
            else:
                out.append(ch.upper() if i in croc["revealed"] else "_")
        return "<code>{}</code>".format(" ".join(out).replace("     ", "   "))

    def croc_hint(self, msg):
        chat_id = (msg.get("chat") or {}).get("id")
        with self.glock:
            croc = self.crocs.get(chat_id)
            if not croc or croc.get("pending"):
                return self.reply(msg, "Сейчас ничего не загадано. Начать — /croc")
            word = croc["word"]
            hidden = [i for i, ch in enumerate(word) if ch != " " and i not in croc["revealed"]]
            letters = len(word.replace(" ", ""))
            if len(hidden) <= max(1, letters // 3):
                return self.reply(msg, "Больше подсказок не будет, позорище. {}".format(self.croc_pattern(croc)))
            if 0 not in croc["revealed"]:
                croc["revealed"].add(0)
            else:
                croc["revealed"].add(random.choice([i for i in hidden if i != 0] or hidden))
            pattern = self.croc_pattern(croc)
        self.reply(msg, "💡 Подсказка: {}\nДаже с этим не угадаете, спорим?".format(pattern))

    def croc_win(self, msg, croc):
        chat_id = croc["chat_id"]
        with self.glock:
            if self.crocs.get(chat_id) is not croc:
                return
            self.crocs.pop(chat_id, None)
        if croc.get("timer"):
            croc["timer"].cancel()
        user = msg.get("from") or {}
        uid = str(user.get("id"))
        with self.store.lock:
            c = self.store.chat(chat_id)
            self.remember_user(c, user)
            pts = c.setdefault("points", {})
            pts[uid] = pts.get(uid, 0) + 1
            coins = c.setdefault("coins", {})
            coins[uid] = coins.get(uid, START_COINS) + CROC_REWARD
            total = pts[uid]
            self.store.touch()
        secs = int(time.time() - croc["started"])
        self.reply(msg, "🎉 {} угадал(а)! Это было «<b>{}</b>».\n+1 очко (всего {}) и {}. "
                        "Ушло {} сек.\n\nЕщё раунд — /croc".format(
                            mention(uid, user_name(user)), html.escape(croc["word"]), total,
                            coins_word(CROC_REWARD), secs))

    def croc_giveup(self, msg):
        chat_id = (msg.get("chat") or {}).get("id")
        with self.glock:
            croc = self.crocs.get(chat_id)
            if not croc or croc.get("pending"):
                return self.reply(msg, "Сдаваться нечему, ничего не загадано. Начать — /croc")
            self.crocs.pop(chat_id, None)
        if croc.get("timer"):
            croc["timer"].cancel()
        self.reply(msg, "🏳 Слабаки. Это было «<b>{}</b>».\nЕщё раунд — /croc".format(html.escape(croc["word"])))

    def croc_timeout(self, chat_id, token):
        with self.glock:
            croc = self.crocs.get(chat_id)
            if not croc or croc.get("token") is not token:
                return
            self.crocs.pop(chat_id, None)
        self.send(chat_id, "⏰ Время вышло! Никто не угадал. Это было «<b>{}</b>». Позор беседе.\n"
                           "Ещё раунд — /croc".format(html.escape(croc["word"])),
                  reply_to=croc.get("message_id"), thread_id=croc.get("thread_id"))

    # ============================================================ казино

    def get_coins(self, c, uid):
        coins = c.setdefault("coins", {})
        if str(uid) not in coins:
            coins[str(uid)] = START_COINS
        return coins[str(uid)]

    def balance(self, msg):
        user = msg.get("from") or {}
        chat_id = (msg.get("chat") or {}).get("id")
        with self.store.lock:
            c = self.store.chat(chat_id)
            bal = self.get_coins(c, user.get("id"))
            self.store.touch()
        comment = ("Нищеброд." if bal < 100 else "Средненько." if bal < 1000
                   else "Богач, а толку." if bal < 5000 else "Олигарх беседы, вау.")
        self.reply(msg, "💰 {}, у тебя {}. {}".format(
            mention(user.get("id"), user_name(user)), coins_word(bal), comment))

    def bonus(self, msg):
        user = msg.get("from") or {}
        chat_id = (msg.get("chat") or {}).get("id")
        uid = str(user.get("id"))
        day = self.today()
        with self.store.lock:
            c = self.store.chat(chat_id)
            if (msg.get("chat") or {}).get("type") != "private":
                self.remember_user(c, user)
            got = c.setdefault("bonus", {})
            if got.get(uid) == day:
                return self.reply(msg, "Бонус уже получен сегодня, жадина. Приходи завтра.")
            got[uid] = day
            coins = c.setdefault("coins", {})
            coins[uid] = self.get_coins(c, uid) + DAILY_BONUS
            bal = coins[uid]
            self.store.touch()
        self.reply(msg, "🎁 Держи {} на бедность. Теперь у тебя {}.".format(
            coins_word(DAILY_BONUS), coins_word(bal)))

    @staticmethod
    def parse_bet(rest, balance):
        r = norm_word(rest).strip()
        if not r:
            return min(DEFAULT_BET, balance)
        if r in ("все", "all", "вабанк", "ва-банк", "allin", "all-in", "max", "макс"):
            return balance
        m = re.match(r"^(\d{1,9})", r)
        return int(m.group(1)) if m else None

    @staticmethod
    def payout(kind, value):
        """Множитель выигрыша и подпись к результату."""
        if kind == "dice":
            mult = {6: 3, 5: 2, 4: 1}.get(value, 0)
            return mult, "🎲 Выпало {}.".format(value)
        if kind == "darts":
            mult = {6: 3, 5: 2, 4: 1}.get(value, 0)
            label = {6: "🎯 В яблочко!", 5: "🎯 Почти в центр.", 4: "🎯 Неплохо.",
                     1: "🎯 Мимо мишени, косой."}.get(value, "🎯 Далеко от центра.")
            return mult, label
        if kind == "basket":
            return (2 if value >= 4 else 0), ("🏀 Попал!" if value >= 4 else "🏀 Мимо кольца.")
        if kind == "slot":
            v = value - 1
            reels = [v & 3, (v >> 2) & 3, (v >> 4) & 3]
            shown = " | ".join(SLOT_SYMBOLS[r] for r in reels)
            if reels == [3, 3, 3]:
                return 20, "🎰 [{}] ТРИ СЕМЁРКИ!".format(shown)
            if reels[0] == reels[1] == reels[2]:
                return 7, "🎰 [{}] Три в ряд!".format(shown)
            if reels.count(3) == 2:
                return 2, "🎰 [{}] Две семёрки.".format(shown)
            return 0, "🎰 [{}]".format(shown)
        return 0, ""

    def casino(self, msg, kind, rest):
        chat = msg.get("chat") or {}
        chat_id = chat.get("id")
        user = msg.get("from") or {}
        uid = str(user.get("id"))
        emoji, wait, title = DICE_GAMES[kind]
        with self.store.lock:
            c = self.store.chat(chat_id)
            bal = self.get_coins(c, uid)
            bet = self.parse_bet(rest, bal)
            if bet is None:
                return self.reply(msg, "Ставка — это число, гений. Например: /{} 100".format(kind))
            if bal <= 0:
                return self.reply(msg, "У тебя 0 монет, нищеброд. Возьми /bonus и не позорься.")
            if bet <= 0:
                return self.reply(msg, "Ставка ноль? Смело. Нет.")
            if bet > bal:
                return self.reply(msg, "У тебя всего {}, а ставишь {}. Математика — не твоё.".format(
                    coins_word(bal), bet))
            c["coins"][uid] = bal - bet
            self.store.touch()
        params = {"chat_id": chat_id, "emoji": emoji}
        if chat.get("type") != "private":
            params["reply_parameters"] = {"message_id": msg.get("message_id"), "allow_sending_without_reply": True}
        if msg.get("is_topic_message") and msg.get("message_thread_id"):
            params["message_thread_id"] = msg.get("message_thread_id")
        try:
            dice_msg = self.tg.call("sendDice", **params)
            value = int(((dice_msg or {}).get("dice") or {}).get("value"))
        except Exception as e:
            with self.store.lock:
                c = self.store.chat(chat_id)
                c["coins"][uid] = c["coins"].get(uid, 0) + bet
                self.store.touch()
            self.log("Казино: не смог бросить {} ({})".format(emoji, e))
            return self.reply(msg, "Кубик укатился под диван. Ставка возвращена.")
        time.sleep(wait)
        mult, label = self.payout(kind, value)
        win = int(bet * mult)
        with self.store.lock:
            c = self.store.chat(chat_id)
            c["coins"][uid] = c["coins"].get(uid, 0) + win
            new_bal = c["coins"][uid]
            self.store.touch()
        who = mention(uid, user_name(user))
        if win == 0:
            text = "{}\n{}, минус {}. {}".format(label, who, coins_word(bet), random.choice(CASINO_LOSE))
        elif win == bet:
            text = "{}\n{}, {}".format(label, who, random.choice(CASINO_REFUND))
        else:
            line = random.choice(CASINO_JACKPOT if mult >= 7 else CASINO_WIN)
            text = "{}\n{} выигрывает {} (+{})! {}".format(label, who, coins_word(win), win - bet, line)
        text += "\n💰 Баланс: {}".format(coins_word(new_bal))
        if new_bal <= 0:
            text += "\nТы банкрот 💀 Завтра возьми /bonus."
        reply_msg = dict(msg, message_id=dice_msg.get("message_id")) if dice_msg else msg
        self.reply(reply_msg, text)

    # ============================================================ рейтинги

    def top(self, msg):
        chat_id = (msg.get("chat") or {}).get("id")
        with self.store.lock:
            c = self.store.chat(chat_id)
            points = dict(c.get("points") or {})
            coins = dict(c.get("coins") or {})
            lohs = dict(c.get("loh_count") or {})
            names = {uid: self.name_of(c, uid) for uid in set(points) | set(coins) | set(lohs)}

        def section(title, data, unit):
            rows = sorted(data.items(), key=lambda x: -x[1])[:5]
            if not rows:
                return "{}\n<i>пока пусто</i>".format(title)
            medals = ["🥇", "🥈", "🥉", "4.", "5."]
            return "{}\n{}".format(title, "\n".join(
                "{} {} — {}".format(medals[i], html.escape(names.get(uid, "Кто-то")), unit(v))
                for i, (uid, v) in enumerate(rows)))

        text = "\n\n".join([
            "🏆 <b>Рейтинги беседы</b>",
            section("🧠 <b>Умники</b> (викторина + крокодил)", points,
                    lambda v: "{} {}".format(v, plural(v, "очко", "очка", "очков"))),
            section("💰 <b>Богачи</b>", coins, coins_word),
            section("🤡 <b>Лохи</b>", lohs, lambda v: "{} {}".format(v, plural(v, "раз", "раза", "раз"))),
        ])
        self.reply(msg, text)
