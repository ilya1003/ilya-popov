"""Сервис связывает источник данных с выбранным правилом."""
from collections.abc import Callable
from model import Teacher, Lesson, WorkloadSummary


Rule = Callable[[tuple[Teacher, ...], tuple[Lesson, ...]], tuple[WorkloadSummary, ...]]


class WorkloadService:
    def __init__(self, source, rule: Rule):
        self._source = source
        self._rule = rule

    def execute(self) -> tuple[WorkloadSummary, ...]:
        teachers, lessons = self._source.load()
        return self._rule(teachers, lessons)
