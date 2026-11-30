import os
import json
import requests
import telebot
from telebot import types

# =========================
# SANYA AI 5.4 TURBO
# =========================

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")

MODEL = "gemini-3.5-flash-lite"
CHANNEL = "@SANYAAI51"
MEMORY_FILE = "telegram_memory.json"

if not BOT_TOKEN or not API_KEY:
    raise RuntimeError(
        "Добавь TELEGRAM_BOT_TOKEN и GEMINI_API_KEY в секреты"
    )

bot = telebot.TeleBot(BOT_TOKEN)

SYSTEM_PROMPT = """
Ты SANYA AI 5.4 TURBO.
Ты дружелюбный русскоязычный ИИ-помощник.
Отвечай понятно, полезно и по существу.
Если не знаешь ответ, честно скажи об этом.
"""

# =========================
# ПАМЯТЬ
# =========================

def load_memory():
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

memory = load_memory()
search_mode = set()

def save_memory():
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, ensure_ascii=False, indent=2)

# =========================
# КЛАВИАТУРА
# =========================

def main_keyboard():
    kb = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )
    kb.row("💬 Общение", "🔍 Поиск")
    kb.row("🧠 Память", "🗑 Очистить память")
    kb.row("⚙️ Настройки", "ℹ️ Помощь")
    return kb

# =========================
# ПРОВЕРКА ПОДПИСКИ
# =========================

def is_subscribed(user_id):
    try:
        member = bot.get_chat_member(CHANNEL, user_id)
        return member.status in [
            "creator", "administrator", "member"
        ]
    except Exception:
        return False

def subscription_message(chat_id):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton(
            "📢 Подписаться",
            url="https://t.me/SANYAAI51"
        )
    )
    kb.add(
        types.InlineKeyboardButton(
            "✅ Проверить подписку",
            callback_data="check_sub"
        )
    )
    bot.send_message(
        chat_id,
        "Чтобы пользоваться SANYA AI, подпишись на наш канал!",
        reply_markup=kb
    )

# =========================
# GEMINI
# =========================

def ask_gemini(user_id, question):
    url = (
        "https://generativelanguage.googleapis.com/"
        f"v1beta/models/{MODEL}:generateContent"
    )

    history = memory.get(str(user_id), [])

    contents = []

    for item in history[-8:]:
        role = "user" if item["role"] == "user" else "model"
        contents.append({
            "role": role,
            "parts": [{"text": item["text"]}]
        })

    contents.append({
        "role": "user",
        "parts": [{"text": question}]
    })

    data = {
        "system_instruction": {
            "parts": [{"text": SYSTEM_PROMPT}]
        },
        "contents": contents,
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 700
        }
    }

    response = requests.post(
        url,
        params={"key": API_KEY},
        json=data,
        timeout=(5, 25)
    )

    response.raise_for_status()
    result = response.json()

    answer = result["candidates"][0]["content"]["parts"][0]["text"]

    history.append({"role": "user", "text": question})
    history.append({"role": "assistant", "text": answer})

    memory[str(user_id)] = history[-8:]
    save_memory()

    return answer

# =========================
# ПОИСК
# =========================

def search_web(query):
    results = []

    try:
        r = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q": query,
                "format": "json",
                "no_html": 1
            },
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=7
        )

        data = r.json()

        if data.get("AbstractText"):
            results.append(data["AbstractText"])

        for item in data.get("RelatedTopics", [])[:4]:
            if isinstance(item, dict) and item.get("Text"):
                results.append(item["Text"])

    except Exception:
        pass

    try:
        r = requests.get(
            "https://ru.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json"
            },
            headers={"User-Agent": "SANYAAI/5.4"},
            timeout=7
        )

        data = r.json()

        for item in data["query"]["search"][:3]:
            results.append(
                item["title"] + ": " + item["snippet"]
            )

    except Exception:
        pass

    if not results:
        return "Поиск не нашёл результатов."

    return "\n\n".join(results)[:3500]

# =========================
# СТАРТ
# =========================

@bot.message_handler(commands=["start"])
def start(message):
    if not is_subscribed(message.from_user.id):
        subscription_message(message.chat.id)
        return

    bot.send_message(
        message.chat.id,
        "Привет! Я SANYA AI 5.4 TURBO 🤖\n"
        "Готов отвечать на твои вопросы!",
        reply_markup=main_keyboard()
    )

# =========================
# ПРОВЕРКА ПОДПИСКИ
# =========================

@bot.callback_query_handler(
    func=lambda call: call.data == "check_sub"
)
def check_sub(call):
    if is_subscribed(call.from_user.id):
        bot.answer_callback_query(
            call.id, "Подписка подтверждена!"
        )
        bot.send_message(
            call.message.chat.id,
            "Добро пожаловать в SANYA AI! 🤖",
            reply_markup=main_keyboard()
        )
    else:
        bot.answer_callback_query(
            call.id,
            "Подписка пока не найдена.",
            show_alert=True
        )

# =========================
# СООБЩЕНИЯ
# =========================

@bot.message_handler(content_types=["text"])
def handle_message(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    text = message.text.strip()

    if not is_subscribed(user_id):
        subscription_message(chat_id)
        return

    if text == "💬 Общение":
        search_mode.discard(user_id)
        bot.send_message(chat_id, "Режим общения включён 💬")
        return

    if text == "🔍 Поиск":
        search_mode.add(user_id)
        bot.send_message(
            chat_id,
            "Напиши, что нужно найти в интернете 🔍"
        )
        return

    if text == "🧠 Память":
        count = len(memory.get(str(user_id), []))
        bot.send_message(
            chat_id,
            f"🧠 Память включена.\n"
            f"Сохранено сообщений: {count}"
        )
        return

    if text == "🗑 Очистить память":
        memory[str(user_id)] = []
        save_memory()
        bot.send_message(chat_id, "Память очищена! 🗑")
        return

    if text == "⚙️ Настройки":
        bot.send_message(
            chat_id,
            "⚙️ Настройки SANYA AI\n"
            "Модель: " + MODEL + "\n"
            "Память: включена"
        )
        return

    if text == "ℹ️ Помощь":
        bot.send_message(
            chat_id,
            "Я умею:\n"
            "💬 Общаться\n"
            "🔍 Искать информацию\n"
            "🧠 Сохранять историю общения"
        )
        return

    if user_id in search_mode:
        bot.send_message(chat_id, "🔍 Ищу информацию...")
        result = search_web(text)
        bot.send_message(chat_id, result[:4000])
        return

    bot.send_chat_action(chat_id, "typing")

    try:
        answer = ask_gemini(user_id, text)
        bot.send_message(chat_id, answer[:4000])
    except Exception as e:
        print("Gemini error:", e)
        bot.send_message(
            chat_id,
            "Не получилось получить ответ. Попробуй ещё раз."
        )

# =========================
# ЗАПУСК
# =========================

print("SANYA AI 5.4 TURBO запущен!")
bot.infinity_polling(
    skip_pending=True,
    timeout=30,
    long_polling_timeout=30
      )
