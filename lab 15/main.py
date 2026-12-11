"""CLI приложения учета нагрузки преподавателей."""
import argparse
from pathlib import Path
from sources import CsvSource
from service import WorkloadService
from rules import imperative, functional


def main() -> None:
    parser = argparse.ArgumentParser(description="Расчет недельной нагрузки преподавателей")
    parser.add_argument("--data", default="data", help="Папка с teachers.csv и lessons.csv")
    parser.add_argument("--rule", choices=("imperative", "functional"), default="functional")
    args = parser.parse_args()

    data_dir = Path(args.data)
    rule = imperative if args.rule == "imperative" else functional
    service = WorkloadService(
        CsvSource(data_dir / "teachers.csv", data_dir / "lessons.csv"), rule
    )

    print("Нагрузка преподавателей (неделя)")
    print("-" * 78)
    for item in service.execute():
        status = "ПРЕВЫШЕНИЕ" if item.is_overloaded else "в пределах нормы"
        print(
            f"{item.teacher_name} (ID {item.teacher_id}): "
            f"{item.total_hours:.2f} ч. / {item.limit_hours:.2f} ч. — {status}"
        )
        if item.is_overloaded:
            print(f"  Превышение: {item.exceeded_hours:.2f} ч.")
        if item.breakdown_minutes:
            details = ", ".join(
                f"{kind}: {minutes / 60:.2f} ч."
                for kind, minutes in item.breakdown_minutes
            )
            print(f"  По типам работ: {details}")


if __name__ == "__main__":
    main()
