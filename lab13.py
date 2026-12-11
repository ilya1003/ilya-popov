"""Лабораторная работа 13. Вариант 10: Учебный план."""

from __future__ import annotations

from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from random import Random
from statistics import median
from threading import Lock
from time import perf_counter, sleep
from typing import Callable


@dataclass(frozen=True)
class ModuleRecord:
    """Запись учебного модуля."""

    code: str
    credits: int
    required: bool
    prereq: str | None = None


@dataclass(frozen=True)
class BlockSummary:
    """Частичная статистика по блоку модулей."""

    count: int
    total_credits: int
    required_count: int
    violations: tuple[str, ...]


@dataclass(frozen=True)
class PlanSummary:
    """Итоговая статистика учебного плана."""

    count: int
    total_credits: int
    required_count: int
    violations: tuple[str, ...]


def validate_module(module: ModuleRecord) -> None:
    """Проверяет корректность отдельного модуля."""
    if not module.code or not module.code.strip():
        raise ValueError("Код модуля не может быть пустым.")
    if module.credits < 0 or module.credits > 30:
        raise ValueError(f"Некорректное число кредитов ({module.credits}) у модуля {module.code}.")


def summarize_block(block: list[ModuleRecord]) -> BlockSummary:
    """Вычисляет частичную статистику для независимого блока модулей."""
    count = 0
    total_credits = 0
    required_count = 0
    violations: list[str] = []

    for module in block:
        validate_module(module)
        count += 1
        total_credits += module.credits
        if module.required:
            required_count += 1
        if module.credits == 0:
            violations.append(f"ZERO_CREDITS:{module.code}")
        elif module.credits > 10:
            violations.append(f"OVERLOAD_MODULE:{module.code}")

    return BlockSummary(
        count=count,
        total_credits=total_credits,
        required_count=required_count,
        violations=tuple(violations),
    )


def simulate_io_summarize_block(block: list[ModuleRecord]) -> BlockSummary:
    """Имитирует ожидание ввода-вывода и вычисляет статистику блока."""
    sleep(0.05)
    return summarize_block(block)


def combine_summaries(parts: list[BlockSummary]) -> PlanSummary:
    """Объединяет частичные результаты блоков в итоговую статистику."""
    count = 0
    total_credits = 0
    required_count = 0
    violations: list[str] = []

    for part in parts:
        count += part.count
        total_credits += part.total_credits
        required_count += part.required_count
        violations.extend(part.violations)

    return PlanSummary(
        count=count,
        total_credits=total_credits,
        required_count=required_count,
        violations=tuple(violations),
    )


