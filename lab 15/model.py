"""Предметные модели подсистемы учета нагрузки преподавателей."""
from dataclasses import dataclass
from decimal import Decimal
from enum import Enum


class NormType(str, Enum):
    STANDARD = "standard"
    REDUCED = "reduced"


@dataclass(frozen=True)
class Teacher:
    teacher_id: int
    name: str
    norm_type: NormType

    def __post_init__(self) -> None:
        if type(self.teacher_id) is not int or self.teacher_id <= 0:
            raise ValueError("ID преподавателя должен быть положительным целым числом")
        if not self.name.strip():
            raise ValueError("Имя преподавателя не может быть пустым")
        if not isinstance(self.norm_type, NormType):
            raise ValueError("Неизвестный тип нормы нагрузки")


@dataclass(frozen=True)
class Lesson:
    lesson_id: int
    teacher_id: int
    duration_minutes: int
    work_type: str

    def __post_init__(self) -> None:
        if type(self.lesson_id) is not int or self.lesson_id <= 0:
            raise ValueError("ID занятия должен быть положительным целым числом")
        if type(self.teacher_id) is not int or self.teacher_id <= 0:
            raise ValueError("ID преподавателя должен быть положительным целым числом")
        if type(self.duration_minutes) is not int or self.duration_minutes <= 0:
            raise ValueError("Длительность должна быть положительным числом минут")
        if not self.work_type.strip():
            raise ValueError("Тип работы не может быть пустым")


@dataclass(frozen=True)
class WorkloadSummary:
    teacher_id: int
    teacher_name: str
    norm_type: NormType
    total_minutes: int
    limit_minutes: int
    breakdown_minutes: tuple[tuple[str, int], ...]

    @property
    def total_hours(self) -> Decimal:
        return Decimal(self.total_minutes) / Decimal(60)

    @property
    def limit_hours(self) -> Decimal:
        return Decimal(self.limit_minutes) / Decimal(60)

    @property
    def exceeded_minutes(self) -> int:
        return max(0, self.total_minutes - self.limit_minutes)

    @property
    def exceeded_hours(self) -> Decimal:
        return Decimal(self.exceeded_minutes) / Decimal(60)

    @property
    def is_overloaded(self) -> bool:
        return self.total_minutes > self.limit_minutes
