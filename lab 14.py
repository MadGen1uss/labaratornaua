"""Лабораторная работа №14: Мультипарадигменные языки."""

from __future__ import annotations

import csv
import io
from collections.abc import Callable, Iterable
from dataclasses import dataclass

EligibilityPolicy = Callable[[float | None, float], bool]


@dataclass(frozen=True)
class Student:
    """Неизменяемая модель студента с проверкой инвариантов."""

    student_id: int
    name: str
    grades: tuple[int, ...]

    def __post_init__(self) -> None:
        if type(self.student_id) is not int or self.student_id <= 0:
            raise ValueError("ID должен быть положительным целым")
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Имя не задано")
        if not isinstance(self.grades, tuple):
            raise ValueError("Оценки должны храниться в tuple")
        if any(type(g) is not int or not (0 <= g <= 100) for g in self.grades):
            raise ValueError("Оценка должна быть от 0 до 100")


def mean_grade(student: Student) -> float | None:
    """Чистая функция вычисления среднего балла студента."""
    if not student.grades:
        return None
    return sum(student.grades) / len(student.grades)


def strict_threshold_policy(average: float | None, threshold: float) -> bool:
    """Политика 1: требуется наличие оценок и средний балл не ниже порога."""
    return average is not None and average >= threshold


def lenient_missing_grade_policy(average: float | None, threshold: float) -> bool:
    """Политика 2: допускает студентов без оценок, если порог ниже 60."""
    if average is None:
        return threshold < 60
    return average >= threshold


def build_rating(
    students: Iterable[Student],
    threshold: int | float,
    policy: EligibilityPolicy = strict_threshold_policy,
) -> list[tuple[int, str, float]]:
    """Чистая функция формирования рейтинга без изменения входных данных."""
    if type(threshold) not in (int, float) or not (0 <= threshold <= 100):
        raise ValueError("Порог должен быть от 0 до 100")

    rows: list[tuple[int, str, float]] = []
    seen_ids: set[int] = set()

    for student in students:
        if student.student_id in seen_ids:
            raise ValueError("Повторяющийся ID")
        seen_ids.add(student.student_id)

        average = mean_grade(student)
        if policy(average, float(threshold)):
            effective_avg = 0.0 if average is None else average
            rows.append((student.student_id, student.name, effective_avg))

    return sorted(rows, key=lambda row: (-row[2], row[0]))


def parse_students(text: str) -> tuple[Student, ...]:
    """Разбор CSV-текста в кортеж моделей Student с проверкой структуры."""
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames != ["student_id", "name", "grades"]:
        raise ValueError("Неверный заголовок CSV")

    students: list[Student] = []
    for line_number, row in enumerate(reader, start=2):
        try:
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Неверное число полей")
            raw_grades = row["grades"].strip()
            grades = (
                tuple(int(item.strip()) for item in raw_grades.split(";"))
                if raw_grades
                else ()
            )
            students.append(
                Student(
                    student_id=int(row["student_id"]),
                    name=row["name"].strip(),
                    grades=grades,
                )
            )
        except ValueError as error:
            raise ValueError(f"Запись {line_number}: {error}") from error

    return tuple(students)


def expect_error(action: Callable[[], object]) -> None:
    """Вспомогательная функция проверки ожидания ValueError в тестах."""
    try:
        action()
    except ValueError:
        return
    raise AssertionError("Ожидалась ошибка ValueError")


def run_tests() -> None:
    """Набор проверок контрактов, граничных случаев, чистоты и политик."""
    a = Student(102, "Алия", (80, 90))
    b = Student(101, "Дамир", (85,))
    c = Student(103, "Мадина", ())
    data = (a, b, c)

    # 1. Базовый рейтинг и сортировка при равенстве средних
    expected = [(101, "Дамир", 85.0), (102, "Алия", 85.0)]
    assert build_rating(data, 85) == expected

    # 2. Идемпотентность и неизменность входных данных
    assert build_rating(data, 85) == build_rating(data, 85)
    assert data == (a, b, c)

    # 3. Пустые коллекции и отсутствие оценок
    assert mean_grade(c) is None
    assert build_rating((), 80) == []

    # 4. Граничные оценки 0 и 100, порог и округление
    assert build_rating((Student(1, "A", (0,)),), 0) == [(1, "A", 0.0)]
    assert build_rating((Student(1, "A", (0, 100)),), 50) == [(1, "A", 50.0)]
    assert build_rating((Student(1, "A", (84, 85)),), 85) == []  # 84.5 < 85

    # 5. Ошибки инвариантов, уникальности ID, порога и CSV
    expect_error(lambda: Student(1, "A", (101,)))
    expect_error(lambda: Student(0, "A", (80,)))
    expect_error(lambda: Student(2, "   ", (80,)))
    expect_error(lambda: build_rating((a, a), 80))
    expect_error(lambda: build_rating(data, -1))
    expect_error(lambda: build_rating(data, "80"))  # type: ignore[arg-type]
    expect_error(lambda: parse_students("id,name,grades\n1,Алия,80"))
    expect_error(lambda: parse_students("student_id,name,grades\n1,Алия"))
    expect_error(lambda: parse_students("student_id,name,grades\n1,Алия,abc"))

    # 6. Два теста на замену политики без изменения Student и build_rating
    assert build_rating(data, 50, policy=lenient_missing_grade_policy) == [
        (101, "Дамир", 85.0),
        (102, "Алия", 85.0),
        (103, "Мадина", 0.0),
    ]
    assert build_rating(data, 70, policy=lenient_missing_grade_policy) == [
        (101, "Дамир", 85.0),
        (102, "Алия", 85.0),
    ]


def main() -> None:
    """Процедурная оболочка: запуск тестов, разбор CSV и вывод результата."""
    run_tests()

    sample_csv = (
        "student_id,name,grades\n"
        "102,Алия,80;90\n"
        "101,Дамир,85\n"
        "103,Мадина,\n"
    )

    try:
        students = parse_students(sample_csv)
        rating = build_rating(students, threshold=85, policy=strict_threshold_policy)
    except ValueError as error:
        print("Ошибка данных:", error)
        return

    for student_id, name, average in rating:
        print(f"{student_id} {name}: {average:.2f}")


if __name__ == "__main__":
    main()