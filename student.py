# student.py
# Кабінет учня: введення коду тестування, виконання завдань, отримання підказок.
# Поточна сесія зберігається в st.session_state, результати — у базі даних.

import random
import time

import streamlit as st

import database
from algorithm import (
    calculate_progress,
    calculate_progress_delta,
    is_repeated_error,
    select_hint_with_algorithm,
)
from llm import evaluate_answer, generate_hint, select_hint_with_llm


def generate_participant_code():
    # Випадковий ідентифікатор учасника, наприклад P-7KX2QM
    symbols = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    code = "P-"
    for i in range(6):
        code += random.choice(symbols)
    return code


def assign_mode(experiment):
    # Призначаємо експериментальний режим новій сесії
    if experiment["mode"] != "random":
        return experiment["mode"]

    # Випадковий розподіл блоками по 2 учасники:
    # перший у блоці отримує випадковий режим, другий — протилежний.
    # Так кількість учнів у двох групах завжди майже однакова.
    modes = database.get_session_modes(experiment["id"])

    if len(modes) % 2 == 0:
        return random.choice(["prompt", "adaptive"])

    if modes[-1] == "prompt":
        return "adaptive"
    return "prompt"


def start_session(code):
    # Повертає текст помилки або "" якщо все добре
    experiment = database.get_experiment_by_code(code)

    if experiment is None:
        return "Тестування з таким кодом не знайдено."
    if experiment["status"] != "active":
        return "Це тестування зараз неактивне."

    tasks = database.get_experiment_tasks(experiment["id"])
    if len(tasks) == 0:
        return "У цьому тестуванні немає завдань."

    participant_code = generate_participant_code()
    mode = assign_mode(experiment)
    session_id = database.add_session(participant_code, experiment["id"], mode)

    st.session_state["session_id"] = session_id
    st.session_state["participant_code"] = participant_code
    st.session_state["experiment"] = experiment
    st.session_state["mode"] = mode
    st.session_state["tasks"] = tasks
    st.session_state["task_index"] = 0
    start_new_task()
    return ""


def start_new_task():
    # Підготовка до нового завдання: очищаємо історію спроб
    st.session_state["history"] = []
    st.session_state["task_start_time"] = time.time()
    st.session_state["attempt_start_time"] = time.time()


def finish_current_task(status):
    # status: "solved", "max_attempts" або "skipped"
    history = st.session_state["history"]
    task = st.session_state["tasks"][st.session_state["task_index"]]

    total_hints = 0
    for item in history:
        if item["hint_level"] > 0:
            total_hints += 1

    final_progress = 0
    if len(history) > 0:
        final_progress = history[-1]["progress"]

    database.add_task_result({
        "session_id": st.session_state["session_id"],
        "task_id": task["id"],
        "status": status,
        "total_attempts": len(history),
        "total_hints": total_hints,
        "final_progress": final_progress,
        "duration_seconds": time.time() - st.session_state["task_start_time"],
    })

    if status == "solved":
        st.session_state["student_message"] = "Правильно! Завдання виконано."
    elif status == "max_attempts":
        st.session_state["student_message"] = "Спроби для цього завдання закінчилися. Переходимо далі."
    else:
        st.session_state["student_message"] = "Завдання пропущено."

    st.session_state["task_index"] += 1
    start_new_task()

    # Якщо завдання закінчилися — завершуємо сесію
    if st.session_state["task_index"] >= len(st.session_state["tasks"]):
        database.finish_session(st.session_state["session_id"])


