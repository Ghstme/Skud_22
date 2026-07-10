import asyncio
import logging
import os
import csv
import re
from datetime import datetime, timedelta
from pathlib import Path
from dotenv import load_dotenv
from maxapi import Bot, Dispatcher, F
from maxapi.types import MessageCreated, BotStarted, MessageButton
from maxapi.utils.inline_keyboard import InlineKeyboardBuilder
from maxapi.context import MemoryContext, StatesGroup, State

import sys

sys.path.insert(0, str(Path(__file__).parent.parent))
from config import SOB_FILE, TOKENS_FILE, LAST_FILE, STATUS_FILE, CHECK_INTERVAL, ENV_FILE, BOT_DIR

load_dotenv(ENV_FILE)
TOKEN = os.getenv("MAX_BOT_TOKEN")

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

bot = Bot(TOKEN)
dp = Dispatcher()

card_to_child = {}
chat_to_token = {}
child_status = {}
last_time = None


class AddChildDialog(StatesGroup):
    token = State()


def get_main_keyboard():
    builder = InlineKeyboardBuilder()
    builder.row(MessageButton(text="👤 Мои дети"), MessageButton(text="📊 Статус"))
    builder.row(MessageButton(text="➕ Добавить ребенка"), MessageButton(text="❓ Помощь"))
    return builder.as_markup()


def load_status():
    global child_status
    if Path(STATUS_FILE).exists():
        import json
        with open(STATUS_FILE, 'r', encoding='utf-8') as f:
            child_status = json.load(f)
    else:
        child_status = {}


def save_status():
    import json
    with open(STATUS_FILE, 'w', encoding='utf-8') as f:
        json.dump(child_status, f, ensure_ascii=False, indent=2, default=str)


def update_status(card_number, event_text, cod=''):
    event_lower = event_text.lower()
    if 'вход' in event_lower:
        status = 'in'
        direction = "Вход"
    elif 'выход' in event_lower:
        status = 'out'
        direction = "Выход"
    else:
        if cod == '5':
            prev = child_status.get(card_number, {}).get('status', 'out')
            status = 'in' if prev == 'out' else 'out'
            direction = "Вход" if status == 'in' else "Выход"
        elif cod == '17':
            prev = child_status.get(card_number, {}).get('status', 'out')
            status = 'in' if prev == 'out' else 'out'
            direction = "Вход" if status == 'in' else "Выход"
        else:
            status = 'out'
            direction = "Выход"

    if cod == '5':
        cod_text = "разрешен"
    elif cod == '17':
        cod_text = "совершен"
    else:
        cod_text = event_text

    child_status[card_number] = {
        'status': status,
        'time': datetime.now().isoformat(),
        'event': f"{direction} — {cod_text}"
    }
    save_status()
    return status


def get_child_status(card_number):
    return child_status.get(card_number)


def format_status_text(name, card, class_name):
    s = get_child_status(card)
    if not s:
        return f"👤 *{name}*\n📚 {class_name}\n🪪 Карта: `{card}`\n❓ Статус: *Неизвестно*\n\n"
    status = "🏫 *В ШКОЛЕ* ✅" if s['status'] == 'in' else "🏠 *НЕ В ШКОЛЕ* 🚪"
    try:
        t = datetime.fromisoformat(s['time']).strftime('%d.%m.%Y %H:%M:%S')
    except:
        t = s['time']
    return f"👤 *{name}*\n📚 {class_name}\n🪪 Карта: `{card}`\n📌 Статус: {status}\n🕐 {t}\n\n"


def get_user_id(event):
    return event.message.recipient.chat_id


