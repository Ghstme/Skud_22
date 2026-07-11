import asyncio
import logging
from logging.handlers import RotatingFileHandler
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

log_file = Path(__file__).parent.parent / "data" / "bot.log"
log_file.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger()
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

file_handler = RotatingFileHandler(
    log_file,
    maxBytes=5 * 1024 * 1024,
    backupCount=3,
    encoding='utf-8'
)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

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
    builder.row(MessageButton(text="📜 История"), MessageButton(text="➕ Добавить ребенка"))
    builder.row(MessageButton(text="❓ Помощь"))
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
            chat_ids = []
            if chat_id:
                chat_ids = [cid.strip() for cid in chat_id.split(',') if cid.strip()]
            card_to_child[card] = {
                'name': row['child_name'],
                'class': row['child_class'],
                'token': token,
                'chat_ids': chat_ids
            }
            for cid in chat_ids:
                if cid:
                    chat_to_token[cid] = token


def save_chat(token, chat_id):
    rows = []
    updated = False
    with open(TOKENS_FILE, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            if row['token'] == token:
                existing_chat_ids = row.get('parent_chat_id', '').strip()
                chat_ids_list = [cid.strip() for cid in existing_chat_ids.split(',') if cid.strip()]
                if str(chat_id) not in chat_ids_list:
                    chat_ids_list.append(str(chat_id))
                    row['parent_chat_id'] = ','.join(chat_ids_list)
                    updated = True
            rows.append(row)
    if not updated:
        return False
    with open(TOKENS_FILE, 'w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            filtered_row = {key: row.get(key, '') for key in fieldnames}
            writer.writerow(filtered_row)
    chat_to_token[str(chat_id)] = token
    for data in card_to_child.values():
        if data['token'] == token:
            if str(chat_id) not in data['chat_ids']:
                data['chat_ids'].append(str(chat_id))
    return True


def get_children_by_parent(chat_id):
    chat_id_str = str(chat_id)
    return [{'card': c, 'name': d['name'], 'class': d['class'], 'token': d['token']}
            for c, d in card_to_child.items()
            if chat_id_str in d.get('chat_ids', [])]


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
                card_raw = parts[7].strip()
                import re
                match = re.search(r'\(([^)]+)\)', card_raw)
                if match:
                    card_number = match.group(1)
                else:
                    card_number = card_raw
                sobit = parts[9].strip()
                cod = parts[8].strip()
                if 'разрешен' not in sobit.lower():
                    continue
                if card_number:
                    update_status(card_number, sobit, cod)
                    entries.append({
                        'datetime': dt,
                        'card_number': card_number,
                        'name': f"{parts[4]} {parts[5]}".strip(),
                        'class': parts[3],
                        'event_text': sobit,
                        'cod': cod,
                        'sobit': sobit
                    })
            except Exception as e:
                logging.warning(f"Ошибка парсинга строки: {e}")
                continue
    return entries


def get_child_history(card_number, limit=20):
    if not Path(SOB_FILE).exists():
        return []
    history = []
    with open(SOB_FILE, 'r', encoding='utf-8') as f:
        for line in f.readlines()[1:]:
            if not line.strip():
                continue
            parts = [p.strip('"') for p in line.strip().split(';')]
            if len(parts) < 10:
                continue
            try:
                card_raw = parts[7].strip()
                import re
                match = re.search(r'\(([^)]+)\)', card_raw)
                if match:
                    current_card = match.group(1)
                else:
                    current_card = card_raw
                if current_card != card_number:
                    continue
                sobit = parts[9].strip()
                if 'разрешен' not in sobit.lower():
                    continue
                dt = datetime.strptime(f"{parts[0]} {parts[1]}", "%d.%m.%Y %H:%M:%S")
                event_lower = sobit.lower()
                if 'вход' in event_lower:
                    event_type = "🚪 Вход"
                elif 'выход' in event_lower:
                    event_type = "🚪 Выход"
                else:
                    event_type = "🔄 Другое"
                history.append({
                    'datetime': dt,
                    'event': event_type,
                    'event_text': sobit
                })
            except Exception as e:
                continue
    history.sort(key=lambda x: x['datetime'], reverse=True)
    return history[:limit]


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
                        chat_ids = data.get('chat_ids', [])
                        if chat_ids:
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
                            for chat_id in chat_ids:
                                if chat_id:
                                    try:
                                        await send_message(chat_id, message)
                                    except Exception as ex:
                                        logging.error(f"Ошибка отправки сообщения {chat_id}: {ex}")
                last_sent_time = entries[-1]['datetime']
                if last_time is None or last_sent_time > last_time:
                    last_time = last_sent_time
                    save_last(last_time)
        except Exception as e:
            logging.error(f"Ошибка в check_sob: {e}")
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
    📊 /status - статус ребенка
    📜 /history - история проходов""",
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
                       "📖 /start - главное\n/my - мои дети\n/status - статус\n/history - история проходов\n/help - помощь\n\n🔑 Введите токен.",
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


@dp.message_created(F.message.body.text == "/history")
async def history_command(event: MessageCreated):
    uid = get_user_id(event)
    load_tokens()
    children = get_children_by_parent(uid)
    if not children:
        await send_message(uid, "⚠️ Нет привязанных детей.", get_main_keyboard())
        return
    if len(children) == 1:
        child = children[0]
        history = get_child_history(child['card'], limit=20)
        if not history:
            await send_message(
                uid,
                f"📜 *История проходов для {child['name']}*\n\n"
                f"❌ История не найдена.",
                get_main_keyboard()
            )
            return
        text = f"📜 *История проходов для {child['name']}*\n\n"
        for h in history:
            text += f"{h['datetime'].strftime('%d.%m %H:%M')} - {h['event']}\n"
        await send_message(uid, text, get_main_keyboard())
    else:
        text = "👨‍👩‍👧‍👦 *Выберите ребенка для просмотра истории:*\n\n"
        for i, child in enumerate(children):
            text += f"{i + 1}. {child['name']} ({child['class']})\n"
        text += f"\n📝 Введите номер ребенка (1-{len(children)})"
        await send_message(uid, text, get_main_keyboard())


@dp.message_created(F.message.body.text == "📜 История")
async def history_button(event: MessageCreated):
    await history_command(event)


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
    if text in ["👤 Мои дети", "📊 Статус", "📜 История", "➕ Добавить ребенка", "❓ Помощь"]:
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
                chat_ids = data.get('chat_ids', [])
                if str(uid) in chat_ids:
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
    load_tokens()
    children = get_children_by_parent(uid)
    if children and len(children) > 1 and text.isdigit():
        child_index = int(text) - 1
        if 0 <= child_index < len(children):
            child = children[child_index]
            history = get_child_history(child['card'], limit=20)
            if not history:
                await send_message(
                    uid,
                    f"📜 *История проходов для {child['name']}*\n\n"
                    f"❌ История не найдена.",
                    keyboard
                )
                return
            history_text = f"📜 *История проходов для {child['name']}*\n\n"
            for h in history:
                history_text += f"{h['datetime'].strftime('%d.%m.%Y %H:%M')} - {h['event']}\n"
            await send_message(uid, history_text, keyboard)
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
            chat_ids = data.get('chat_ids', [])
            if str(uid) in chat_ids:
                await send_message(uid, f"✅ {data['name']} уже привязан(-а) к вам.", keyboard)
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
    try:
        await bot.delete_webhook()
        logging.info("✅ Webhook успешно удален")
    except Exception as e:
        logging.warning(f"⚠️ Ошибка при удалении webhook: {e}")
    asyncio.create_task(check_sob())
    logging.info("🚀 Бот запущен!")
    await dp.start_polling(bot)


if __name__ == '__main__':
    asyncio.run(main())
