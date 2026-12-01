import getpass
import json
import os

from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from online_testing_sys.models import AnswerOption, Question, StudyMaterial, Test, User


class Command(BaseCommand):
    help = "Load the synthetic Basis demonstration tests and local demo accounts."

    def handle(self, *args, **options):
        seed_dir = settings.REPOSITORY_DIR / "seed"
        data = json.loads((seed_dir / "demo-tests.json").read_text(encoding="utf-8"))
        teacher = self.demo_user(User.Role.TEACHER)
        student = self.demo_user(User.Role.STUDENT)

        with transaction.atomic():
            for user in (teacher, student):
                if not user.pk:
                    user.save()

            for record in data:
                self.add_test(teacher, record)

            material, _ = StudyMaterial.objects.get_or_create(
                title="Demo study notes",
                uploaded_by=teacher,
                defaults={
                    "description": "A short original handout for the demo.",
                    "original_name": "study-notes.txt",
                },
            )
            if not material.file or not material.file.storage.exists(material.file.name):
                handout = seed_dir / "study-notes.txt"
                with handout.open("rb") as content:
                    material.file.save(handout.name, File(content))

        self.stdout.write(self.style.SUCCESS(
            f"Demo data ready. Sign in as {teacher.username} or {student.username}."
        ))

    def demo_user(self, role):
        username = f"basis-demo-{role}"
        email = f"{username}@example.test"
        existing = User.objects.filter(username=username).first()
        if existing:
            if existing.email != email or existing.role != role or existing.is_staff:
                raise CommandError(f"Username {username} belongs to another account.")
            return existing

        user = User(username=username, email=email, role=role)
        password = os.environ.get(f"BASIS_DEMO_{role.upper()}_PASSWORD")
        if not password:
            try:
                password = getpass.getpass(f"Choose a local password for {username}: ")
            except (EOFError, KeyboardInterrupt):
                raise CommandError("Run in a terminal or set the two demo password environment variables.") from None
        try:
            validate_password(password, user)
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from None
        user.set_password(password)
        return user

    def add_test(self, teacher, record):
        test, created = Test.objects.get_or_create(
            created_by=teacher,
            title=record["title"],
            defaults={
                "description": record["description"],
                "difficulty": record["difficulty"],
                "status": record.get("status", Test.Status.PUBLISHED),
                "time_limit_minutes": 10,
                "max_attempts": 3,
            },
        )
        if not created:
            return
        for item in record["questions"]:
            options = item.get("options")
            question = Question.objects.create(
                test=test,
                question_text=item["text"],
                question_type=Question.QuestionType.MULTIPLE_CHOICE if options else Question.QuestionType.TEXT,
            )
            for index, text in enumerate(options or []):
                AnswerOption.objects.create(
                    question=question, option_text=text, is_correct=index == item["correct"],
                )
