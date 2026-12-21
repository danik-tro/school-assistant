# teacher.py
# Кабінет учителя: створення, аналіз, редагування та затвердження завдань.

import pandas as pd
import streamlit as st

import database
from demo_tasks import add_demo_tasks
from llm import analyze_task

GRADES = ["5", "6", "7", "8", "9", "10", "11"]
DIFFICULTIES = ["легка", "середня", "складна"]
STATUS_LABELS = {"draft": "чернетка", "approved": "затверджено"}


def empty_draft():
    # Порожня чернетка критеріїв для ручного заповнення
    return {
        "criteria": [{"id": "C1", "description": "", "expected": ""}],
        "typical_errors": [],
        "alternative_answers": [],
        "hint_guidelines": [],
        "answer_restrictions": [],
    }


def clean_text(value):
    # Нові рядки таблиці можуть бути порожніми (None або NaN)
    if value is None or pd.isna(value):
        return ""
    return str(value).strip()


def table_to_list(table, first_column):
    # Перетворює таблицю з st.data_editor на список словників.
    # Рядки з порожньою першою колонкою пропускаємо.
    result = []
    for row in table.to_dict("records"):
        if clean_text(row[first_column]) == "":
            continue
        clean_row = {}
        for column in row:
            clean_row[column] = clean_text(row[column])
        result.append(clean_row)
    return result


def text_to_list(text):
    # Кожен непорожній рядок тексту стає елементом списку
    result = []
    for line in text.split("\n"):
        if line.strip() != "":
            result.append(line.strip())
    return result


def show_task_editor(task, prefix):
    # Форма завдання. task = None для нового завдання.
    # prefix потрібен, щоб поля різних форм не плутались.
    if task is None:
        task = {}

    # Чернетку критеріїв зберігаємо в session_state, щоб AI міг її заповнити
    draft_key = prefix + "_draft"
    version_key = prefix + "_version"
    if draft_key not in st.session_state:
        if "criteria" in task:
            st.session_state[draft_key] = {
                "criteria": task["criteria"],
                "typical_errors": task["typical_errors"],
                "alternative_answers": task["alternative_answers"],
                "hint_guidelines": task["hint_guidelines"],
                "answer_restrictions": task["answer_restrictions"],
            }
        else:
            st.session_state[draft_key] = empty_draft()
        st.session_state[version_key] = 0

    draft = st.session_state[draft_key]
    version = str(st.session_state[version_key])

    grade = task.get("grade", "8")
    difficulty = task.get("difficulty", "середня")

    form_data = {
        "title": st.text_input("Назва завдання", task.get("title", ""), key=prefix + "_title"),
        "subject": st.text_input("Навчальна дисципліна", task.get("subject", ""), key=prefix + "_subject"),
        "grade": st.selectbox("Клас", GRADES, GRADES.index(grade), key=prefix + "_grade"),
        "topic": st.text_input("Навчальна тема", task.get("topic", ""), key=prefix + "_topic"),
        "difficulty": st.selectbox("Рівень складності", DIFFICULTIES, DIFFICULTIES.index(difficulty), key=prefix + "_difficulty"),
        "question": st.text_area("Умова завдання", task.get("question", ""), key=prefix + "_question"),
        "reference_answer": st.text_area("Еталонна відповідь", task.get("reference_answer", ""), key=prefix + "_reference"),
        "teacher_notes": st.text_area("Додаткові пояснення (необов'язково)", task.get("teacher_notes", ""), key=prefix + "_notes"),
    }

    # ---- Аналіз за допомогою AI ----
    analysis_done = False
    if st.button("Проаналізувати завдання за допомогою AI", key=prefix + "_ai"):
        if form_data["question"] == "" or form_data["reference_answer"] == "":
            st.warning("Спочатку заповніть умову та еталонну відповідь.")
        else:
            with st.spinner("Мовна модель аналізує завдання..."):
                try:
                    st.session_state[draft_key] = analyze_task(form_data)
                    st.session_state[version_key] += 1
                    analysis_done = True
                except Exception as error:
                    st.error("Не вдалося проаналізувати завдання. Створіть критерії вручну нижче.")
                    st.caption(str(error))
    if analysis_done:
        st.rerun()

    # ---- Редагування критеріїв ----
    st.markdown("**Критерії правильності** (можна редагувати, додавати й видаляти рядки)")
    criteria_table = st.data_editor(
        pd.DataFrame(draft["criteria"], columns=["id", "description", "expected"]),
        num_rows="dynamic",
        key=prefix + "_criteria_" + version,
    )

    st.markdown("**Типові помилки** (категорії E1–E9)")
    errors_table = st.data_editor(
        pd.DataFrame(draft["typical_errors"], columns=["category", "description"]),
        num_rows="dynamic",
        key=prefix + "_errors_" + version,
    )

    alternative_text = st.text_area(
        "Альтернативні правильні відповіді (кожна з нового рядка)",
        "\n".join(draft["alternative_answers"]), key=prefix + "_alt_" + version,
    )
    guidelines_text = st.text_area(
        "Напрями підказок (кожен з нового рядка)",
        "\n".join(draft["hint_guidelines"]), key=prefix + "_guide_" + version,
    )
    restrictions_text = st.text_area(
        "Що не можна розкривати учневі (кожне з нового рядка)",
        "\n".join(draft["answer_restrictions"]), key=prefix + "_restr_" + version,
    )

    # ---- Збереження ----
    column1, column2 = st.columns(2)
    save_draft = column1.button("Зберегти чернетку", key=prefix + "_save")
    approve = column2.button("Затвердити завдання", key=prefix + "_approve")

    if save_draft or approve:
        new_task = form_data.copy()
        new_task["criteria"] = table_to_list(criteria_table, "id")
        new_task["typical_errors"] = table_to_list(errors_table, "category")
        new_task["alternative_answers"] = text_to_list(alternative_text)
        new_task["hint_guidelines"] = text_to_list(guidelines_text)
        new_task["answer_restrictions"] = text_to_list(restrictions_text)

        if approve:
            new_task["status"] = "approved"
        else:
            new_task["status"] = "draft"

        if new_task["title"] == "" or new_task["question"] == "" or new_task["reference_answer"] == "":
            st.error("Заповніть назву, умову та еталонну відповідь.")
            return
        if len(new_task["criteria"]) == 0:
            st.error("Додайте хоча б один критерій.")
            return

        if "id" in task:
            database.update_task(task["id"], new_task)
        else:
            database.add_task(new_task)
            # Новий лічильник — нова порожня форма
            st.session_state["new_task_counter"] += 1

        del st.session_state[draft_key]
        st.session_state["teacher_message"] = "Завдання збережено (" + STATUS_LABELS[new_task["status"]] + ")."
        st.rerun()


