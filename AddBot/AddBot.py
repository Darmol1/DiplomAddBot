import sqlite3

def get_connection():
    conn = sqlite3.connect('university.db')
    conn.row_factory = sqlite3.Row 
    return conn

# 1. Отримання розкладу з вибором дня (1-7)
def get_schedule(tg_id, day):
    with get_connection() as conn:
        cursor = conn.cursor()
        # Спочатку дізнаємося роль та групу/ID викладача
        user = cursor.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        
        if not user:
            return None

        if user['role'] == 'student':
            # Запит для студента (по group_id)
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
            # Запит для викладача (по teacher_record_id)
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

# 2. Пошук інформації про викладача
def get_teacher_info(subject_name):
    with get_connection() as conn:
        cursor = conn.cursor()
        sql = """
            SELECT t.full_name, t.department, t.contact_info 
            FROM teachers t
            JOIN subjects sub ON sub.id = (SELECT subject_id FROM schedule WHERE subject_id = sub.id LIMIT 1)
            WHERE sub.subject_name LIKE ?
        """
        cursor.execute(sql, (f"%{subject_name}%",))
        return cursor.fetchone()

# 3. Функція оновлення даних користувача
def update_user_profile(tg_id, new_name=None, new_group_id=None):
    with get_connection() as conn:
        cursor = conn.cursor()
        if new_name:
            cursor.execute("UPDATE users SET user_name = ? WHERE tg_id = ?", (new_name, tg_id))
        if new_group_id:
            cursor.execute("UPDATE users SET group_id = ? WHERE tg_id = ?", (new_group_id, tg_id))
        print("Profile updated.")

# --- Тестування логіки через консольне меню ---
def main_menu():
    test_id = 550123456 # Наш тестовий студент
    
    while True:
        print("\n--- TEST MENU ---")
        print("1. View Schedule")
        print("2. Find Teacher Info")
        print("3. Edit Profile")
        print("0. Exit")
        
        choice = input("Select option: ")
        
        if choice == '1':
            day = input("Enter day number (1-Mon, 2-Tue, etc.): ")
            rows = get_schedule(test_id, int(day))
            if rows:
                for r in rows:
                    # Якщо це студент, виводимо викладача, якщо викладач - групу
                    target = r['teacher'] if 'teacher' in r.keys() else r['group_ref']
                    print(f"[{r['pair_number']}] {r['subject_name']} | {target} | {r['classroom']}")
            else:
                print("No lessons for this day.")
                
        elif choice == '2':
            subj = input("Enter subject name: ")
            t = get_teacher_info(subj)
            if t:
                print(f"Teacher: {t['full_name']}\nDept: {t['department']}\nContact: {t['contact_info']}")
            else:
                print("Not found.")
                
        elif choice == '0':
            break

if __name__ == "__main__":
    main_menu()