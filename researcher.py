# researcher.py
# Кабінет дослідника: створення тестувань, перегляд результатів, експорт CSV.

import json
import random

import pandas as pd
import streamlit as st

import database
from algorithm import ALGORITHM_VERSION
from llm import MODEL_NAME

GRADES = ["5", "6", "7", "8", "9", "10", "11"]

MODE_LABELS = {
    "prompt": "Prompt Engineering",
    "adaptive": "Авторський алгоритм",
    "random": "Випадковий розподіл між двома режимами",
}

STATUS_LABELS = {"active": "активне", "closed": "закрите"}


def generate_experiment_code():
    # Код на зразок PHY-8K42. Перевіряємо, щоб він був унікальним.
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    symbols = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

    while True:
        code = ""
        for i in range(3):
            code += random.choice(letters)
        code += "-"
        for i in range(4):
            code += random.choice(symbols)

        if database.get_experiment_by_code(code) is None:
            return code


def average(column):
    # Середнє значення без помилок для порожніх даних
    if len(column) == 0:
        return 0
    value = column.mean()
    if pd.isna(value):
        return 0
    return round(value, 2)


def apply_filter(table, column, value):
    if value == "Усі" or column not in table.columns:
        return table
    return table[table[column] == value]


# ---------- Створення тестування ----------

def show_new_experiment():
    tasks = database.get_all_tasks()

    # Для тестування можна обирати лише затверджені завдання
    approved_tasks = []
    task_names = []
    for task in tasks:
        if task["status"] == "approved":
            approved_tasks.append(task)
            task_names.append(str(task["id"]) + ". " + task["title"] + " (" + task["subject"] + ", " + task["grade"] + " клас)")

    if len(approved_tasks) == 0:
        st.warning("Немає затверджених завдань. Спочатку затвердіть завдання в кабінеті вчителя.")
        return

    with st.form("new_experiment", clear_on_submit=True):
        title = st.text_input("Назва тестування")
        description = st.text_area("Опис")
        subject = st.text_input("Навчальна дисципліна")
        grade = st.selectbox("Клас", GRADES, index=3)
        selected_names = st.multiselect("Завдання (у потрібному порядку)", task_names)
        max_attempts = st.number_input("Максимальна кількість спроб на завдання", 1, 10, 3)
        mode = st.radio("Експериментальний режим", ["prompt", "adaptive", "random"],
                        format_func=MODE_LABELS.get)
        status = st.selectbox("Статус", ["active", "closed"], format_func=STATUS_LABELS.get)
        submitted = st.form_submit_button("Створити тестування")

    if not submitted:
        return

    if title.strip() == "" or len(selected_names) == 0:
        st.error("Вкажіть назву та оберіть хоча б одне завдання.")
        return

    # Знаходимо id обраних завдань
    task_ids = []
    for name in selected_names:
        task_ids.append(approved_tasks[task_names.index(name)]["id"])

    code = generate_experiment_code()
    database.add_experiment({
        "code": code,
        "title": title.strip(),
        "description": description,
        "subject": subject.strip(),
        "grade": grade,
        "mode": mode,
        "max_attempts": int(max_attempts),
        "status": status,
        "model_name": MODEL_NAME,
        "algorithm_version": ALGORITHM_VERSION,
    }, task_ids)

    st.success("Тестування створено! Код для учнів: " + code)


def show_experiments_list():
    experiments = database.get_all_experiments()
    if len(experiments) == 0:
        st.info("Тестувань ще немає.")
        return

    rows = []
    names = []
    for experiment in experiments:
        rows.append({
            "Код": experiment["code"],
            "Назва": experiment["title"],
            "Предмет": experiment["subject"],
            "Клас": experiment["grade"],
            "Режим": MODE_LABELS[experiment["mode"]],
            "Спроб": experiment["max_attempts"],
            "Статус": STATUS_LABELS[experiment["status"]],
            "Модель": experiment["model_name"],
            "Версія алгоритму": experiment["algorithm_version"],
        })
        names.append(experiment["code"] + " — " + experiment["title"])
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    selected_name = st.selectbox("Змінити статус тестування", names)
    experiment = experiments[names.index(selected_name)]

    column1, column2 = st.columns(2)
    if column1.button("Зробити активним"):
        database.update_experiment_status(experiment["id"], "active")
        st.rerun()
    if column2.button("Закрити"):
        database.update_experiment_status(experiment["id"], "closed")
        st.rerun()


# ---------- Результати ----------

def show_mode_comparison(results, attempts, sessions):
    rows = []
    for mode in ["prompt", "adaptive"]:
        mode_results = results[results["assigned_mode"] == mode]
        mode_attempts = attempts[attempts["assigned_mode"] == mode]
        mode_hints = mode_attempts[mode_attempts["hint_level"] > 0]
        mode_sessions = sessions[sessions["assigned_mode"] == mode]

        success = 0
        if len(mode_results) > 0:
            success = len(mode_results[mode_results["status"] == "solved"]) / len(mode_results) * 100

        rows.append({
            "Режим": MODE_LABELS[mode],
            "Учасників": len(mode_sessions),
            "Успішність, %": round(success, 1),
            "Середня кількість спроб": average(mode_results["total_attempts"]),
            "Середня кількість підказок": average(mode_results["total_hints"]),
            "Середній рівень підказки": average(mode_hints["hint_level"]),
            "Середній час, с": average(mode_results["duration_seconds"]),
        })

    comparison = pd.DataFrame(rows)
    st.dataframe(comparison, hide_index=True)

    column1, column2 = st.columns(2)
    with column1:
        st.write("Успішність за режимами, %")
        st.bar_chart(comparison, x="Режим", y="Успішність, %")
    with column2:
        st.write("Середня кількість підказок")
        st.bar_chart(comparison, x="Режим", y="Середня кількість підказок")


