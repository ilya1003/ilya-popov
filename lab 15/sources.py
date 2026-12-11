"""Источники данных: память и CSV."""
import csv
from pathlib import Path
from model import Teacher, Lesson, NormType


class MemorySource:
    def __init__(self, teachers: tuple[Teacher, ...], lessons: tuple[Lesson, ...]):
        self._teachers = tuple(teachers)
        self._lessons = tuple(lessons)

    def load(self) -> tuple[tuple[Teacher, ...], tuple[Lesson, ...]]:
        return self._teachers, self._lessons


class CsvSource:
    def __init__(self, teachers_path: str | Path, lessons_path: str | Path):
        self._teachers_path = Path(teachers_path)
        self._lessons_path = Path(lessons_path)

    def load(self) -> tuple[tuple[Teacher, ...], tuple[Lesson, ...]]:
        try:
            with self._teachers_path.open("r", encoding="utf-8", newline="") as file:
                teachers = tuple(
                    Teacher(int(row["teacher_id"]), row["name"], NormType(row["norm_type"]))
                    for row in csv.DictReader(file)
                )
            with self._lessons_path.open("r", encoding="utf-8", newline="") as file:
                lessons = tuple(
                    Lesson(int(row["lesson_id"]), int(row["teacher_id"]),
                           int(row["duration_minutes"]), row["work_type"])
                    for row in csv.DictReader(file)
                )
        except (KeyError, TypeError, ValueError, OSError) as exc:
            raise ValueError(f"Ошибка чтения CSV: {exc}") from exc
        return teachers, lessons
