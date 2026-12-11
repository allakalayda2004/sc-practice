import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path

# Создаем папку для графиков
charts = Path("charts")
charts.mkdir(exist_ok=True)

# Задание 1
days = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
visitors = [42, 55, 61, 58, 76, 33, 18]

plt.figure()
plt.plot(days, visitors, marker='o')
plt.title("Посещения библиотеки")
plt.xlabel("Дни недели")
plt.ylabel("Посетители, чел.")
plt.savefig("charts/01_library.png")
plt.close()

# Задание 2
courses = ["Python", "Английский", "Дизайн", "Робототехника"]
students = [34, 21, 17, 28]

fig, ax = plt.subplots()
bars = ax.bar(courses, students)
ax.bar_label(bars)
plt.title("Запись на факультативы")
plt.xlabel("Факультативы")
plt.ylabel("Студенты, чел.")
plt.ylim(0, 40)
plt.savefig("charts/02_courses.png")
plt.close()

# Задание 3
travel_minutes = np.array([
    8, 10, 12, 14, 15, 15, 16, 17, 18,
    18, 19, 20, 20, 21, 22, 23, 24, 25, 26,
    28, 30, 32, 35, 37, 40, 42, 45, 48, 52
])

plt.figure()
plt.hist(travel_minutes, bins=10, edgecolor='black')
plt.title("Время на дорогу до университета")
plt.xlabel("Время, мин")
plt.ylabel("Число студентов")
plt.grid(axis='y')
plt.savefig("charts/03_travel_time.png")
plt.close()

# Задание 4
study_hours = [1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6]
test_score = [42, 47, 51, 56, 58, 64, 67, 71, 74, 81]

plt.figure()
plt.scatter(study_hours, test_score, s=70, alpha=0.7)
plt.title("Подготовка и результат теста")
plt.xlabel("Подготовка, часы")
plt.ylabel("Баллы")
plt.savefig("charts/04_study_score.png")
plt.close()

# Задание 5
fig, axes = plt.subplots(1, 2, figsize=(12, 4))
fig.suptitle("Данные студенческого кампуса")

axes[0].plot(days, visitors, marker='o')
axes[0].set_title("Посещения библиотеки")

axes[1].bar(courses, students)
axes[1].set_title("Запись на факультативы")

plt.savefig("charts/05_two_panels.png")
plt.close()