def show_results():
    sessions = database.get_sessions_dataframe()
    attempts = database.get_attempts_dataframe()
    results = database.get_task_results_dataframe()

    if len(sessions) == 0:
        st.info("Результатів ще немає.")
        return

    # ---- Фільтри ----
    column1, column2, column3, column4 = st.columns(4)
    experiment_filter = column1.selectbox("Тестування", ["Усі"] + list(sessions["experiment_title"].unique()))
    subject_filter = column2.selectbox("Предмет", ["Усі"] + list(sessions["subject"].unique()))
    mode_filter = column3.selectbox("Режим", ["Усі", "prompt", "adaptive"])
    task_filter = column4.selectbox("Завдання", ["Усі"] + list(results["task_title"].unique()))

    tables = []
    for table in [sessions, attempts, results]:
        table = apply_filter(table, "experiment_title", experiment_filter)
        table = apply_filter(table, "subject", subject_filter)
        table = apply_filter(table, "assigned_mode", mode_filter)
        table = apply_filter(table, "task_title", task_filter)
        tables.append(table)
    sessions = tables[0]
    attempts = tables[1]
    results = tables[2]

    # ---- Основні показники ----
    solved = results[results["status"] == "solved"]
    hints = attempts[attempts["hint_level"] > 0]
    later_attempts = attempts[attempts["attempt_number"] > 1]

    success_rate = 0
    if len(results) > 0:
        success_rate = len(solved) / len(results) * 100

    column1, column2, column3, column4 = st.columns(4)
    column1.metric("Учасників", len(sessions))
    column2.metric("Завершених сесій", len(sessions[sessions["status"] == "finished"]))
    column3.metric("Виконаних завдань", len(solved))
    column4.metric("Навчальних спроб", len(attempts))

    column1, column2, column3, column4 = st.columns(4)
    column1.metric("Успішність, %", round(success_rate, 1))
    column2.metric("Середня к-сть підказок", average(results["total_hints"]))
    column3.metric("Середній рівень підказки", average(hints["hint_level"]))
    column4.metric("Середній час завдання, с", average(results["duration_seconds"]))

    column1, column2, column3, column4 = st.columns(4)
    column1.metric("Середня к-сть спроб", average(results["total_attempts"]))
    column2.metric("Повтор помилок, %", round(average(later_attempts["repeated_error"]) * 100, 1))
    column3.metric("Середній час LLM, с", average(attempts["llm_time_seconds"]))
    column4.metric("Середня динаміка прогресу", average(attempts["progress_delta"]))

    # Як завершувалися завдання
    st.write("Завершення завдань: виконано — " + str(len(solved)) +
             ", вичерпано спроби — " + str(len(results[results["status"] == "max_attempts"])) +
             ", пропущено — " + str(len(results[results["status"] == "skipped"])))

    # ---- Порівняння режимів ----
    st.subheader("Порівняння експериментальних режимів")
    show_mode_comparison(results, attempts, sessions)

    # ---- Зміна прогресу між спробами ----
    st.subheader("Середній прогрес за номером спроби")
    if len(attempts) > 0:
        progress_table = attempts.groupby(["attempt_number", "assigned_mode"])["progress"].mean().reset_index()
        st.line_chart(progress_table, x="attempt_number", y="progress", color="assigned_mode")

    # ---- Розподіл помилок ----
    st.subheader("Розподіл категорій помилок")
    error_counts = {}
    for text in attempts["error_categories_json"]:
        for category in json.loads(text):
            if category not in error_counts:
                error_counts[category] = 0
            error_counts[category] += 1
    if len(error_counts) > 0:
        error_table = pd.DataFrame({"Категорія": list(error_counts.keys()), "Кількість": list(error_counts.values())})
        st.bar_chart(error_table, x="Категорія", y="Кількість")

    # ---- Порівняння за предметами ----
    st.subheader("Успішність за предметами, %")
    subject_rows = []
    for subject in results["subject"].unique():
        subject_results = results[results["subject"] == subject]
        subject_solved = subject_results[subject_results["status"] == "solved"]
        subject_rows.append({"Предмет": subject, "Успішність, %": len(subject_solved) / len(subject_results) * 100})
    if len(subject_rows) > 0:
        st.bar_chart(pd.DataFrame(subject_rows), x="Предмет", y="Успішність, %")

    # ---- Первинні дані та експорт ----
    st.subheader("Первинні результати")
    st.dataframe(attempts)

    column1, column2, column3 = st.columns(3)
    column1.download_button("Спроби (CSV)", attempts.to_csv(index=False).encode("utf-8-sig"),
                            "attempts.csv", "text/csv")
    column2.download_button("Результати завдань (CSV)", results.to_csv(index=False).encode("utf-8-sig"),
                            "task_results.csv", "text/csv")

    # Для експертів: лише відповіді та підказки, БЕЗ режиму, у випадковому порядку
    expert_table = attempts[attempts["hint_text"] != ""]
    expert_table = expert_table[["task_title", "question", "answer", "hint_text"]]
    expert_table = expert_table.sample(frac=1)
    column3.download_button("Для експертів (CSV)", expert_table.to_csv(index=False).encode("utf-8-sig"),
                            "expert_review.csv", "text/csv")


def show_researcher_page():
    st.header("Кабінет дослідника")

    tab_new, tab_list, tab_results = st.tabs(["Нове тестування", "Тестування", "Результати"])

    with tab_new:
        show_new_experiment()
    with tab_list:
        show_experiments_list()
    with tab_results:
        show_results()