def find_dependency_cycles(modules: list[ModuleRecord]) -> list[list[str]]:
    """Находит циклы зависимостей между модулями через DFS."""
    graph: dict[str, list[str]] = {m.code: [] for m in modules}
    for module in modules:
        validate_module(module)
        if module.prereq:
            graph.setdefault(module.code, []).append(module.prereq)
            graph.setdefault(module.prereq, [])

    # 0 = не посещен, 1 = в текущем стеке, 2 = завершен
    state: dict[str, int] = {node: 0 for node in graph}
    stack: list[str] = []
    cycles: list[list[str]] = []

    def dfs(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for nxt in graph[node]:
            nxt_state = state.get(nxt, 0)
            if nxt_state == 1:
                idx = stack.index(nxt)
                cycles.append(stack[idx:] + [nxt])
            elif nxt_state == 0:
                dfs(nxt)
        stack.pop()
        state[node] = 2

    for node in sorted(graph):
        if state[node] == 0:
            dfs(node)

    return cycles


def run_pipeline(
    blocks: list[list[ModuleRecord]],
    worker_fn: Callable[[list[ModuleRecord]], BlockSummary],
    pool_cls: type[ThreadPoolExecutor] | type[ProcessPoolExecutor] | None = None,
    max_workers: int = 2,
) -> PlanSummary:
    """Запускает обработку блоков последовательно или через пул."""
    if max_workers < 1:
        raise ValueError("max_workers должен быть не меньше 1.")

    try:
        if pool_cls is None:
            parts = [worker_fn(block) for block in blocks]
        else:
            with pool_cls(max_workers=max_workers) as executor:
                parts = list(executor.map(worker_fn, blocks))
    except Exception as exc:
        raise RuntimeError(f"Ошибка при выполнении задач обработки модулей: {exc}") from exc

    return combine_summaries(parts)


def measure_pipeline(
    blocks: list[list[ModuleRecord]],
    worker_fn: Callable[[list[ModuleRecord]], BlockSummary],
    pool_cls: type[ThreadPoolExecutor] | type[ProcessPoolExecutor] | None = None,
    max_workers: int = 2,
    repeats: int = 3,
) -> tuple[PlanSummary, list[float], float]:
    """Выполняет несколько замеров времени и возвращает результат, замеры и медиану."""
    durations: list[float] = []
    last_result: PlanSummary | None = None

    for _ in range(repeats):
        started = perf_counter()
        last_result = run_pipeline(blocks, worker_fn, pool_cls=pool_cls, max_workers=max_workers)
        durations.append(perf_counter() - started)

    assert last_result is not None
    return last_result, durations, median(durations)


def generate_modules(total_modules: int, seed: int = 10) -> list[ModuleRecord]:
    """Генерирует воспроизводимый список модулей."""
    rng = Random(seed)
    codes = [f"MOD-{i:04d}" for i in range(total_modules)]
    modules: list[ModuleRecord] = []

    for idx, code in enumerate(codes):
        credits = rng.choice([3, 4, 5, 6, 8, 12, 0])
        required = rng.choice([True, False])
        prereq: str | None = None
        if idx > 0 and rng.random() < 0.25:
            prereq = codes[rng.randrange(idx)]
        modules.append(ModuleRecord(code=code, credits=credits, required=required, prereq=prereq))

    # Добавляем контролируемый цикл для проверки поиска циклов
    if total_modules >= 3:
        c0, c1, c2 = modules[0], modules[1], modules[2]
        modules[0] = ModuleRecord(c0.code, c0.credits, c0.required, prereq=c2.code)
        modules[1] = ModuleRecord(c1.code, c1.credits, c1.required, prereq=c0.code)
        modules[2] = ModuleRecord(c2.code, c2.credits, c2.required, prereq=c1.code)

    return modules


def split_into_blocks(modules: list[ModuleRecord], block_size: int) -> list[list[ModuleRecord]]:
    """Делит список модулей на блоки заданного размера."""
    if block_size < 1:
        raise ValueError("Размер блока должен быть не меньше 1.")
    return [modules[i : i + block_size] for i in range(0, len(modules), block_size)]


def assign_workload_with_lock(
    requests: list[tuple[str, int]],
    credit_limit: int,
    workers: int = 4,
) -> tuple[list[tuple[str, int, bool]], int]:
    """Безопасно распределяет нагрузку по кредитам в рамках лимита через Lock."""
    if credit_limit < 0:
        raise ValueError("Лимит кредитов не может быть отрицательным.")

    remaining_credits = credit_limit
    lock = Lock()
    decisions: list[tuple[str, int, bool]] = []

    def try_assign(item: tuple[str, int]) -> tuple[str, int, bool]:
        nonlocal remaining_credits
        module_code, req_credits = item
        if req_credits < 0:
            raise ValueError(f"Отрицательные кредиты в заявке {module_code}.")
        with lock:
            if remaining_credits < req_credits:
                return module_code, req_credits, False
            remaining_credits -= req_credits
            return module_code, req_credits, True

    with ThreadPoolExecutor(max_workers=workers) as executor:
        for res in executor.map(try_assign, requests):
            decisions.append(res)

    assert remaining_credits >= 0
    assigned_sum = sum(c for _, c, ok in decisions if ok)
    assert assigned_sum + remaining_credits == credit_limit
    return decisions, remaining_credits


def _failing_worker(block: list[ModuleRecord]) -> BlockSummary:
    """Тестовый worker, намеренно выбрасывающий исключение."""
    raise ValueError("Имитация ошибки внутри worker")


def run_tests() -> None:
    """Набор модульных проверок для варианта 10."""
    # 1. Пустой набор
    empty_res = combine_summaries([summarize_block([])])
    assert empty_res == PlanSummary(0, 0, 0, ())

    # 2. Один модуль
    one_res = combine_summaries([summarize_block([ModuleRecord("CS101", 5, True)])])
    assert one_res == PlanSummary(1, 5, 1, ())

    # 3. Нарушения нагрузки (0 кредитов и >10 кредитов)
    viol_res = combine_summaries(
        [summarize_block([ModuleRecord("M0", 0, False), ModuleRecord("M1", 12, True)])]
    )
    assert viol_res.violations == ("ZERO_CREDITS:M0", "OVERLOAD_MODULE:M1")

    # 4. Совпадение последовательной, поточной и процессной моделей
    sample = generate_modules(200, seed=10)
    blocks = split_into_blocks(sample, 50)
    seq_res, _, _ = measure_pipeline(blocks, summarize_block, pool_cls=None, max_workers=2)
    thr_res, _, _ = measure_pipeline(
        blocks, simulate_io_summarize_block, pool_cls=ThreadPoolExecutor, max_workers=2
    )
    proc_res, _, _ = measure_pipeline(
        blocks, summarize_block, pool_cls=ProcessPoolExecutor, max_workers=2
    )
    assert seq_res == thr_res == proc_res

    # 5. Поиск циклов зависимостей
    cycles = find_dependency_cycles(sample)
    assert len(cycles) >= 1

    # 6. Ограничение нагрузки через Lock
    reqs = [("A", 10), ("B", 15), ("C", 12), ("D", 8), ("E", 10)]
    decisions, rem = assign_workload_with_lock(reqs, credit_limit=30, workers=3)
    assert rem >= 0
    assert sum(c for _, c, ok in decisions if ok) == 30 - rem

    # 7. Проверка некорректных данных и исключения worker
    try:
        summarize_block([ModuleRecord("", 5, True)])
        assert False, "Ожидался ValueError для пустого кода модуля"
    except ValueError:
        pass

    try:
        run_pipeline(blocks, _failing_worker, pool_cls=ProcessPoolExecutor, max_workers=2)
        assert False, "Ожидался RuntimeError при ошибке worker"
    except RuntimeError:
        pass


def main() -> None:
    """Основной сценарий выполнения лабораторной работы."""
    run_tests()

    datasets = {
        "small_20k": generate_modules(20_000, seed=10),
        "large_120k": generate_modules(120_000, seed=10),
    }

    for dataset_name, modules in datasets.items():
        blocks = split_into_blocks(modules, block_size=15_000)
        cycles = find_dependency_cycles(modules)
        print(f"=== Набор: {dataset_name} (модулей: {len(modules)}, циклов: {len(cycles)}) ===")

        expected, seq_times, seq_med = measure_pipeline(
            blocks, summarize_block, pool_cls=None, max_workers=1
        )
        print(
            f"CPU последовательно | workers=1 | {expected} | "
            f"times={[round(t, 4) for t in seq_times]} | median={seq_med:.4f} c"
        )

        for workers in (1, 2, 4):
            thr_res, thr_times, thr_med = measure_pipeline(
                blocks,
                simulate_io_summarize_block,
                pool_cls=ThreadPoolExecutor,
                max_workers=workers,
            )
            assert thr_res == expected
            print(
                f"I/O потоки          | workers={workers} | "
                f"times={[round(t, 4) for t in thr_times]} | median={thr_med:.4f} c"
            )

            proc_res, proc_times, proc_med = measure_pipeline(
                blocks,
                summarize_block,
                pool_cls=ProcessPoolExecutor,
                max_workers=workers,
            )
            assert proc_res == expected
            print(
                f"CPU процессы        | workers={workers} | "
                f"times={[round(t, 4) for t in proc_times]} | median={proc_med:.4f} c"
            )

    requests = [(f"REQ-{i:02d}", (i % 5 + 1) * 5) for i in range(15)]
    decisions, remaining = assign_workload_with_lock(requests, credit_limit=45, workers=4)
    accepted_count = sum(1 for _, _, ok in decisions if ok)
    print(
        f"Лимит нагрузки (Lock): принято заявок={accepted_count}/{len(requests)}, "
        f"остаток кредитов={remaining}"
    )


if __name__ == "__main__":
    main()
