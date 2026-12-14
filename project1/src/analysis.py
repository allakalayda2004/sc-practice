import csv
from pathlib import Path
import re
import sys
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

import matplotlib.pyplot as plt

from load_data import load_data

BASE_DIR = Path(__file__).resolve().parent

def get_source_path()->Path:
    return BASE_DIR / "..\\data\\source.csv"

def parse_number(value: str | None) -> float | None:
    """Преобразует число из CSV в float; пропускает пустые и некорректные значения."""
    if not value:
        return None

    cleaned = value.strip().replace(",", "").replace("$", "")
    if cleaned.lower() in {"", "nan", "none", "null"}:
        return None

    try:
        return float(cleaned)
    except ValueError:
        return None

def parse_year(value: str | None) -> int | None:
    """Возвращает год, если в поле указано корректное значение."""
    if not value:
        return None

    value = value.strip()
    if re.fullmatch(r"\d{4}", value):
        return int(value)

    return None


def get_genres(value: str | None) -> list[str]:
    """Разбирает жанры, разделённые запятыми и/или пробелами."""
    if not value:
        return []

    return [
        genre.strip().casefold()
        for genre in re.split(r"[,\s]+", value)
        if genre.strip()
    ]


def count_rows(rows: list[dict[str, str]]) -> int:
    return len(rows)


def sum_gross(rows: list[dict[str, str]]) -> float:
    values = [parse_number(row.get("Gross")) for row in rows]
    return sum(value for value in values if value is not None)


def average_gross(rows: list[dict[str, str]]) -> float | None:
    values = [
        value
        for row in rows
        if (value := parse_number(row.get("Gross"))) is not None
    ]

    if not values:
        return None

    return sum(values) / len(values)


def average_rating_by_genre(
    rows: list[dict[str, str]],
) -> dict[str, float]:
    ratings_by_genre: dict[str, list[float]] = defaultdict(list)

    for row in rows:
        rating = parse_number(row.get("IMDB_Rating"))
        if rating is None:
            continue

        for genre in set(get_genres(row.get("Genre"))):
            ratings_by_genre[genre].append(rating)

    return {
        genre: sum(ratings) / len(ratings)
        for genre, ratings in ratings_by_genre.items()
        if ratings
    }


def yearly_statistics(
    rows: list[dict[str, str]],
) -> dict[int, dict[str, float | int]]:
    """Считает количество фильмов и сумму Gross для каждого года."""
    statistics: dict[int, dict[str, float | int]] = defaultdict(
        lambda: {"films": 0, "gross": 0.0}
    )

    for row in rows:
        year = parse_year(row.get("Released_Year"))
        if year is None:
            continue

        statistics[year]["films"] += 1

        gross = parse_number(row.get("Gross"))
        if gross is not None:
            statistics[year]["gross"] += gross

    return dict(statistics)


def count_films_by_genre(
    rows: list[dict[str, str]],
    target_genre: str,
) -> int:
    target_genre = target_genre.casefold()

    return sum(
        target_genre in set(get_genres(row.get("Genre")))
        for row in rows
    )


def format_number(value: float) -> str:
    """Форматирует число с пробелами между разрядами."""
    return f"{value:,.0f}".replace(",", " ")


def format_millions(value: float) -> str:
    return f"{value / 1_000_000:.2f}".replace(".", ",")


