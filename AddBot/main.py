import asyncio
from aiogram import Bot, Dispatcher, F, Router
from aiogram.types import Message, ReplyKeyboardRemove
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from datetime import datetime

from config import BOT_TOKEN
import database as db
import keyboards as kb

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Словник для перетворення текстової назви дня в номер для БД
DAYS_MAP = {
    "Понеділок": 1, "Вівторок": 2, "Середа": 3,
    "Четвер": 4, "П'ятниця": 5, "Субота": 6
}

class Registration(StatesGroup):
    waiting_for_role = State()
    waiting_for_name = State()
    waiting_for_group = State()

@dp.message(Command("start"))
async def start_handler(message: Message, state: FSMContext):
    user = db.get_user(message.from_user.id)
    if user:
        await message.answer(f"Вітаю знову, {user['user_name']}!", reply_markup=kb.get_main_menu_kb())
    else:
        await message.answer("Привіт! Давай зареєструємось. Ти Студент чи Викладач?", reply_markup=kb.role_kb)
        await state.set_state(Registration.waiting_for_role)

# Обробка вибору ролі
@dp.message(Registration.waiting_for_role, F.text.in_(["Студент", "Викладач"]))
async def process_role(message: Message, state: FSMContext):
    # Зберігаємо роль англійською для БД, щоб логіка в database.py не зламалася
    role_eng = "student" if message.text == "Студент" else "teacher"
    await state.update_data(role=role_eng)
    await message.answer("Введіть ваше повне ім'я (ПІБ):", reply_markup=ReplyKeyboardRemove())
    await state.set_state(Registration.waiting_for_name)

# Обробка введення імені
@dp.message(Registration.waiting_for_name)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(name=message.text)
    data = await state.get_data()
    
    if data['role'] == 'student':
        await message.answer("Введіть назву вашої групи (наприклад, КН-21):")
    else:
        # Для викладача теж зробимо пошук за ПІБ, щоб не вводити ID
        await message.answer("Введіть ваше ПІБ для перевірки у базі (наприклад, Бондаренко):")
    await state.set_state(Registration.waiting_for_group)

# Фінальне збереження
@dp.message(Registration.waiting_for_group)
async def process_group(message: Message, state: FSMContext):
    search_query = message.text
    data = await state.get_data()
    tg_id = message.from_user.id
    
    if data['role'] == 'student':
        group_id = db.get_group_id_by_name(search_query)
        if group_id:
            db.register_user(tg_id, data['name'], data['role'], group_id=group_id)
        else:
            await message.answer(f"Групу '{search_query}' не знайдено. Спробуйте ще раз або зверніться до адміна.")
            return
    else:
        teacher_id = db.get_teacher_id_by_name(search_query)
        if teacher_id:
            db.register_user(tg_id, data['name'], data['role'], teacher_id=teacher_id)
        else:
            await message.answer(f"Викладача '{search_query}' не знайдено в базі. Спробуйте ще раз.")
            return
    
    await state.clear()
    await message.answer("Чудово! Реєстрацію завершено.", 
                         reply_markup=kb.get_main_menu_kb())

# Обробка натискання на кнопку дня тижня
@dp.message(F.text.in_(DAYS_MAP.keys()))
async def show_schedule_by_text(message: Message):
    day_num = DAYS_MAP[message.text]
    tg_id = message.from_user.id
    
    schedule = db.get_schedule(tg_id, day_num)
    
    if not schedule:
        await message.answer(f"На {message.text.lower()} занять не знайдено.")
    else:
        response = f"📅 Розклад на {message.text}:\n\n"
        for row in schedule:
            # Визначаємо, що виводити: викладача чи групу (як ми робили в консолі)
            target = row['teacher'] if 'teacher' in row.keys() else row['group_ref']
            response += f"🔹 {row['pair_number']} пара: {row['subject_name']}\n"
            response += f"📍 Кабінет: {row['classroom']} | {target}\n"
            response += "----------------------------\n"
        await message.answer(response)

# Обробка натискання кнопки "Мій профіль"
@dp.message(F.text == "Мій профіль")
async def show_profile(message: Message):
    user = db.get_user(message.from_user.id)
    
    if not user:
        await message.answer("Вас не знайдено в базі. Напишіть /start для реєстрації.")
        return

    # Визначаємо роль та назву підрозділу
    if user['role'] == 'student':
        role_text = "Студент"
        # Беремо назву групи, яку ми витягнули через LEFT JOIN
        location_info = f"Група: {user['group_name']}"
    else:
        role_text = "Викладач"
        # Беремо ПІБ викладача з офіційного реєстру (таблиця teachers)
        location_info = f"Викладач у базі: {user['teacher_record_name']}"
    
    profile_info = (
        f"👤 **Ваш профіль**\n\n"
        f"Ім'я: {user['user_name']}\n"
        f"Роль: {role_text}\n"
        f"{location_info}\n"
        f"Telegram ID: `{user['tg_id']}`"
    )
    
    await message.answer(
        profile_info, 
        reply_markup=kb.get_profile_inline_kb(), 
        parse_mode="Markdown"
    )

