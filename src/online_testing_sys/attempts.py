from decimal import Decimal

from .models import Question


def snapshot_questions(test):
    questions = test.questions.filter(archived=False).order_by("pk").prefetch_related("options")
    return [
        {
            "question_id": question.pk,
            "test": test.pk,
            "question_text": question.question_text,
            "question_type": question.question_type,
            "points": question.points,
            "options": [
                {
                    "option_id": option.pk,
                    "question": question.pk,
                    "option_text": option.option_text,
                    "is_correct": option.is_correct,
                }
                for option in question.options.all()
            ],
        }
        for question in questions
    ]


def public_questions(attempt):
    return [
        {**question, "options": [
            {key: value for key, value in option.items() if key != "is_correct"}
            for option in question["options"]
        ]}
        for question in attempt.question_snapshot
    ]


def update_score(attempt):
    total = sum(question["points"] for question in attempt.question_snapshot)
    earned = sum(attempt.answers.values_list("points_awarded", flat=True), Decimal(0))
    attempt.score = round(earned * 100 / total, 2) if total else Decimal(0)
