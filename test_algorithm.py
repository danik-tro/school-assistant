# test_algorithm.py
# Прості перевірки авторського алгоритму. Запуск: python test_algorithm.py
# Мовна модель тут не потрібна.

from algorithm import (
    calculate_progress,
    calculate_progress_delta,
    is_repeated_error,
    select_hint_level,
    select_hint_type,
    select_hint_with_algorithm,
    select_main_error,
    select_target_criterion,
)
from llm import check_evaluation

# --- Прогрес ---
assert calculate_progress([]) == 0
assert calculate_progress([{"score": 1}, {"score": 1}]) == 100
assert calculate_progress([{"score": 1}, {"score": 0.5}, {"score": 0}, {"score": 0.5}]) == 50
assert calculate_progress_delta(75, 50) == 25
assert calculate_progress_delta(50, 75) == -25

# --- Учень одразу виконав завдання правильно ---
assert select_hint_level(100, 0, 1, False, 0) == 0

# --- Учень виконав частину критеріїв (перша спроба) ---
assert select_hint_level(80, 0, 1, False, 0) == 1
assert select_hint_level(60, 0, 1, False, 0) == 2
assert select_hint_level(20, 0, 1, False, 0) == 3

# --- Поступовий прогрес: допомоги стає менше ---
assert select_hint_level(60, 30, 2, False, 3) == 2
assert select_hint_level(80, 20, 3, False, 1) == 1  # не нижче L1

# --- Повторна помилка: допомоги стає більше ---
assert select_hint_level(50, 0, 2, True, 2) == 3

# --- Нова помилка без змін прогресу: рівень той самий ---
assert select_hint_level(50, 0, 2, False, 2) == 2

# --- Прогрес погіршився ---
assert select_hint_level(30, -20, 2, False, 2) == 3

# --- Досягнуто максимального рівня допомоги ---
assert select_hint_level(0, 0, 5, True, 4) == 4

# --- Тип підказки ---
assert select_hint_type("E3") == "methodical"
assert select_hint_type("E8") == "completion"
assert select_hint_type("E9") == "clarification"

# --- Основна помилка та повтор ---
assert select_main_error(["E6", "E1"]) == "E1"
assert select_main_error([]) == "E9"
assert is_repeated_error(["E3"], ["E3", "E6"]) is True
assert is_repeated_error(["E4"], ["E3"]) is False
assert is_repeated_error([], ["E3"]) is False

# --- Критерій для підказки ---
assert select_target_criterion([
    {"id": "C1", "score": 1},
    {"id": "C2", "score": 0.5},
    {"id": "C3", "score": 0},
]) == "C3"

# --- Повне рішення алгоритму ---
decision = select_hint_with_algorithm({
    "progress": 50,
    "progress_delta": 0,
    "attempts": 2,
    "repeated_error": True,
    "previous_level": 2,
    "error_categories": ["E3"],
    "criteria": [{"id": "C1", "score": 1}, {"id": "C2", "score": 0}],
})
assert decision["hint_level"] == 3
assert decision["hint_type"] == "methodical"
assert decision["target_criterion"] == "C2"

# --- Мовна модель повернула некоректні дані ---
task_criteria = [{"id": "C1"}, {"id": "C2"}]

# Не вистачає критерію C2
try:
    check_evaluation({"criteria": [{"id": "C1", "score": 1}]}, task_criteria)
    assert False, "Мала бути помилка"
except Exception as error:
    assert "C2" in str(error)

# Недопустима оцінка 0.7
try:
    check_evaluation({"criteria": [{"id": "C1", "score": 0.7}, {"id": "C2", "score": 1}]}, task_criteria)
    assert False, "Мала бути помилка"
except Exception as error:
    assert "0.7" in str(error)

# Коректні дані + невідома категорія помилки відкидається
result = check_evaluation(
    {"criteria": [{"id": "C1", "score": "0.5"}, {"id": "C2", "score": 1}], "error_categories": ["E8", "X1"]},
    task_criteria,
)
assert result["criteria"][0]["score"] == 0.5
assert result["error_categories"] == ["E8"]

print("Усі перевірки пройдено!")
