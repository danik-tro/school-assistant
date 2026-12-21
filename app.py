# app.py
# Головний файл. Запуск: streamlit run app.py

import streamlit as st

import database
from researcher import show_researcher_page
from student import show_student_page
from teacher import show_teacher_page

st.set_page_config(page_title="Adaptive Learning Assistant")

# Створюємо таблиці бази даних (якщо їх ще немає)
try:
    database.create_tables()
except Exception as error:
    st.error("Не вдалося підключитися до бази даних!: " + str(error))
    st.stop()

st.title("Adaptive Learning Assistant")

# Перемикання кабінетів. Це НЕ авторизація, а лише вибір інтерфейсу.
page = st.sidebar.radio("Режим роботи", ["Кабінет учителя", "Кабінет учня", "Кабінет дослідника"])

if page == "Кабінет учителя":
    show_teacher_page()
elif page == "Кабінет учня":
    show_student_page()
else:
    show_researcher_page()
