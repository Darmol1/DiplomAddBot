from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

# Вибір ролі
role_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Студент"), KeyboardButton(text="Викладач")]
    ],
    resize_keyboard=True,
    one_time_keyboard=True
)

# Головне меню з днями тижня
def get_main_menu_kb():
    keyboard = [
        [KeyboardButton(text="Понеділок"), KeyboardButton(text="Вівторок"), KeyboardButton(text="Середа")],
        [KeyboardButton(text="Четвер"), KeyboardButton(text="П'ятниця"), KeyboardButton(text="Субота")],
        [KeyboardButton(text="Мій профіль"), KeyboardButton(text="Що зараз?")]
    ]
    return ReplyKeyboardMarkup(keyboard=keyboard, resize_keyboard=True)

# Кнопка під повідомленням профілю
def get_profile_inline_kb():
    keyboard = [
        [InlineKeyboardButton(text="❌ Видалити профіль", callback_data="delete_profile")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=keyboard)