def make_report(rows: list[dict[str, str]]) -> str:
    lines = [
        f"Строк прочитано из файла: {count_rows(rows)}",
        f"Общая сумма выручи: {format_millions(sum_gross(rows))} млн",
    ]

    genre_ratings = average_rating_by_genre(rows)
    if genre_ratings:
        best_genre = max(genre_ratings, key=genre_ratings.get)
        lines.append(
            "Жанр с самым высоким средним IMDB_Rating: "
            f"{best_genre.title()} ({genre_ratings[best_genre]:.2f})"
        )
    else:
        lines.append("Не удалось рассчитать рейтинг по жанрам.")

    lines.append("")
    lines.append("Количество фильмов и выручка по годам:")

    for year, values in sorted(yearly_statistics(rows).items()):
        lines.append(
            f"В {year} году выпущено фильмов: {values['films']}; "
            f"выручка от проката: {format_millions(values['gross'])} "
            f"млн."
        )

    drama_count = count_films_by_genre(rows, "Drama")
    action_count = count_films_by_genre(rows, "Action")
    lines.extend(
        [
            "",
            f"Фильмов жанра Drama: {drama_count}",
            f"Фильмов жанра Action: {action_count}",
            f"Разница: {abs(drama_count - action_count)}",
        ]
    )

    avg_gross = average_gross(rows)
    if avg_gross is None:
        lines.append("Средняя выручка от проката: нет данных.")
    else:
        lines.append(
            f"Средняя выручка от проката: "
            f"{format_number(avg_gross)}"
        )

    lines.append("NumPy:")

    df = pd.read_csv(get_source_path())
    # Выбираем столбец и чистим данные:
    gross = (
        df['Gross']
        .astype('string')
        .str.strip()
        .str.replace(r'[$,]', '', regex=True)
    )

    values = pd.to_numeric(gross, errors='coerce').dropna().to_numpy()

    lines.append(
        f"Сколько в масссиве значений: "
        f"{df['Gross'].shape}"
    )

    lines.append(
        f"Среднее и максимум: "
        f"{values.mean():.2f}, {values.max():.2f}"
    )

    # Фильтрация значений выше среднего
    above_average = values[values > values.mean()]
    lines.append(
        f"Сколько значений выше среднего: "
        f"{len(above_average)}"
    )

    # --- Часть 2: Таблица из двух столбцов ---
    # Мы создаем массив из списков этих столбцов и транспонируем его (.T),
    # чтобы получить структуру (строки, столбцы)
    table = np.array([df['Released_Year'], df['Gross']]).T

    lines.append(
        f"Таблица из двух столбцов: "
        f"{table.shape}"
    )
    lines.append(
        f""
        f"{table[:3, :2]}"
    )

    return "\n".join(lines)

def create_charts():
    df = pd.read_csv(get_source_path())
    plot_df = df.copy()

    plot_df['Gross'] = pd.to_numeric(
        df['Gross']
            .astype('string')
            .str.strip()
            .str.replace(r'[$,]', '', regex=True), errors='coerce'
    ).fillna(0)

    plot_df = (
        plot_df
        .dropna(subset=['Released_Year'])
        .sort_values('Released_Year')
    )
    fig, ax = plt.subplots()

    #1. Линейный график (линия)
    ax.plot(plot_df['Released_Year'], plot_df['Gross'])
    ax.set_title("Динамика выручки по годам")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Значение")
    fig.savefig("charts/line_chart.png", dpi=160, bbox_inches="tight")
    plt.close()

    #2. Столбчатая диаграмма
    fig, ax = plt.subplots()
    ax.bar(plot_df['Released_Year'], plot_df['Gross'])
    ax.set_title("Динамика выручки по годам")
    ax.set_xlabel("Дата")
    ax.set_ylabel("Значение")
    ax.set_ylim(bottom=0) # Гарантирует, что ось начинается с нуля
    fig.savefig("charts/bar_chart.png", dpi=160, bbox_inches="tight")
    plt.close()

    #3. Гистограмма
    fig, ax = plt.subplots()
    ax.hist(plot_df['Gross'], bins=20)
    ax.set_title("Распределение значений")
    ax.set_xlabel("Значение")
    ax.set_ylabel("Частота")
    fig.savefig("charts/histogram.png", dpi=160, bbox_inches="tight")
    plt.close()

    #4. Точечная диаграмма (scatter)
    fig, ax = plt.subplots()
    ax.scatter(plot_df['Released_Year'], plot_df['Gross'])
    ax.set_title("Корреляция между годом и выручкой")
    ax.set_xlabel("годом")
    ax.set_ylabel("выручкой")
    fig.savefig("charts/scatter_plot.png", dpi=160, bbox_inches="tight")
    plt.close()


def main() -> None:
    csv_path = get_source_path()

    rows = load_data(csv_path)
    report = make_report(rows)

    print(report)

    results_dir = BASE_DIR / "..\\results"
    results_dir.mkdir(parents=True, exist_ok=True)

    answers_path = results_dir / "answers.txt"
    answers_path.write_text(report + "\n", encoding="utf-8")

    print(f"\nРезультаты записаны в: {answers_path}")

    create_charts()

main()
