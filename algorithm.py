# algorithm.py
# Авторський алгоритм адаптивного вибору навчальних підказок.
# Тут немає мовної моделі: лише прості правила з if/elif/else.
# Ці правила можна змінювати й досліджувати, як вони впливають на результат.

# Версія алгоритму. Змінюйте її, коли змінюєте правила,
# щоб у результатах дослідження було видно, яка версія працювала.
ALGORITHM_VERSION = "1.0"

# Універсальна класифікація помилок (не залежить від предмета)
ERROR_CATEGORIES = {
    "E1": "концептуальна помилка",
    "E2": "фактологічна помилка",
    "E3": "методична помилка",
    "E4": "логічна помилка",
    "E5": "процедурна помилка",
    "E6": "обчислювальна помилка",
    "E7": "інтерпретаційна помилка",
    "E8": "неповнота відповіді",
    "E9": "невизначена помилка",
}

# Рівні навчальної допомоги
HINT_LEVELS = {
    0: "L0 — допомога не потрібна",
    1: "L1 — мінімальна концептуальна підказка",
    2: "L2 — методична підказка",
    3: "L3 — алгоритмічна підказка",
    4: "L4 — демонстрація окремого кроку без розкриття повного розв'язку",
}

# Усі можливі типи підказок
HINT_TYPES = [
    "conceptual",
    "factual",
    "methodical",
    "logical",
    "procedural",
    "calculation",
    "interpretation",
    "completion",
    "clarification",
]


def calculate_progress(criteria):
    # Прогрес — це середня оцінка критеріїв у відсотках (від 0 до 100).
    # Усі критерії мають однакову вагу.
    total = 0

    for criterion in criteria:
        total += criterion["score"]

    if len(criteria) == 0:
        return 0

    return total / len(criteria) * 100


def calculate_progress_delta(current_progress, previous_progress):
    # Динаміка прогресу:
    #   більше 0  — учень наблизився до правильної відповіді
    #   0         — без змін
    #   менше 0   — результат погіршився
    # Для першої спроби динаміки немає (у програмі це значення None).
    return current_progress - previous_progress


def select_main_error(error_categories):
    # Правило вибору основної помилки, якщо їх декілька:
    # обираємо помилку з найменшим номером (E1 важливіша за E2 і т. д.),
    # бо концептуальні помилки треба виправляти раніше за обчислювальні.
    for category in ERROR_CATEGORIES:
        if category in error_categories:
            return category

    # Якщо модель не назвала жодної помилки — помилка невизначена
    return "E9"


def is_repeated_error(error_categories, previous_error_categories):
    # Помилка повторюється, якщо основна помилка цієї спроби
    # була і в попередній спробі.
    if len(error_categories) == 0:
        return False

    main_error = select_main_error(error_categories)

    if main_error in previous_error_categories:
        return True

    return False


def select_hint_level(progress, progress_delta, attempts, repeated_error, previous_level):
    # Головне правило алгоритму: обираємо рівень допомоги (0–4).
    # attempts — номер поточної спроби (1, 2, 3 ...)

    # Відповідь повністю правильна — допомога не потрібна
    if progress >= 100:
        return 0

    # Перша спроба: чим менший прогрес, тим детальніша підказка
    if attempts == 1:
        if progress >= 75:
            return 1

        if progress >= 50:
            return 2

        return 3

    # Учень покращив результат — даємо трохи менше допомоги
    if progress_delta > 0:
        return max(1, previous_level - 1)

    # Учень повторює ту саму помилку — даємо більше допомоги
    if repeated_error:
        return min(4, previous_level + 1)

    # Результат погіршився — даємо більше допомоги
    if progress_delta < 0:
        return min(4, previous_level + 1)

    # Нічого не змінилося — залишаємо той самий рівень
    return max(1, previous_level)


def select_hint_type(error_category):
    # Тип підказки залежить від категорії основної помилки.
    # Тип — це напрям допомоги, а рівень — наскільки детальна підказка.
    if error_category == "E1":
        return "conceptual"

    elif error_category == "E2":
        return "factual"

    elif error_category == "E3":
        return "methodical"

    elif error_category == "E4":
        return "logical"

    elif error_category == "E5":
        return "procedural"

    elif error_category == "E6":
        return "calculation"

    elif error_category == "E7":
        return "interpretation"

    elif error_category == "E8":
        return "completion"

    else:
        return "clarification"


def select_target_criterion(criteria):
    # Обираємо критерій з найменшою оцінкою.
    # Якщо таких декілька — беремо перший.
    target = ""
    lowest_score = 2

    for criterion in criteria:
        if criterion["score"] < lowest_score:
            lowest_score = criterion["score"]
            target = criterion["id"]

    return target


def select_hint_with_algorithm(student_state):
    # Формуємо остаточне рішення авторського алгоритму.
    # Алгоритм НЕ пише текст підказки — це робить мовна модель.
    progress = student_state["progress"]
    progress_delta = student_state["progress_delta"]
    attempts = student_state["attempts"]
    repeated_error = student_state["repeated_error"]
    previous_level = student_state["previous_level"]

    # Для першої спроби динаміки немає, вважаємо її нульовою
    if progress_delta is None:
        progress_delta = 0

    main_error = select_main_error(student_state["error_categories"])

    hint_level = select_hint_level(progress, progress_delta, attempts, repeated_error, previous_level)
    hint_type = select_hint_type(main_error)
    target_criterion = select_target_criterion(student_state["criteria"])

    reason = (
        "progress=" + str(round(progress)) +
        ", delta=" + str(round(progress_delta)) +
        ", attempt=" + str(attempts) +
        ", main_error=" + main_error +
        ", repeated_error=" + str(repeated_error) +
        ", previous_level=" + str(previous_level)
    )

    decision = {
        "hint_type": hint_type,
        "hint_level": hint_level,
        "target_criterion": target_criterion,
        "reason": reason,
    }
    return decision
