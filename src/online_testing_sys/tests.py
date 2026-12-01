from django.urls import reverse
from rest_framework.test import APITestCase

from .models import AnswerOption, Question, Test, User


class TestApiCase(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.teacher = User.objects.create_user(
            username="teacher", email="teacher@example.com", role=User.Role.TEACHER
        )
        cls.other_teacher = User.objects.create_user(
            username="other-teacher", email="other-teacher@example.com", role=User.Role.TEACHER
        )
        cls.student = User.objects.create_user(username="student", email="student@example.com")

    def create_test(self, title, **fields):
        return Test.objects.create(
            title=title,
            **{
                "created_by": self.teacher,
                "difficulty": Test.Difficulty.BEGINNER,
                "status": Test.Status.PUBLISHED,
                "time_limit_minutes": 15,
                **fields,
            },
        )

    def add_question(self, test):
        question = Question.objects.create(test=test, question_text="What is 2 + 2?")
        correct = AnswerOption.objects.create(question=question, option_text="4", is_correct=True)
        AnswerOption.objects.create(question=question, option_text="5")
        return question, correct


class TestCatalogTests(TestApiCase):
    def setUp(self):
        self.kazakh = self.create_test("Қазақ тілі [A1]")
        self.russian = self.create_test("Русский язык", description="biology")
        self.advanced = self.create_test("Қазақ тілі B2", difficulty=Test.Difficulty.ADVANCED)
        self.draft = self.create_test("Қазақ тілі — черновик", status=Test.Status.DRAFT)
        self.external = self.create_test("Қазақ тілі — класс 2", created_by=self.other_teacher)

    def list_ids(self, **filters):
        response = self.client.get(reverse("test-list"), filters)
        self.assertEqual(response.status_code, 200, response.data)
        return [test["test_id"] for test in response.data]

    def test_student_searches_by_literal_case_insensitive_title(self):
        self.client.force_authenticate(self.student)
        self.assertEqual(self.list_ids(search="  қАЗАҚ тІлІ [a1]  "), [self.kazakh.pk])
        self.assertEqual(self.list_ids(search="РУССКИЙ"), [self.russian.pk])
        self.assertEqual(self.list_ids(search="biology"), [])
        self.assertEqual(self.list_ids(search=".*"), [])

    def test_student_sees_only_published_tests_with_or_without_filters(self):
        self.client.force_authenticate(self.student)
        expected = [self.kazakh.pk, self.russian.pk, self.advanced.pk, self.external.pk]
        self.assertEqual(self.list_ids(), expected)
        self.assertEqual(self.list_ids(search="  ", difficulty="", status=""), expected)
        self.assertEqual(self.list_ids(search="Қазақ", difficulty="beginner"), [self.kazakh.pk, self.external.pk])
        self.assertEqual(self.list_ids(search="Қазақ", status="draft"), [])

    def test_teacher_can_combine_all_filters_on_their_own_tests(self):
        self.client.force_authenticate(self.teacher)
        self.assertEqual(self.list_ids(search="ҚАЗАҚ", status="draft", difficulty="beginner"), [self.draft.pk])
        self.assertEqual(self.list_ids(search="ҚАЗАҚ", status="published"), [self.kazakh.pk, self.advanced.pk])
        self.assertEqual(self.list_ids(status="published", difficulty="advanced"), [self.advanced.pk])

    def test_invalid_filters_and_unauthenticated_requests(self):
        self.assertEqual(self.client.get(reverse("test-list")).status_code, 401)
        self.client.force_authenticate(self.teacher)
        response = self.client.get(
            reverse("test-list"), {"difficulty": "invalid", "status": "invalid", "search": "x" * 151}
        )
        self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(set(response.data), {"search", "difficulty", "status"})


class TeacherWorkflowTests(TestApiCase):
    def test_owner_can_publish_a_draft_and_students_see_the_updated_title(self):
        draft = self.create_test("Original draft", status=Test.Status.DRAFT)
        detail_url = reverse("test-detail", args=[draft.pk])
        update = {"title": "Published revision", "status": Test.Status.PUBLISHED}

        self.client.force_authenticate(self.student)
        self.assertEqual(self.client.get(detail_url).status_code, 404)
        self.client.force_authenticate(self.other_teacher)
        self.assertEqual(self.client.patch(detail_url, update, format="json").status_code, 404)

        self.client.force_authenticate(self.teacher)
        response = self.client.patch(detail_url, update, format="json")
        self.assertEqual(response.status_code, 200, response.data)

        self.client.force_authenticate(self.student)
        published = self.client.get(detail_url)
        self.assertEqual(published.status_code, 200, published.data)
        self.assertEqual(published.data["title"], update["title"])
        self.assertEqual(published.data["status"], Test.Status.PUBLISHED)

    def test_editing_questions_preserves_an_existing_attempt(self):
        test = self.create_test("Original test", max_attempts=2)
        original, correct = self.add_question(test)
        start_url = reverse("start-attempt", args=[test.pk])

        self.client.force_authenticate(self.student)
        started = self.client.post(start_url)
        self.assertEqual(started.status_code, 201, started.data)
        attempt_id = started.data["attempt_id"]

        self.client.force_authenticate(self.teacher)
        revised = self.client.patch(
            reverse("test-detail", args=[test.pk]),
            {
                "title": "Revised test",
                "questions": [
                    {"question_text": "Explain your reasoning.", "question_type": Question.QuestionType.TEXT},
                ],
            },
            format="json",
        )
        self.assertEqual(revised.status_code, 200, revised.data)
        original.refresh_from_db()
        self.assertTrue(original.archived)

        self.client.force_authenticate(self.student)
        resumed = self.client.post(start_url)
        self.assertEqual(resumed.status_code, 200, resumed.data)
        self.assertEqual(resumed.data["attempt_id"], attempt_id)
        self.assertEqual(resumed.data["test_title"], "Original test")
        self.assertEqual(resumed.data["questions"][0]["question_id"], original.pk)
        answer = self.client.post(
            reverse("attempt-answers", args=[attempt_id]),
            {"question": original.pk, "selected_option": correct.pk},
            format="json",
        )
        self.assertEqual(answer.status_code, 201, answer.data)
        submitted = self.client.post(reverse("submit-attempt", args=[attempt_id]))
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertEqual(submitted.data["score"], "100.00")

        retry = self.client.post(start_url)
        self.assertEqual(retry.status_code, 201, retry.data)
        self.assertNotEqual(retry.data["attempt_id"], attempt_id)
        self.assertEqual(retry.data["test_title"], "Revised test")
        self.assertEqual(retry.data["questions"][0]["question_text"], "Explain your reasoning.")

    def test_open_answer_grading_updates_the_student_result(self):
        test = self.create_test("Open-answer test")
        question = Question.objects.create(
            test=test, question_text="What is a primary key?", question_type=Question.QuestionType.TEXT, points=3
        )

        self.client.force_authenticate(self.student)
        started = self.client.post(reverse("start-attempt", args=[test.pk]))
        self.assertEqual(started.status_code, 201, started.data)
        attempt_id = started.data["attempt_id"]
        answer = self.client.post(
            reverse("attempt-answers", args=[attempt_id]),
            {"question": question.pk, "answer_text": "It uniquely identifies a row."},
            format="json",
        )
        self.assertEqual(answer.status_code, 201, answer.data)
        submitted = self.client.post(reverse("submit-attempt", args=[attempt_id]))
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertEqual(submitted.data["pending_review"], 1)
        grade_url = reverse("grade-answer", args=[attempt_id, answer.data["student_answer_id"]])

        self.client.force_authenticate(self.other_teacher)
        self.assertEqual(self.client.patch(grade_url, {"is_correct": True}, format="json").status_code, 404)
        self.client.force_authenticate(self.teacher)
        graded = self.client.patch(grade_url, {"is_correct": True}, format="json")
        self.assertEqual(graded.status_code, 200, graded.data)
        self.assertEqual(graded.data["pending_review"], 0)

        self.client.force_authenticate(self.student)
        review = self.client.get(reverse("attempt-review", args=[attempt_id]))
        self.assertEqual(review.status_code, 200, review.data)
        self.assertEqual(review.data["score"], "100.00")
        self.assertEqual(review.data["answers"][question.pk]["points_awarded"], "3.00")


class TestAttemptTests(TestApiCase):
    def test_student_can_submit_and_review_a_test(self):
        test = self.create_test("Biology")
        question, option = self.add_question(test)
        self.client.force_authenticate(self.student)

        start_url = reverse("start-attempt", args=[test.pk])
        started = self.client.post(start_url)
        self.assertEqual(started.status_code, 201, started.data)
        attempt_id = started.data["attempt_id"]
        self.assertNotIn("is_correct", started.data["questions"][0]["options"][0])
        self.assertEqual(self.client.post(start_url).data["attempt_id"], attempt_id)

        answer = self.client.post(
            reverse("attempt-answers", args=[attempt_id]),
            {"question": question.pk, "selected_option": option.pk},
            format="json",
        )
        self.assertEqual(answer.status_code, 201, answer.data)
        submitted = self.client.post(reverse("submit-attempt", args=[attempt_id]))
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertEqual(submitted.data["score"], "100.00")

        review = self.client.get(reverse("attempt-review", args=[attempt_id]))
        self.assertEqual(review.status_code, 200, review.data)
        self.assertEqual(review.data["score"], "100.00")
        self.assertTrue(review.data["answers"][question.pk]["is_correct"])
        self.assertEqual(self.client.post(start_url).status_code, 400)

    def test_level_assessment_updates_student_level(self):
        correct_options = {}
        for difficulty, count in (("beginner", 2), ("intermediate", 2), ("advanced", 1)):
            test = self.create_test(f"{difficulty} quiz", difficulty=difficulty)
            for _ in range(count):
                question, correct = self.add_question(test)
                correct_options[question.pk] = correct.pk

        self.client.force_authenticate(self.student)
        url = reverse("student-level-assessment")
        started = self.client.get(url)
        self.assertEqual(started.status_code, 201, started.data)
        submitted = self.client.post(
            url,
            {
                "attempt_id": started.data["attempt_id"],
                "answers": [
                    {"question_id": question["question_id"], "option_id": correct_options[question["question_id"]]}
                    for question in started.data["questions"]
                ],
            },
            format="json",
        )
        self.assertEqual(submitted.status_code, 200, submitted.data)
        self.assertEqual(submitted.data["score"], 5)
        self.assertEqual(submitted.data["level"], "advanced")
        self.student.refresh_from_db()
        self.assertEqual(self.student.proficiency_level, User.ProficiencyLevel.ADVANCED)
