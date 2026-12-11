"""Лабораторная работа 14. Вариант 15: Запись в спортивные секции."""

from __future__ import annotations

import csv
import io
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class SportSection:
    """Модель спортивной секции с инвариантами."""

    section_id: int
    title: str
    min_age: int
    max_age: int
    quota: int

    def __post_init__(self) -> None:
        if type(self.section_id) is not int or self.section_id <= 0:
            raise ValueError("ID секции должен быть положительным целым числом.")
        if not isinstance(self.title, str) or not self.title.strip():
            raise ValueError("Название секции не может быть пустым.")
        if type(self.min_age) is not int or self.min_age < 5 or self.min_age > 100:
            raise ValueError("Минимальный возраст должен быть целым числом в диапазоне 5..100.")
        if type(self.max_age) is not int or self.max_age < 5 or self.max_age > 100:
            raise ValueError("Максимальный возраст должен быть целым числом в диапазоне 5..100.")
        if self.min_age > self.max_age:
            raise ValueError("Минимальный возраст не может превышать максимальный.")
        if type(self.quota) is not int or self.quota < 0:
            raise ValueError("Квота секции должна быть целым неотрицательным числом.")


@dataclass(frozen=True)
class EnrollmentRequest:
    """Модель заявки участника в спортивную секцию."""

    request_id: int
    applicant_name: str
    age: int
    section_id: int
    priority_score: int = 0

    def __post_init__(self) -> None:
        if type(self.request_id) is not int or self.request_id <= 0:
            raise ValueError("ID заявки должен быть положительным целым числом.")
        if not isinstance(self.applicant_name, str) or not self.applicant_name.strip():
            raise ValueError("Имя участника не может быть пустым.")
        if type(self.age) is not int or self.age < 0 or self.age > 120:
            raise ValueError("Возраст участника должен быть целым числом в диапазоне 0..120.")
        if type(self.section_id) is not int or self.section_id <= 0:
            raise ValueError("ID секции в заявке должен быть положительным целым числом.")
        if type(self.priority_score) is not int or self.priority_score < 0:
            raise ValueError("Балл приоритета должен быть целым неотрицательным числом.")


@dataclass(frozen=True)
class EnrollmentDecision:
    """Результат рассмотрения одной заявки."""

    request_id: int
    applicant_name: str
    section_id: int
    status: str  # "ACCEPTED" | "REJECTED"
    reason: str


@dataclass(frozen=True)
class EnrollmentReport:
    """Итоговый отчет по распределению заявок."""

    accepted: tuple[EnrollmentDecision, ...]
    rejected: tuple[EnrollmentDecision, ...]
    remaining_quotas: dict[int, int]


PriorityPolicy = Callable[[EnrollmentRequest], tuple[int, ...]]


def priority_by_score_and_id(request: EnrollmentRequest) -> tuple[int, ...]:
    """Стратегия приоритета: выше priority_score, при равенстве — меньший request_id."""
    return (-request.priority_score, request.request_id)


def priority_fifo_by_id(request: EnrollmentRequest) -> tuple[int, ...]:
    """Стратегия приоритета: строгая очередность по возрастанию request_id."""
    return (request.request_id,)


def is_eligible_for_section(request: EnrollmentRequest, section: SportSection) -> tuple[bool, str]:
    """Чистая функция проверки возрастного допуска участника к секции."""
    if section.quota <= 0:
        return False, "NO_QUOTA"
    if request.age < section.min_age:
        return False, "TOO_YOUNG"
    if request.age > section.max_age:
        return False, "TOO_OLD"
    return True, "OK"


