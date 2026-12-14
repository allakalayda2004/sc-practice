import csv
from pathlib import Path


def load_data(file_path: str | Path) -> list[dict[str, str]]:
    """Читает CSV и возвращает строки в виде словарей."""
    with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))