# Обробка натискання на Inline-кнопку "Видалити профіль"
@dp.callback_query(F.data == "delete_profile")
async def process_delete_profile(callback):
    db.delete_user(callback.from_user.id)
    
    # Відповідаємо на callback, щоб прибрати іконку годинника
    await callback.answer("Профіль видалено")
    
    # Повідомляємо користувача та видаляємо старе меню
    await callback.message.answer(
        "Ваш профіль було видалено. Надішліть /start, щоб зареєструватися знову.",
        reply_markup=ReplyKeyboardRemove()
    )
    # Видаляємо саме повідомлення з профілем для чистоти чату
    await callback.message.delete()

@dp.message(F.text == "Що зараз?")
async def current_pair_handler(message: Message):
    now = datetime.now()
    current_time = now.time()
    today_idx = now.isoweekday() # 1-Пн, ..., 7-Нд

    user = db.get_user(message.from_user.id)
    if not user:
        await message.answer("Спочатку зареєструйтесь за допомогою /start")
        return

    # 1. Спочатку перевіряємо СЬОГОДНІ
    schedule_today = db.get_schedule(user['tg_id'], today_idx)
    
    if schedule_today:
        for pair in schedule_today:
            p_num = pair['pair_number']
            if p_num not in db.PAIRS_TIME: continue
            
            start_str, end_str = db.PAIRS_TIME[p_num]
            start_t = datetime.strptime(start_str, "%H:%M").time()
            
            # Якщо пара йде зараз
            if db.is_time_between(start_str, end_str, current_time):
                target = pair['teacher'] if user['role'] == 'student' else pair['group_ref']
                await message.answer(
                    f"📖 **Зараз іде {p_num}-та пара**\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"📘 Предмет: *{pair['subject_name']}*\n"
                    f"📍 Локація: {pair['classroom']} | {target}\n"
                    f"⏳ Закінчиться о {end_str}", 
                    parse_mode="Markdown"
                )
                return

            # Якщо пара буде сьогодні пізніше
            if current_time < start_t:
                target = pair['teacher'] if user['role'] == 'student' else pair['group_ref']
                await message.answer(
                    f"⏳ **Сьогодні ще буде {p_num}-та пара**\n"
                    f"━━━━━━━━━━━━━━\n"
                    f"🔔 Початок о {start_str}\n"
                    f"📘 Предмет: *{pair['subject_name']}*\n"
                    f"📍 Локація: {pair['classroom']}",
                    parse_mode="Markdown"
                )
                return

    # 2. Якщо на сьогодні все або пар немає — ШУКАЄМО НАСТУПНИЙ НАВЧАЛЬНИЙ ДЕНЬ
    DAYS_UA = {1: "Понеділок", 2: "Вівторок", 3: "Середа", 4: "Четвер", 5: "П'ятниця", 6: "Субота", 7: "Неділя"}
    
    next_day = today_idx
    for _ in range(7): # Перевіряємо наступні 7 днів
        next_day = next_day + 1 if next_day < 7 else 1
        
        if next_day == 7: continue # Неділю зазвичай пропускаємо
        
        next_schedule = db.get_schedule(user['tg_id'], next_day)
        if next_schedule:
            # Беремо найпершу пару знайденого дня
            first_pair = next_schedule[0]
            p_num = first_pair['pair_number']
            start_str, _ = db.PAIRS_TIME[p_num]
            target = first_pair['teacher'] if user['role'] == 'student' else first_pair['group_ref']
            
            day_name = "завтра" if _ == 0 else DAYS_UA[next_day]
            
            await message.answer(
                f"📅 **Найближчі пари аж у {day_name.lower()}**\n"
                f"━━━━━━━━━━━━━━\n"
                f"🕒 {p_num}-та пара о {start_str}\n"
                f"📘 Предмет: *{first_pair['subject_name']}*\n"
                f"📍 Кабінет: {first_pair['classroom']} | {target}",
                parse_mode="Markdown"
            )
            return

    await message.answer("Схоже, у вас взагалі немає пар у базі. Насолоджуйтесь вічними канікулами! 😎")

async def main():
    print("Бот запущений...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())