# demo_tasks.py
# Демонстраційні навчальні завдання з різних предметів.
# Їх можна додати кнопкою в кабінеті вчителя.

import database

DEMO_TASKS = [
    {
        "title": "Швидкість велосипедиста",
        "subject": "Фізика",
        "grade": "8",
        "topic": "Рівномірний рух",
        "difficulty": "легка",
        "question": "Велосипедист проїхав 36 км за 2 години. Яка його середня швидкість у м/с?",
        "reference_answer": "v = s / t = 36 км / 2 год = 18 км/год = 18 * 1000 / 3600 = 5 м/с",
        "teacher_notes": "Важливо, щоб учень переводив одиниці вимірювання.",
        "criteria": [
            {"id": "C1", "description": "Записано формулу швидкості", "expected": "v = s / t"},
            {"id": "C2", "description": "Правильно обчислено швидкість у км/год", "expected": "18 км/год"},
            {"id": "C3", "description": "Правильно переведено у м/с", "expected": "5 м/с"},
        ],
        "typical_errors": [
            {"category": "E1", "description": "Плутає швидкість, шлях і час"},
            {"category": "E5", "description": "Не переводить одиниці вимірювання"},
            {"category": "E6", "description": "Помилка в обчисленнях"},
        ],
        "alternative_answers": ["5 м/с"],
        "hint_guidelines": ["Нагадати формулу швидкості", "Нагадати, скільки метрів у кілометрі та секунд у годині"],
        "answer_restrictions": ["Не називати число 5 м/с"],
        "status": "approved",
    },
    {
        "title": "Рівняння з однією змінною",
        "subject": "Математика",
        "grade": "7",
        "topic": "Лінійні рівняння",
        "difficulty": "легка",
        "question": "Розв'яжіть рівняння: 3x + 7 = 22",
        "reference_answer": "3x = 22 - 7; 3x = 15; x = 5",
        "teacher_notes": "",
        "criteria": [
            {"id": "C1", "description": "Перенесено число в праву частину", "expected": "3x = 15"},
            {"id": "C2", "description": "Правильно знайдено x", "expected": "x = 5"},
            {"id": "C3", "description": "Показано хід розв'язання", "expected": "Записано проміжні кроки"},
        ],
        "typical_errors": [
            {"category": "E5", "description": "Не змінює знак при перенесенні"},
            {"category": "E6", "description": "Помилка в діленні"},
            {"category": "E8", "description": "Записано лише відповідь без розв'язання"},
        ],
        "alternative_answers": [],
        "hint_guidelines": ["Нагадати правило перенесення доданків"],
        "answer_restrictions": ["Не називати значення x"],
        "status": "approved",
    },
    {
        "title": "Хрещення Київської Русі",
        "subject": "Історія України",
        "grade": "8",
        "topic": "Київська держава",
        "difficulty": "середня",
        "question": "У якому році відбулося хрещення Київської Русі, хто був ініціатором і яке значення воно мало?",
        "reference_answer": "У 988 році за князя Володимира Великого. Значення: зміцнення держави, розвиток писемності, культури, зв'язки з Візантією.",
        "teacher_notes": "Достатньо назвати два наслідки.",
        "criteria": [
            {"id": "C1", "description": "Названо правильний рік", "expected": "988"},
            {"id": "C2", "description": "Названо князя", "expected": "Володимир Великий"},
            {"id": "C3", "description": "Пояснено значення (хоча б два наслідки)", "expected": "Культура, писемність, зміцнення держави"},
        ],
        "typical_errors": [
            {"category": "E2", "description": "Неправильна дата або ім'я князя"},
            {"category": "E8", "description": "Не пояснено значення"},
        ],
        "alternative_answers": ["Князь Володимир Святославич"],
        "hint_guidelines": ["Нагадати про період правління князя", "Запитати, що змінилося в культурі"],
        "answer_restrictions": ["Не називати рік 988 і ім'я князя"],
        "status": "approved",
    },
    {
        "title": "Фотосинтез",
        "subject": "Біологія",
        "grade": "7",
        "topic": "Живлення рослин",
        "difficulty": "середня",
        "question": "Що потрібно рослині для фотосинтезу і що утворюється в результаті?",
        "reference_answer": "Потрібні світло, вуглекислий газ і вода (та хлорофіл). Утворюються органічні речовини (глюкоза) і кисень.",
        "teacher_notes": "",
        "criteria": [
            {"id": "C1", "description": "Названо необхідні умови", "expected": "Світло, вуглекислий газ, вода"},
            {"id": "C2", "description": "Названо продукти фотосинтезу", "expected": "Глюкоза (органічні речовини) і кисень"},
            {"id": "C3", "description": "Згадано роль хлорофілу або хлоропластів", "expected": "Хлорофіл"},
        ],
        "typical_errors": [
            {"category": "E1", "description": "Плутає фотосинтез із диханням"},
            {"category": "E2", "description": "Плутає кисень і вуглекислий газ"},
        ],
        "alternative_answers": [],
        "hint_guidelines": ["Запитати, який газ рослина поглинає вдень"],
        "answer_restrictions": ["Не перелічувати всі умови одразу"],
        "status": "approved",
    },
]


def add_demo_tasks():
    for task in DEMO_TASKS:
        database.add_task(task)