def load_tokens():
    global card_to_child, chat_to_token
    card_to_child.clear()
    chat_to_token.clear()
    if not Path(TOKENS_FILE).exists():
        return
    with open(TOKENS_FILE, 'r', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            card = row['card_number'].strip()
            token = row['token'].strip()
            chat_id = row.get('parent_chat_id', '').strip()
            card_to_child[card] = {'name': row['child_name'], 'class': row['child_class'], 'token': token,
                                   'chat_id': chat_id}
            if chat_id:
                chat_to_token[chat_id] = token


def save_chat(token, chat_id):
    rows = []
    updated = False
    with open(TOKENS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row['token'] == token and not row.get('parent_chat_id'):
                row['parent_chat_id'] = str(chat_id)
                updated = True
            rows.append(row)
    if not updated:
        return False
    with open(TOKENS_FILE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    chat_to_token[str(chat_id)] = token
    for data in card_to_child.values():
        if data['token'] == token:
            data['chat_id'] = str(chat_id)
    return True


def get_children_by_parent(chat_id):
    return [{'card': c, 'name': d['name'], 'class': d['class'], 'token': d['token']}
            for c, d in card_to_child.items() if d.get('chat_id') == str(chat_id)]


def get_last():
    if Path(LAST_FILE).exists():
        try:
            with open(LAST_FILE, 'r') as f:
                content = f.read().strip()
                if content:
                    dt = datetime.fromisoformat(content)
                    logging.info(f"📖 Загружено last_processed: {dt.strftime('%d.%m.%Y %H:%M:%S')}")
                    return dt
                else:
                    logging.warning(f"⚠️ Файл {LAST_FILE} пустой")
        except Exception as e:
            logging.warning(f"⚠️ Ошибка чтения {LAST_FILE}: {e}")
    else:
        logging.info(f"🆕 Файл {LAST_FILE} не найден")
    return None


def save_last(dt):
    with open(LAST_FILE, 'w') as f:
        f.write(dt.isoformat())
    logging.info(f"💾 Сохранено last_processed: {dt.strftime('%d.%m.%Y %H:%M:%S')}")


def parse_sob():
    if not Path(SOB_FILE).exists():
        return []

    last = get_last()
    now = datetime.now()
    entries = []

    with open(SOB_FILE, 'r', encoding='utf-8') as f:
        for line in f.readlines()[1:]:
            if not line.strip():
                continue
            parts = [p.strip('"') for p in line.strip().split(';')]
            if len(parts) < 10:
                continue
            try:
                dt = datetime.strptime(f"{parts[0]} {parts[1]}", "%d.%m.%Y %H:%M:%S")
                if dt > now:
                    continue
                if last is not None and dt <= last:
                    continue
                card = parts[2].strip()
                sobit = parts[9].strip()
                cod = parts[8].strip()
                if 'разрешен' not in sobit.lower():
                    continue
                if card:
                    update_status(card, sobit, cod)
                    entries.append({
                        'datetime': dt,
                        'card_number': card,
                        'name': f"{parts[4]} {parts[5]}".strip(),
                        'class': parts[3],
                        'event_text': sobit,
                        'cod': cod,
                        'sobit': sobit
                    })
            except:
                continue
    return entries


async def get_context(chat_id, user_id):
    return MemoryContext(chat_id=chat_id, user_id=user_id)


async def send_message(chat_id, text, keyboard=None):
    if keyboard:
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            format="markdown",
            attachments=[keyboard]
        )
    else:
        await bot.send_message(
            chat_id=chat_id,
            text=text,
            format="markdown"
        )


async def check_sob():
    global last_time
    last_time = get_last()

    while True:
        try:
            entries = parse_sob()
            if entries:
                entries.sort(key=lambda x: x['datetime'])
                for e in entries:
                    if e['card_number'] in card_to_child:
                        data = card_to_child[e['card_number']]
                        if data.get('chat_id'):
                            sobit = e.get('sobit', '')
                            event_lower = sobit.lower()
                            if 'выход' in event_lower and 'разрешен' in event_lower:
                                event_text = "Вышел(-ла) из школы"
                            elif 'вход' in event_lower and 'разрешен' in event_lower:
                                event_text = "Пришел(-ла) в школу"
                            else:
                                continue
                            message = (
                                f"*{data['name'].split()[0]}*\n"
                                f"{event_text}\n"
                                f"🕐 {e['datetime'].strftime('%d.%m.%Y %H:%M:%S')}"
                            )
                            await send_message(data['chat_id'], message)
                last_sent_time = entries[-1]['datetime']
                if last_time is None or last_sent_time > last_time:
                    last_time = last_sent_time
                    save_last(last_time)
        except:
            pass
        await asyncio.sleep(CHECK_INTERVAL)


@dp.bot_started()
async def on_start(event: BotStarted):
    await send_message(
        event.chat_id,
        f"""👋 *Вас приветствует СКУД Бот!* 🏫

    🔑 Введите 5-значный токен, выданный в школе.
    📝 Пример: `12345`

    📌 После привязки вы будете получать уведомления о входе/выходе ребенка.
    👨‍👩‍👧‍👦 Для нескольких детей — введите токены по очереди.

    ❓ /help - помощь
    📊 /status - статус ребенка""",
        get_main_keyboard()
    )


@dp.message_created(F.message.body.text == "/start")
async def start_command(event: MessageCreated):
    uid = get_user_id(event)
    load_tokens()
    children = get_children_by_parent(uid)
    if children:
        text = "👋 С возвращением!\n\n✅ Ваши дети:\n" + "\n".join(
            [f"{i + 1}. 👤 {c['name']} ({c['class']})" for i, c in enumerate(children)])
        await send_message(uid, text, get_main_keyboard())
    else:
        await send_message(uid, "👋 Введите 5-значный токен.\n📝 Пример: `12345`", get_main_keyboard())


@dp.message_created(F.message.body.text == "/help")
async def help_command(event: MessageCreated):
    await send_message(get_user_id(event),
                       "📖 /start - главное\n/my - мои дети\n/status - статус\n/help - помощь\n\n🔑 Введите токен.",
                       get_main_keyboard())


@dp.message_created(F.message.body.text == "/status")
async def status_command(event: MessageCreated):
    uid = get_user_id(event)
    load_tokens()
    load_status()
    children = get_children_by_parent(uid)
    if not children:
        await send_message(uid, "⚠️ Нет привязанных детей.", get_main_keyboard())
        return
    text = "📊 *Статус детей:*\n\n" + "".join([format_status_text(c['name'], c['card'], c['class']) for c in children])
    await send_message(uid, text + f"\n🕐 Обновлено: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
                       get_main_keyboard())


@dp.message_created(F.message.body.text == "/my")
async def my_command(event: MessageCreated):
    uid = get_user_id(event)
    load_tokens()
    children = get_children_by_parent(uid)
    if not children:
        await send_message(uid, "⚠️ Нет привязанных детей.", get_main_keyboard())
        return
    text = "👨‍👩‍👧‍👦 *Ваши дети:*\n\n" + "\n".join(
        [f"{i + 1}. 👤 *{c['name']}*\n   📚 {c['class']}\n   🔑 `{c['token']}`\n   🪪 Карта: `{c['card']}`\n" for i, c in
         enumerate(children)])
    await send_message(uid, text, get_main_keyboard())


@dp.message_created(F.message.body.text == "👤 Мои дети")
async def my_children_button(event: MessageCreated):
    await my_command(event)


@dp.message_created(F.message.body.text == "📊 Статус")
async def status_button(event: MessageCreated):
    await status_command(event)


@dp.message_created(F.message.body.text == "➕ Добавить ребенка")
async def add_child_button(event: MessageCreated):
    uid = get_user_id(event)
    ctx = await get_context(uid, uid)
    await ctx.set_state(AddChildDialog.token)
    await send_message(
        uid,
        "👶 *Добавление ребенка*\n\n"
        "Введите 5-значный токен ребенка, выданный в школе.\n"
        "📝 Пример: `12345`\n\n"
        "❗ Токен должен быть выдан администрацией школы.",
        get_main_keyboard()
    )


@dp.message_created(F.message.body.text == "❓ Помощь")
async def help_button(event: MessageCreated):
    await help_command(event)


@dp.message_created(F.message.body.text)
async def text_handler(event: MessageCreated):
    uid = get_user_id(event)
    text = event.message.body.text.strip()
    keyboard = get_main_keyboard()

    if text in ["👤 Мои дети", "📊 Статус", "➕ Добавить ребенка", "❓ Помощь"]:
        return

    ctx = await get_context(uid, uid)
    state = await ctx.get_state()

    if state == AddChildDialog.token:
        if not re.match(r'^\d{5}$', text):
            await send_message(uid, "❌ Токен должен состоять из 5 цифр.\n📝 Пример: `12345`", keyboard)
            return
        load_tokens()
        for card, data in card_to_child.items():
            if data['token'] == text:
                if data.get('chat_id') and data['chat_id'] != str(uid):
                    await send_message(uid, f"⚠️ {data['name']} уже привязан(-а) к другому родителю.", keyboard)
                    await ctx.clear()
                    return
                if data.get('chat_id') == str(uid):
                    await send_message(uid, f"✅ {data['name']} уже привязан(-а) к вам.", keyboard)
                    await ctx.clear()
                    return
                if save_chat(text, uid):
                    await ctx.clear()
                    await send_message(
                        uid,
                        f"✅ *Ребенок добавлен!*\n\n"
                        f"👤 {data['name']}\n"
                        f"📚 {data['class']}\n"
                        f"🎉 Уведомления включены!\n\n"
                        f"📌 Если есть еще дети — введите их токены.",
                        keyboard
                    )
                return
        await send_message(
            uid,
            "❌ *Токен не найден!*\n\n"
            "Проверьте правильность введенного токена.\n"
            "Если вы уверены, что токен верный — обратитесь в школу.\n\n"
            "❗ Токены выдаются классным руководителем.",
            keyboard
        )
        await ctx.clear()
        return

    if not re.match(r'^\d{5}$', text):
        await send_message(
            uid,
            "❌ *Неверный формат!*\n\n"
            "Я понимаю только 5-значные токены, выданные в школе.\n"
            "📝 Пример токена: `12345`\n\n"
            "📌 Используйте кнопки меню или /help для справки.",
            keyboard
        )
        return

    load_tokens()
    for card, data in card_to_child.items():
        if data['token'] == text:
            if data.get('chat_id') and data['chat_id'] != str(uid):
                await send_message(uid, f"⚠️ {data['name']} уже привязан к другому родителю.", keyboard)
                return
            if data.get('chat_id') == str(uid):
                await send_message(uid, f"✅ {data['name']} уже привязан к вам.", keyboard)
                return
            if save_chat(text, uid):
                await send_message(
                    uid,
                    f"✅ *Токен подтвержден!*\n\n"
                    f"👤 Ребенок: {data['name']}\n"
                    f"📚 Класс: {data['class']}\n"
                    f"🎉 Уведомления включены!\n\n"
                    f"📌 Если у вас есть еще дети — введите их токены.",
                    keyboard
                )
            return
    await send_message(
        uid,
        "❌ *Токен не найден!*\n\n"
        "Проверьте правильность введенного токена.\n",
        keyboard
    )


async def main():
    load_tokens()
    load_status()
    asyncio.create_task(check_sob())
    logging.info("🚀 Бот запущен!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())