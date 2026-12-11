"""Чистые реализации правила расчета учебной нагрузки."""
from collections import defaultdict
from model import Teacher, Lesson, WorkloadSummary, NormType

# Учебная политика проекта: недельная норма в часах.
# Это демонстрационные значения, а не утверждение о нормативе конкретного вуза.
NORMS_HOURS = {
    NormType.STANDARD: 18,
    NormType.REDUCED: 12,
}


def _validate(teachers: tuple[Teacher, ...], lessons: tuple[Lesson, ...]) -> None:
    teacher_ids = [teacher.teacher_id for teacher in teachers]
    if len(teacher_ids) != len(set(teacher_ids)):
        raise ValueError("Обнаружены повторяющиеся ID преподавателей")
    lesson_ids = [lesson.lesson_id for lesson in lessons]
    if len(lesson_ids) != len(set(lesson_ids)):
        raise ValueError("Обнаружены повторяющиеся ID занятий")
    known_ids = set(teacher_ids)
    if any(lesson.teacher_id not in known_ids for lesson in lessons):
        raise ValueError("Занятие ссылается на неизвестного преподавателя")


def imperative(teachers: tuple[Teacher, ...],
               lessons: tuple[Lesson, ...]) -> tuple[WorkloadSummary, ...]:
    """Расчет с явными циклами и накоплением."""
    _validate(teachers, lessons)
    totals: dict[int, int] = {teacher.teacher_id: 0 for teacher in teachers}
    details: dict[int, dict[str, int]] = {teacher.teacher_id: {} for teacher in teachers}

    for lesson in lessons:
        totals[lesson.teacher_id] += lesson.duration_minutes
        by_type = details[lesson.teacher_id]
        by_type[lesson.work_type] = by_type.get(lesson.work_type, 0) + lesson.duration_minutes

    result = []
    for teacher in teachers:
        limit = NORMS_HOURS[teacher.norm_type] * 60
        breakdown = tuple(sorted(details[teacher.teacher_id].items()))
        result.append(WorkloadSummary(
            teacher.teacher_id, teacher.name, teacher.norm_type,
            totals[teacher.teacher_id], limit, breakdown
        ))
    return tuple(sorted(result, key=lambda item: (-item.total_minutes, item.teacher_id)))


def functional(teachers: tuple[Teacher, ...],
               lessons: tuple[Lesson, ...]) -> tuple[WorkloadSummary, ...]:
    """Эквивалентный расчет через группировки, генераторы и sorted."""
    _validate(teachers, lessons)
    result = []
    for teacher in teachers:
        own_lessons = tuple(item for item in lessons if item.teacher_id == teacher.teacher_id)
        total = sum(item.duration_minutes for item in own_lessons)
        kinds = sorted({
            item.work_type for item in own_lessons
        })
        breakdown = tuple(
            (kind, sum(item.duration_minutes for item in own_lessons if item.work_type == kind))
            for kind in kinds
        )
        result.append(WorkloadSummary(
            teacher.teacher_id, teacher.name, teacher.norm_type,
            total, NORMS_HOURS[teacher.norm_type] * 60, breakdown
        ))
    return tuple(sorted(result, key=lambda item: (-item.total_minutes, item.teacher_id)))