def show_task_details(task):
    st.write("**Предмет:**", task["subject"], " | **Клас:**", task["grade"],
             " | **Тема:**", task["topic"], " | **Складність:**", task["difficulty"])
    st.write("**Умова:**", task["question"])
    st.write("**Еталонна відповідь:**", task["reference_answer"])
    st.write("**Критерії:**")
    st.dataframe(pd.DataFrame(task["criteria"]))
    st.write("**Типові помилки:**")
    st.dataframe(pd.DataFrame(task["typical_errors"]))


def show_task_bank():
    tasks = database.get_all_tasks()

    if st.button("Додати демонстраційні завдання"):
        add_demo_tasks()
        st.rerun()

    if len(tasks) == 0:
        st.info("Завдань ще немає.")
        return

    # Списки предметів і класів для фільтрів
    subjects = []
    grades = []
    for task in tasks:
        if task["subject"] not in subjects:
            subjects.append(task["subject"])
        if task["grade"] not in grades:
            grades.append(task["grade"])

    column1, column2 = st.columns(2)
    subject_filter = column1.selectbox("Предмет", ["Усі"] + subjects)
    grade_filter = column2.selectbox("Клас", ["Усі"] + grades)

    filtered_tasks = []
    for task in tasks:
        if subject_filter != "Усі" and task["subject"] != subject_filter:
            continue
        if grade_filter != "Усі" and task["grade"] != grade_filter:
            continue
        filtered_tasks.append(task)

    rows = []
    for task in filtered_tasks:
        rows.append({
            "id": task["id"],
            "Назва": task["title"],
            "Предмет": task["subject"],
            "Клас": task["grade"],
            "Тема": task["topic"],
            "Статус": STATUS_LABELS[task["status"]],
        })
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    if len(filtered_tasks) == 0:
        return

    # Вибір завдання для перегляду
    task_names = []
    for task in filtered_tasks:
        task_names.append(str(task["id"]) + ". " + task["title"])

    selected_name = st.selectbox("Оберіть завдання", task_names)
    task = filtered_tasks[task_names.index(selected_name)]

    st.subheader(task["title"])
    show_task_details(task)

    if st.button("Створити копію завдання"):
        database.copy_task(task["id"])
        st.session_state["teacher_message"] = "Копію створено як чернетку."
        st.rerun()

    # Завдання з тестування змінювати не можна — лише через копію
    if database.is_task_used(task["id"]):
        st.info("Це завдання вже використовується в тестуванні. Щоб змінити його, створіть копію.")
    else:
        with st.expander("Редагувати завдання"):
            show_task_editor(task, "edit" + str(task["id"]))


def show_teacher_page():
    st.header("Кабінет учителя")

    if "new_task_counter" not in st.session_state:
        st.session_state["new_task_counter"] = 0

    if "teacher_message" in st.session_state:
        st.success(st.session_state.pop("teacher_message"))

    tab_new, tab_bank = st.tabs(["Нове завдання", "Банк завдань"])

    with tab_new:
        st.caption("Заповніть завдання, потім створіть критерії за допомогою AI або вручну.")
        show_task_editor(None, "new" + str(st.session_state["new_task_counter"]))

    with tab_bank:
        show_task_bank()
