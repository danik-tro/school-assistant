# seed_demo.py
# Заповнює базу даних ТЕСТОВИМИ (демонстраційними) даними, щоб одразу спробувати програму.
# Запуск: uv run python seed_demo.py
#
# Що буде створено:
#   1. Демонстраційні завдання з різних предметів (уже затверджені).
#   2. Тестування з кодом DEMO-PLAY — порожнє, щоб самому пройти його в кабінеті учня.
#   3. Тестування з кодом DEMO-DATA — із ЗГЕНЕРОВАНИМИ результатами 20 «учнів»,
#      щоб подивитися діаграми в кабінеті дослідника.
#
# УВАГА: результати в DEMO-DATA вигадані програмою, це НЕ справжні дані експерименту.
# Усі такі записи позначені «[ДЕМО]».

import random

import database
from algorithm import (
    ALGORITHM_VERSION,
    calculate_progress,
    calculate_progress_delta,
    is_repeated_error,
    select_hint_with_algorithm,
)
from demo_tasks import DEMO_TASKS

DEMO_MARK = "[ДЕМО]"
NUMBER_OF_STUDENTS = 20
MAX_ATTEMPTS = 3


def add_demo_experiment(code, title, mode, status, task_ids):
    return database.add_experiment({
        "code": code,
        "title": title,
        "description": DEMO_MARK + " Створено скриптом seed_demo.py",
        "subject": "Різні предмети",
        "grade": "8",
        "mode": mode,
        "max_attempts": MAX_ATTEMPTS,
        "status": status,
        "model_name": "demo",
        "algorithm_version": ALGORITHM_VERSION,
    }, task_ids)


def make_criteria(scores, task):
    # Список оцінок критеріїв у такому самому вигляді, як від мовної моделі
    criteria = []
    number = 0
    for criterion in task["criteria"]:
        criteria.append({"id": criterion["id"], "score": scores[number], "reason": DEMO_MARK})
        number += 1
    return criteria


def make_errors(task, progress):
    # Якщо відповідь неповна — обираємо випадкову типову помилку завдання
    if progress >= 100:
        return []
    error = random.choice(task["typical_errors"])
    return [error["category"]]


def simulate_task(session_id, task, mode):
    # Імітуємо, як «учень» розв'язує одне завдання
    scores = []
    for criterion in task["criteria"]:
        scores.append(random.choice([0, 0.5, 0.5, 1]))

    history = []
    status = "max_attempts"
    total_hints = 0
    total_time = 0

    for attempt_number in range(1, MAX_ATTEMPTS + 1):
        criteria = make_criteria(scores, task)
        progress = calculate_progress(criteria)
        errors = make_errors(task, progress)

        if attempt_number == 1:
            progress_delta = None
            previous_errors = []
            previous_level = 0
        else:
            progress_delta = calculate_progress_delta(progress, history[-1]["progress"])
            previous_errors = history[-1]["errors"]
            previous_level = history[-1]["hint_level"]

        repeated = is_repeated_error(errors, previous_errors)

        if progress >= 100 or attempt_number == MAX_ATTEMPTS:
            decision = {"hint_type": "none", "hint_level": 0, "target_criterion": "", "reason": DEMO_MARK}
        elif mode == "adaptive":
            decision = select_hint_with_algorithm({
                "progress": progress,
                "progress_delta": progress_delta,
                "attempts": attempt_number,
                "repeated_error": repeated,
                "previous_level": previous_level,
                "error_categories": errors,
                "criteria": criteria,
            })
        else:
            # Для демо «рішення мовної моделі» просто випадкове
            decision = {"hint_type": "clarification", "hint_level": random.randint(1, 4),
                        "target_criterion": criteria[0]["id"], "reason": DEMO_MARK + " імітація LLM"}

        hint_text = ""
        if decision["hint_level"] > 0:
            total_hints += 1
            hint_text = DEMO_MARK + " Підказка типу " + decision["hint_type"] + ", рівень L" + str(decision["hint_level"])

        response_time = random.randint(20, 120)
        total_time += response_time

        is_correct = 0
        if progress >= 100:
            is_correct = 1

        database.add_attempt({
            "session_id": session_id,
            "task_id": task["id"],
            "attempt_number": attempt_number,
            "answer": DEMO_MARK + " відповідь учня, спроба " + str(attempt_number),
            "criteria": criteria,
            "error_categories": errors,
            "progress": progress,
            "progress_delta": progress_delta,
            "repeated_error": int(repeated),
            "hint_type": decision["hint_type"],
            "hint_level": decision["hint_level"],
            "hint_text": hint_text,
            "decision_reason": decision["reason"],
            "is_correct": is_correct,
            "response_time_seconds": response_time,
            "llm_time_seconds": round(random.uniform(1, 4), 2),
        })
        history.append({"progress": progress, "errors": errors, "hint_level": decision["hint_level"]})

        if is_correct == 1:
            status = "solved"
            break

        # Після підказки кожен невиконаний критерій може покращитися
        chance = 0.3 + 0.1 * decision["hint_level"]
        for number in range(len(scores)):
            if scores[number] < 1 and random.random() < chance:
                scores[number] += 0.5

    database.add_task_result({
        "session_id": session_id,
        "task_id": task["id"],
        "status": status,
        "total_attempts": len(history),
        "total_hints": total_hints,
        "final_progress": history[-1]["progress"],
        "duration_seconds": total_time,
    })


def main():
    database.create_tables()

    if database.get_experiment_by_code("DEMO-PLAY") is not None:
        print("Тестові дані вже є в базі. Щоб створити їх заново, видаліть файл adaptive_learning.db")
        return

    # Однакові «випадкові» дані при кожному запуску
    random.seed(42)

    # 1. Завдання
    task_ids = []
    for task in DEMO_TASKS:
        task_ids.append(database.add_task(task))

    # 2. Тестування, яке можна пройти самому
    add_demo_experiment("DEMO-PLAY", DEMO_MARK + " Спробуйте самі", "random", "active", task_ids)

    # 3. Тестування зі згенерованими результатами
    experiment_id = add_demo_experiment("DEMO-DATA", DEMO_MARK + " Згенеровані результати", "random", "closed", task_ids)
    tasks = database.get_experiment_tasks(experiment_id)

    for number in range(1, NUMBER_OF_STUDENTS + 1):
        # Режими по черзі, щоб групи були однакові
        if number % 2 == 0:
            mode = "prompt"
        else:
            mode = "adaptive"

        participant_code = "DEMO-P" + str(number).zfill(2)
        session_id = database.add_session(participant_code, experiment_id, mode)

        for task in tasks:
            simulate_task(session_id, task, mode)

        database.finish_session(session_id)

    print("Готово! Створено:")
    print("  - завдань:", len(task_ids))
    print("  - тестування DEMO-PLAY (введіть цей код у кабінеті учня)")
    print("  - тестування DEMO-DATA з результатами", NUMBER_OF_STUDENTS, "демо-учнів (кабінет дослідника)")


main()
