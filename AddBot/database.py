import sqlite3
from config import DB_NAME
from datetime import datetime

def get_connection():
    # Підключення до бази з підтримкою імен колонок
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def get_user(tg_id):
    # Отримання даних користувача разом із назвою групи або ПІБ викладача
    with get_connection() as conn:
        cursor = conn.cursor()
        sql = """
            SELECT u.*, g.group_name, t.full_name as teacher_record_name
            FROM users u
            LEFT JOIN groups g ON u.group_id = g.id
            LEFT JOIN teachers t ON u.teacher_record_id = t.id
            WHERE u.tg_id = ?
        """
        cursor.execute(sql, (tg_id,))
        return cursor.fetchone()

def register_user(tg_id, name, role, group_id=None, teacher_id=None):
    # Запис нового користувача в БД
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO users (tg_id, user_name, role, group_id, teacher_record_id) VALUES (?, ?, ?, ?, ?)",
            (tg_id, name, role, group_id, teacher_id)
        )

def delete_user(tg_id):
    # Видалення профілю
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE tg_id = ?", (tg_id,))

def get_group_id_by_name(group_name):
    # Пошук ID групи за її текстовою назвою
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM groups WHERE group_name = ?", (group_name,))
        res = cursor.fetchone()
        return res['id'] if res else None

def get_teacher_id_by_name(name):
    # Пошук ID викладача за прізвищем
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM teachers WHERE full_name LIKE ?", (f"%{name}%",))
        res = cursor.fetchone()
        return res['id'] if res else None

def get_schedule(tg_id, day):
    # Отримання розкладу залежно від ролі користувача
    with get_connection() as conn:
        cursor = conn.cursor()
        user = get_user(tg_id)
        if not user: return None

        if user['role'] == 'student':
            sql = """
                SELECT s.pair_number, sub.subject_name, t.full_name as teacher, s.classroom
                FROM schedule s
                JOIN subjects sub ON s.subject_id = sub.id
                JOIN teachers t ON s.teacher_id = t.id
                WHERE s.group_id = ? AND s.day_of_week = ?
                ORDER BY s.pair_number
            """
            cursor.execute(sql, (user['group_id'], day))
        else:
            sql = """
                SELECT s.pair_number, sub.subject_name, g.group_name as group_ref, s.classroom
                FROM schedule s
                JOIN subjects sub ON s.subject_id = sub.id
                JOIN groups g ON s.group_id = g.id
                WHERE s.teacher_id = ? AND s.day_of_week = ?
                ORDER BY s.pair_number
            """
            cursor.execute(sql, (user['teacher_record_id'], day))
        return cursor.fetchall()

# Розклад дзвінків
PAIRS_TIME = {
    1: ("08:30", "10:05"),
    2: ("10:20", "11:55"),
    3: ("12:10", "13:45"),
    4: ("14:15", "15:50"),
    5: ("16:00", "17:35"),
    6: ("17:45", "19:20")
}

def is_time_between(begin_time, end_time, check_time=None):
    check_time = check_time or datetime.now().time()
    begin_t = datetime.strptime(begin_time, "%H:%M").time()
    end_t = datetime.strptime(end_time, "%H:%M").time()
    return begin_t <= check_time <= end_t