def distribute_enrollments(
    sections: tuple[SportSection, ...] | list[SportSection],
    requests: tuple[EnrollmentRequest, ...] | list[EnrollmentRequest],
    policy: PriorityPolicy = priority_by_score_and_id,
) -> EnrollmentReport:
    """Чистая функция распределения заявок по секциям с учетом квот и стратегии приоритета."""
    if not callable(policy):
        raise ValueError("Политика приоритета должна быть вызываемым объектом.")

    section_map: dict[int, SportSection] = {}
    remaining_quotas: dict[int, int] = {}
    for section in sections:
        if not isinstance(section, SportSection):
            raise ValueError("Элемент sections должен быть экземпляром SportSection.")
        if section.section_id in section_map:
            raise ValueError(f"Повторяющийся ID секции: {section.section_id}")
        section_map[section.section_id] = section
        remaining_quotas[section.section_id] = section.quota

    seen_request_ids: set[int] = set()
    validated_requests: list[EnrollmentRequest] = []
    for req in requests:
        if not isinstance(req, EnrollmentRequest):
            raise ValueError("Элемент requests должен быть экземпляром EnrollmentRequest.")
        if req.request_id in seen_request_ids:
            raise ValueError(f"Повторяющийся ID заявки: {req.request_id}")
        seen_request_ids.add(req.request_id)
        validated_requests.append(req)

    ordered_requests = sorted(validated_requests, key=policy)

    accepted: list[EnrollmentDecision] = []
    rejected: list[EnrollmentDecision] = []

    for req in ordered_requests:
        section = section_map.get(req.section_id)
        if section is None:
            rejected.append(
                EnrollmentDecision(
                    request_id=req.request_id,
                    applicant_name=req.applicant_name,
                    section_id=req.section_id,
                    status="REJECTED",
                    reason="UNKNOWN_SECTION",
                )
            )
            continue

        eligible, reason = is_eligible_for_section(req, section)
        if not eligible:
            rejected.append(
                EnrollmentDecision(
                    request_id=req.request_id,
                    applicant_name=req.applicant_name,
                    section_id=req.section_id,
                    status="REJECTED",
                    reason=reason,
                )
            )
            continue

        if remaining_quotas[req.section_id] > 0:
            remaining_quotas[req.section_id] -= 1
            accepted.append(
                EnrollmentDecision(
                    request_id=req.request_id,
                    applicant_name=req.applicant_name,
                    section_id=req.section_id,
                    status="ACCEPTED",
                    reason="APPROVED",
                )
            )
        else:
            rejected.append(
                EnrollmentDecision(
                    request_id=req.request_id,
                    applicant_name=req.applicant_name,
                    section_id=req.section_id,
                    status="REJECTED",
                    reason="QUOTA_EXHAUSTED",
                )
            )

    accepted_sorted = tuple(sorted(accepted, key=lambda d: d.request_id))
    rejected_sorted = tuple(sorted(rejected, key=lambda d: d.request_id))
    return EnrollmentReport(
        accepted=accepted_sorted,
        rejected=rejected_sorted,
        remaining_quotas=remaining_quotas,
    )


def parse_sections_csv(text: str) -> tuple[SportSection, ...]:
    """Разбирает CSV-текст секций в кортеж неизменяемых моделей SportSection."""
    if not isinstance(text, str):
        raise ValueError("CSV-данные секций должны быть строкой.")
    reader = csv.DictReader(io.StringIO(text))
    expected_fields = ["section_id", "title", "min_age", "max_age", "quota"]
    if reader.fieldnames != expected_fields:
        raise ValueError("Неверный заголовок CSV для секций.")

    result: list[SportSection] = []
    for line_no, row in enumerate(reader, start=2):
        try:
            if None in row or any(val is None for val in row.values()):
                raise ValueError("Неверное число полей в строке.")
            section_id = int(row["section_id"].strip())
            title = row["title"].strip()
            min_age = int(row["min_age"].strip())
            max_age = int(row["max_age"].strip())
            quota = int(row["quota"].strip())
            result.append(
                SportSection(
                    section_id=section_id,
                    title=title,
                    min_age=min_age,
                    max_age=max_age,
                    quota=quota,
                )
            )
        except ValueError as exc:
            raise ValueError(f"Строка секций {line_no}: {exc}") from exc
    return tuple(result)


def parse_requests_csv(text: str) -> tuple[EnrollmentRequest, ...]:
    """Разбирает CSV-текст заявок в кортеж неизменяемых моделей EnrollmentRequest."""
    if not isinstance(text, str):
        raise ValueError("CSV-данные заявок должны быть строкой.")
    reader = csv.DictReader(io.StringIO(text))
    expected_fields = ["request_id", "applicant_name", "age", "section_id", "priority_score"]
    if reader.fieldnames != expected_fields:
        raise ValueError("Неверный заголовок CSV для заявок.")

    result: list[EnrollmentRequest] = []
    for line_no, row in enumerate(reader, start=2):
        try:
            if None in row or any(val is None for val in row.values()):
                raise ValueError("Неверное число полей в строке.")
            request_id = int(row["request_id"].strip())
            applicant_name = row["applicant_name"].strip()
            age = int(row["age"].strip())
            section_id = int(row["section_id"].strip())
            raw_score = row["priority_score"].strip()
            priority_score = int(raw_score) if raw_score else 0
            result.append(
                EnrollmentRequest(
                    request_id=request_id,
                    applicant_name=applicant_name,
                    age=age,
                    section_id=section_id,
                    priority_score=priority_score,
                )
            )
        except ValueError as exc:
            raise ValueError(f"Строка заявок {line_no}: {exc}") from exc
    return tuple(result)


def expect_value_error(action: Callable[[], object]) -> None:
    """Вспомогательная проверка ожидания ValueError в тестах."""
    try:
        action()
    except ValueError:
        return
    raise AssertionError("Ожидалось исключение ValueError.")


