"""Лабораторная работа №9. Вариант 7 — Проверка данных.

Python 3.11+, используются только стандартные модули re и sqlite3.
"""
import re
import sqlite3

students = [
    {'name': 'Aida', 'group': 'IS-24-01', 'score': 82, 'attendance': 91, 'email': 'aida@atu.edu.kz'},
    {'name': 'Miras', 'group': 'IS-24-01', 'score': 69, 'attendance': 88, 'email': 'miras@atu.edu.kz'},
    {'name': 'Dana', 'group': 'IS-24-02', 'score': 91, 'attendance': 96, 'email': 'dana@atu.edu.kz'},
    {'name': 'Timur', 'group': 'IS-24-02', 'score': 74, 'attendance': 62, 'email': 'timur_at_atu.kz'},
    {'name': 'Aliya', 'group': 'IS-24-03', 'score': 87, 'attendance': 79, 'email': 'aliya@atu.edu.kz'},
    {'name': 'Arman', 'group': 'IS-24-03', 'score': 55, 'attendance': 72, 'email': 'arman@atu.edu.kz'},
]

GROUP_PATTERN = r'^[A-Z]{2}-\d{2}-\d{2}$'
EMAIL_PATTERN = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'


def is_valid_email(email: str) -> bool:
    """Проверяет соответствие адреса формату email."""
    return re.fullmatch(EMAIL_PATTERN, email) is not None


def build_corrections(records: list[dict]) -> list[dict]:
    """Создает предложения по исправлению ошибочных email без изменения исходных данных."""
    corrections = []
    for student in records:
        old_email = student["email"]
        if not is_valid_email(old_email):
            # В исходном наборе домен учебной почты — atu.edu.kz.
            # Для записи Timur предполагаемое исправление: заменить _at_ на @ и добавить .edu.
            proposed = old_email.replace("_at_", "@")
            if proposed.endswith("@atu.kz"):
                proposed = proposed[:-len("@atu.kz")] + "@atu.edu.kz"
            corrections.append({
                "name": student["name"],
                "old_email": old_email,
                "suggested_email": proposed,
                "valid_after_correction": is_valid_email(proposed),
            })
    return corrections


def run_base_tasks(records: list[dict]) -> None:
    print("=== Задание 1. Сравнение стилей ===")
    passed_imperative = []
    for student in records:
        if student["score"] >= 75:
            passed_imperative.append(student["name"])
    passed_declarative = [
        student["name"] for student in records if student["score"] >= 75
    ]
    print("Императивно:", passed_imperative)
    print("Декларативно:", passed_declarative)
    print("Результаты совпадают:", passed_imperative == passed_declarative)

    print("\n=== Задание 2. Условия для коллекции ===")
    has_excellent = any(s["score"] >= 90 for s in records)
    all_attended = all(s["attendance"] >= 60 for s in records)
    average = sum(s["score"] for s in records) / len(records) if records else 0
    print("Есть отличник:", has_excellent)
    print("Посещаемость всех не ниже 60%:", all_attended)
    print("Средний балл:", round(average, 1))

    changed_records = [
        {**s, "attendance": 59} if s["name"] == "Timur" else s
        for s in records
    ]
    changed_all_attended = all(s["attendance"] >= 60 for s in changed_records)
    print("После изменения посещаемости Timur на 59%:", changed_all_attended)

    print("\n=== Задание 3. Проверка регулярными выражениями ===")
    invalid_groups = [
        s["group"] for s in records
        if re.fullmatch(GROUP_PATTERN, s["group"]) is None
    ]
    invalid_emails = [s["email"] for s in records if not is_valid_email(s["email"])]
    print("Ошибочные группы:", invalid_groups if invalid_groups else "нет")
    print("Ошибочные email:", invalid_emails if invalid_emails else "нет")


def run_sql_tasks(records: list[dict]) -> None:
    connection = sqlite3.connect(":memory:")
    try:
        cursor = connection.cursor()
        cursor.execute("""
            CREATE TABLE students (
                name TEXT NOT NULL,
                group_name TEXT NOT NULL,
                score INTEGER NOT NULL,
                attendance INTEGER NOT NULL,
                email TEXT NOT NULL
            )
        """)
        rows = [
            (s["name"], s["group"], s["score"], s["attendance"], s["email"])
            for s in records
        ]
        cursor.executemany(
            "INSERT INTO students VALUES (?, ?, ?, ?, ?)", rows
        )
        connection.commit()

        print("\n=== Задание 5. SQL: выборка и сортировка ===")
        query = """
            SELECT name, score, attendance
            FROM students
            WHERE score >= 75 AND attendance >= 70
            ORDER BY score DESC
        """
        selected = cursor.execute(query).fetchall()
        for row in selected:
            print(row)
        if not selected:
            print("Нет записей, соответствующих условию.")

        print("\nSQL: группировка и агрегирование")
        group_query = """
            SELECT group_name,
                   COUNT(*) AS student_count,
                   ROUND(AVG(score), 1) AS average_score
            FROM students
            GROUP BY group_name
            HAVING AVG(score) >= 70
            ORDER BY average_score DESC
        """
        grouped = cursor.execute(group_query).fetchall()
        for row in grouped:
            print(row)
        if not grouped:
            print("Нет групп, соответствующих условию.")

        print("\n=== Задание 6. Интегрированный результат ===")
        rating_query = """
            SELECT name, group_name, score, email
            FROM students
            WHERE score >= 70 AND attendance >= 70
            ORDER BY score DESC
        """
        result = cursor.execute(rating_query).fetchall()
        valid_result = [row for row in result if is_valid_email(row[3])]
        if valid_result:
            for place, row in enumerate(valid_result, start=1):
                name, group_name, score, email = row
                print(f"{place}. {name} | {group_name} | {score} | {email}")
        else:
            print("Нет допущенных студентов с корректным email.")

        return
    finally:
        connection.close()


def run_variant_7(records: list[dict]) -> list[dict]:
    """Вариант 7: проверить все записи, найти ошибочные email и предложить исправления."""
    print("\n=== Индивидуальный вариант 7. Проверка данных ===")
    print("Проверка всех записей:")
    for student in records:
        status = "корректный" if is_valid_email(student["email"]) else "ошибочный"
        print(f"- {student['name']}: {student['email']} — {status}")

    corrections = build_corrections(records)
    print("\nСписок исправлений:")
    if not corrections:
        print("Ошибочных адресов нет.")
    else:
        for item in corrections:
            print(
                f"- {item['name']}: {item['old_email']} -> "
                f"{item['suggested_email']} "
                f"(проверка: {'успешно' if item['valid_after_correction'] else 'не пройдена'})"
            )
    return corrections


def main() -> None:
    run_base_tasks(students)
    run_sql_tasks(students)
    run_variant_7(students)


if __name__ == "__main__":
    main()
