import unittest
from model import Teacher, Lesson, NormType
from rules import imperative, functional
from sources import MemorySource, CsvSource
from service import WorkloadService


class WorkloadRulesTests(unittest.TestCase):
    def setUp(self):
        self.teachers = (
            Teacher(1, "Анна", NormType.STANDARD),
            Teacher(2, "Борис", NormType.REDUCED),
        )
        self.lessons = (
            Lesson(1, 1, 600, "lecture"),
            Lesson(2, 1, 480, "practice"),  # ровно 18 часов — граница нормы
            Lesson(3, 2, 360, "lecture"),
            Lesson(4, 2, 420, "practice"),  # 13 часов — превышение на 1 час
        )

    def test_standard_teacher_exactly_at_limit(self):
        row = next(x for x in imperative(self.teachers, self.lessons) if x.teacher_id == 1)
        self.assertEqual(row.total_hours, 18)
        self.assertFalse(row.is_overloaded)

    def test_reduced_norm_exceeded(self):
        row = next(x for x in imperative(self.teachers, self.lessons) if x.teacher_id == 2)
        self.assertEqual(row.exceeded_hours, 1)
        self.assertTrue(row.is_overloaded)

    def test_empty_lessons(self):
        result = imperative(self.teachers, ())
        self.assertEqual(len(result), 2)
        self.assertTrue(all(item.total_minutes == 0 for item in result))

    def test_empty_teachers_and_lessons(self):
        self.assertEqual(imperative((), ()), ())

    def test_both_implementations_are_equal(self):
        self.assertEqual(imperative(self.teachers, self.lessons),
                         functional(self.teachers, self.lessons))

    def test_sort_by_load_descending(self):
        result = imperative(self.teachers, self.lessons)
        self.assertEqual([x.teacher_id for x in result], [1, 2])

    def test_tie_breaker_by_teacher_id(self):
        teachers = (Teacher(2, "Б", NormType.STANDARD),
                    Teacher(1, "А", NormType.STANDARD))
        lessons = (Lesson(1, 2, 300, "lecture"), Lesson(2, 1, 300, "lecture"))
        result = imperative(teachers, lessons)
        self.assertEqual([x.teacher_id for x in result], [1, 2])

    def test_duplicate_teacher_id_rejected(self):
        teachers = (Teacher(1, "А", NormType.STANDARD),
                    Teacher(1, "Б", NormType.STANDARD))
        with self.assertRaises(ValueError):
            imperative(teachers, ())

    def test_duplicate_lesson_id_rejected(self):
        lessons = (Lesson(1, 1, 60, "lecture"), Lesson(1, 1, 60, "practice"))
        with self.assertRaises(ValueError):
            imperative(self.teachers, lessons)

    def test_unknown_teacher_rejected(self):
        with self.assertRaises(ValueError):
            functional(self.teachers, (Lesson(1, 99, 60, "lecture"),))

    def test_invalid_duration_rejected(self):
        with self.assertRaises(ValueError):
            Lesson(1, 1, 0, "lecture")

    def test_invalid_teacher_id_rejected(self):
        with self.assertRaises(ValueError):
            Teacher(0, "Анна", NormType.STANDARD)

    def test_input_is_not_modified(self):
        before = (self.teachers, self.lessons)
        imperative(self.teachers, self.lessons)
        self.assertEqual((self.teachers, self.lessons), before)

    def test_memory_source_integration(self):
        service = WorkloadService(MemorySource(self.teachers, self.lessons), functional)
        self.assertEqual(service.execute(), imperative(self.teachers, self.lessons))

    def test_csv_source_integration(self):
        source = CsvSource("data/teachers.csv", "data/lessons.csv")
        teachers, lessons = source.load()
        self.assertEqual(len(teachers), 5)
        self.assertEqual(len(lessons), 11)
        self.assertEqual(functional(teachers, lessons), imperative(teachers, lessons))


if __name__ == "__main__":
    unittest.main()