def run_tests() -> None:
    """Набор модульных проверок для варианта 15."""
    s1 = SportSection(1, "Плавание", 10, 18, 2)
    s2 = SportSection(2, "Баскетбол", 14, 22, 1)
    sections = (s1, s2)

    # 1. Пустой набор заявок
    empty_rep = distribute_enrollments(sections, ())
    assert empty_rep.accepted == ()
    assert empty_rep.rejected == ()
    assert empty_rep.remaining_quotas == {1: 2, 2: 1}

    # 2. Граничные значения возраста и квот
    ok_low, r_low = is_eligible_for_section(EnrollmentRequest(1, "A", 10, 1, 0), s1)
    ok_high, r_high = is_eligible_for_section(EnrollmentRequest(2, "B", 18, 1, 0), s1)
    ok_young, r_young = is_eligible_for_section(EnrollmentRequest(3, "C", 9, 1, 0), s1)
    ok_old, r_old = is_eligible_for_section(EnrollmentRequest(4, "D", 19, 1, 0), s1)
    assert (ok_low, r_low) == (True, "OK")
    assert (ok_high, r_high) == (True, "OK")
    assert (ok_young, r_young) == (False, "TOO_YOUNG")
    assert (ok_old, r_old) == (False, "TOO_OLD")

    # 3. Сравнение двух заменяемых политик и неизменность входных коллекций
    reqs = (
        EnrollmentRequest(10, "Иван", 15, 1, priority_score=20),
        EnrollmentRequest(11, "Алиса", 16, 1, priority_score=90),
        EnrollmentRequest(12, "Максим", 14, 1, priority_score=50),
    )
    snap_sections = tuple(sections)
    snap_reqs = tuple(reqs)

    rep_score = distribute_enrollments(sections, reqs, policy=priority_by_score_and_id)
    rep_fifo = distribute_enrollments(sections, reqs, policy=priority_fifo_by_id)
    assert tuple(sections) == snap_sections
    assert tuple(reqs) == snap_reqs
    assert [d.request_id for d in rep_score.accepted] == [11, 12]
    assert [d.request_id for d in rep_fifo.accepted] == [10, 11]

    # 4. Повторный вызов возвращает идентичный результат
    assert distribute_enrollments(sections, reqs, policy=priority_by_score_and_id) == rep_score

    # 5. Разбор CSV и проверка ошибок
    parsed_secs = parse_sections_csv(
        "section_id,title,min_age,max_age,quota
"
        "1,Плавание,10,18,2
"
    )
    assert parsed_secs == (s1,)

    expect_value_error(lambda: SportSection(0, "Плавание", 10, 18, 2))
    expect_value_error(lambda: SportSection(1, "   ", 10, 18, 2))
    expect_value_error(lambda: SportSection(1, "Плавание", 19, 18, 2))
    expect_value_error(lambda: EnrollmentRequest(1, "Иван", -1, 1, 0))
    expect_value_error(
        lambda: distribute_enrollments((s1, s1), (), policy=priority_by_score_and_id)
    )
    expect_value_error(
        lambda: distribute_enrollments(sections, (reqs[0], reqs[0]), policy=priority_by_score_and_id)
    )
    expect_value_error(lambda: parse_sections_csv("wrong,header
1,2
"))
    expect_value_error(lambda: parse_requests_csv("request_id,applicant_name,age,section_id,priority_score
1,Иван,abc,1,10
"))


def main() -> None:
    """Процедурная оболочка: проверка тестов, разбор CSV, расчет и вывод результата."""
    run_tests()

    sections_csv = (
        "section_id,title,min_age,max_age,quota
"
        "1,Плавание,10,18,2
"
        "2,Баскетбол,14,22,1
"
        "3,Легкая атлетика,12,20,2
"
    )
    requests_csv = (
        "request_id,applicant_name,age,section_id,priority_score
"
        "101,Алиса,15,1,85
"
        "102,Тимур,12,1,95
"
        "103,Дана,9,1,100
"
        "104,Артур,17,1,70
"
        "105,Мадина,16,2,60
"
        "106,Руслан,18,2,80
"
        "107,Елена,14,3,50
"
    )

    try:
        sections = parse_sections_csv(sections_csv)
        requests = parse_requests_csv(requests_csv)
        report = distribute_enrollments(sections, requests, policy=priority_by_score_and_id)
    except ValueError as error:
        print("Ошибка входных данных:", error)
        return

    print("Принятые заявки:")
    for item in report.accepted:
        print(
            f"  Заявка #{item.request_id}: {item.applicant_name} -> "
            f"секция {item.section_id} ({item.reason})"
        )

    print("Отклоненные заявки:")
    for item in report.rejected:
        print(
            f"  Заявка #{item.request_id}: {item.applicant_name} -> "
            f"секция {item.section_id} ({item.reason})"
        )

    print("Остаток квот по секциям:", report.remaining_quotas)


if __name__ == "__main__":
    main()