def check_answer(task, answer):
    # Перевіряє відповідь, обирає підказку і зберігає спробу.
    # Повертає True, якщо спробу збережено.
    experiment = st.session_state["experiment"]
    mode = st.session_state["mode"]
    history = st.session_state["history"]
    attempt_number = len(history) + 1
    response_time = time.time() - st.session_state["attempt_start_time"]
    llm_start = time.time()

    try:
        # 1. Мовна модель оцінює кожен критерій
        evaluation = evaluate_answer(task, answer)
        error_categories = evaluation["error_categories"]

        # 2. Обчислюємо прогрес і його динаміку
        progress = calculate_progress(evaluation["criteria"])

        if attempt_number == 1:
            progress_delta = None
            previous_errors = []
            previous_level = 0
        else:
            last = history[-1]
            progress_delta = calculate_progress_delta(progress, last["progress"])
            previous_errors = last["error_categories"]
            previous_level = last["hint_level"]

        # 3. Формалізований стан учня (однаковий для обох режимів)
        student_state = {
            "answer": answer,
            "attempts": attempt_number,
            "max_attempts": experiment["max_attempts"],
            "progress": progress,
            "progress_delta": progress_delta,
            "criteria": evaluation["criteria"],
            "error_categories": error_categories,
            "previous_errors": previous_errors,
            "repeated_error": is_repeated_error(error_categories, previous_errors),
            "previous_level": previous_level,
            "history": history,
        }

        # 4. Вибір допомоги
        if progress >= 100:
            decision = {"hint_type": "none", "hint_level": 0, "target_criterion": "",
                        "reason": "Відповідь правильна"}
            hint_text = ""
        elif attempt_number >= experiment["max_attempts"]:
            # Остання спроба — підказка вже не знадобиться
            decision = {"hint_type": "none", "hint_level": 0, "target_criterion": "",
                        "reason": "Спроби вичерпано"}
            hint_text = ""
        else:
            # ЄДИНА відмінність між експериментальними режимами
            if mode == "prompt":
                decision = select_hint_with_llm(student_state)
            elif mode == "adaptive":
                decision = select_hint_with_algorithm(student_state)

            # Текст підказки пише та сама функція в обох режимах
            hint_text = generate_hint(task, student_state, decision)

        llm_time = time.time() - llm_start

        # 5. Зберігаємо спробу в базу даних
        is_correct = 0
        if progress >= 100:
            is_correct = 1

        database.add_attempt({
            "session_id": st.session_state["session_id"],
            "task_id": task["id"],
            "attempt_number": attempt_number,
            "answer": answer,
            "criteria": evaluation["criteria"],
            "error_categories": error_categories,
            "progress": progress,
            "progress_delta": progress_delta,
            "repeated_error": int(student_state["repeated_error"]),
            "hint_type": decision["hint_type"],
            "hint_level": decision["hint_level"],
            "hint_text": hint_text,
            "decision_reason": decision["reason"],
            "is_correct": is_correct,
            "response_time_seconds": response_time,
            "llm_time_seconds": llm_time,
        })
    except Exception as error:
        # Технічна помилка: спробу НЕ зараховуємо, прогрес не змінюємо
        st.error("Не вдалося перевірити відповідь через технічну помилку. Спробуйте ще раз.")
        st.caption(str(error))
        return False

    history.append({
        "answer": answer,
        "progress": progress,
        "error_categories": error_categories,
        "hint_type": decision["hint_type"],
        "hint_level": decision["hint_level"],
        "hint_text": hint_text,
    })
    st.session_state["attempt_start_time"] = time.time()

    if is_correct == 1:
        finish_current_task("solved")
    elif attempt_number >= experiment["max_attempts"]:
        finish_current_task("max_attempts")

    return True


def show_start_screen():
    code = st.text_input("Код тестування", placeholder="Наприклад: ABC-8K42")

    if st.button("Розпочати тестування"):
        code = code.strip().upper()
        if code == "":
            st.warning("Введіть код тестування.")
            return

        try:
            error_text = start_session(code)
        except Exception as error:
            st.error("Помилка бази даних: " + str(error))
            return

        if error_text != "":
            st.error(error_text)
        else:
            st.rerun()


def show_task_screen():
    tasks = st.session_state["tasks"]
    index = st.session_state["task_index"]
    task = tasks[index]
    history = st.session_state["history"]
    max_attempts = st.session_state["experiment"]["max_attempts"]

    st.progress(index / len(tasks), text="Завдання " + str(index + 1) + " з " + str(len(tasks)))
    st.subheader("Предмет: " + task["subject"])
    st.markdown("**Завдання " + str(index + 1) + ". " + task["title"] + "**")
    st.write(task["question"])

    # Історія попередніх спроб і підказок
    number = 1
    for item in history:
        with st.container(border=True):
            st.write("Спроба " + str(number) + ": " + item["answer"])
            if item["hint_text"] != "":
                st.info("Підказка: " + item["hint_text"])
        number += 1

    st.caption("Залишилось спроб: " + str(max_attempts - len(history)))

    # Ключ залежить від номера спроби, тому поле очищується після кожної спроби
    answer = st.text_area("Ваша відповідь", key="answer_" + str(index) + "_" + str(len(history)))

    column1, column2 = st.columns(2)
    saved = False

    if column1.button("Перевірити відповідь"):
        if answer.strip() == "":
            st.warning("Відповідь порожня. Напишіть свою відповідь.")
        else:
            with st.spinner("Перевіряємо відповідь..."):
                saved = check_answer(task, answer.strip())

    if column2.button("Пропустити завдання"):
        finish_current_task("skipped")
        saved = True

    if saved:
        st.rerun()


def show_student_page():
    st.header("Кабінет учня")

    if "session_id" not in st.session_state:
        st.caption("Не вводьте своє ім'я чи інші особисті дані.")
        show_start_screen()
        return

    st.info("Ваш ідентифікатор учасника: **" + st.session_state["participant_code"] + "** — збережіть його для анкет.")

    if "student_message" in st.session_state:
        st.success(st.session_state.pop("student_message"))

    if st.session_state["task_index"] >= len(st.session_state["tasks"]):
        st.success("Тестування завершено. Дякуємо за участь!")
        if st.button("Почати нове тестування"):
            # Видаляємо дані поточної сесії
            for key in ["session_id", "participant_code", "experiment", "mode", "tasks",
                        "task_index", "history", "task_start_time", "attempt_start_time"]:
                del st.session_state[key]
            st.rerun()
        return

    show_task_screen()
