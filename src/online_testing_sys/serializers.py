
from pathlib import PurePath

from django.core.validators import FileExtensionValidator
from rest_framework import serializers

from .attempts import update_score
from django.utils import timezone
from django.db import transaction
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.conf import settings
import secrets

from .models import (
    User,
    Test,
    Question,
    AnswerOption,
    TestAttempt,
    StudentAnswer,
    StudyMaterial,
)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "user_id",
            "username",
            "email",
            "first_name",
            "last_name",
            "role",
            "proficiency_level",
        ]
        read_only_fields = ["user_id", "proficiency_level"]


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    role = serializers.ChoiceField(choices=User.Role.choices, default=User.Role.STUDENT)
    teacher_code = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["user_id", "username", "email", "first_name", "last_name", "password", "role", "teacher_code"]
        read_only_fields = ["user_id"]

    def validate(self, attrs):
        if attrs.get("role") == User.Role.TEACHER:
            expected_code = getattr(settings, "TEACHER_REGISTRATION_CODE", "")
            supplied_code = attrs.get("teacher_code", "")
            if not expected_code or not secrets.compare_digest(supplied_code, expected_code):
                raise serializers.ValidationError({
                    "teacher_code": "A valid teacher invitation code is required."
                })
        return attrs

    def create(self, validated_data):
        validated_data.pop("teacher_code", None)
        return User.objects.create_user(**validated_data)


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        user = self.context["request"].user
        if not user.check_password(attrs["current_password"]):
            raise serializers.ValidationError({"current_password": "Current password is incorrect."})
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})
        return attrs


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        from django.utils.encoding import force_str
        from django.utils.http import urlsafe_base64_decode
        from django.contrib.auth.tokens import default_token_generator

        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"token": "This reset link is invalid or has expired."})

        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": "This reset link is invalid or has expired."})
        if attrs["new_password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": list(exc.messages)})

        attrs["user"] = user
        return attrs


class AnswerOptionSerializer(serializers.ModelSerializer):
    """Public serializer: does not reveal which option is correct."""

    class Meta:
        model = AnswerOption
        fields = ["option_id", "question", "option_text"]
        read_only_fields = ["option_id"]


class TeacherAnswerOptionSerializer(serializers.ModelSerializer):
    """Use this serializer only for teacher/admin operations."""

    class Meta:
        model = AnswerOption
        fields = [
            "option_id",
            "question",
            "option_text",
            "is_correct",
        ]
        read_only_fields = ["option_id"]


class QuestionSerializer(serializers.ModelSerializer):
    options = AnswerOptionSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = [
            "question_id",
            "test",
            "question_text",
            "question_type",
            "points",
            "options",
        ]
        read_only_fields = ["question_id"]

    def validate(self, attrs):
        question_type = attrs.get(
            "question_type",
            getattr(self.instance, "question_type", None),
        )

        if question_type == Question.QuestionType.TEXT:
            if self.instance and self.instance.options.exists():
                raise serializers.ValidationError(
                    "Remove existing answer options before changing "
                    "the question type to text."
                )

        return attrs


class TeacherQuestionSerializer(QuestionSerializer):
    options = TeacherAnswerOptionSerializer(many=True, read_only=True)


class TestListFiltersSerializer(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=150)
    difficulty = serializers.ChoiceField(choices=Test.Difficulty.choices, required=False, allow_blank=True)
    status = serializers.ChoiceField(choices=Test.Status.choices, required=False, allow_blank=True)


class TestSerializer(serializers.ModelSerializer):
    questions = serializers.SerializerMethodField()
    created_by = UserSerializer(read_only=True)

    class Meta:
        model = Test
        fields = [
            "test_id",
            "title",
            "description",
            "difficulty",
            "created_by",
            "time_limit_minutes",
            "max_attempts",
            "status",
            "questions",
        ]
        read_only_fields = ["test_id", "created_by"]

    def get_questions(self, test):
        request = self.context.get("request")
        serializer = (
            TeacherQuestionSerializer
            if request and request.user.pk == test.created_by_id
            else QuestionSerializer
        )
        questions = getattr(test, "active_questions", None)
        if questions is None:
            questions = test.questions.filter(archived=False).order_by("pk").prefetch_related("options")
        return serializer(questions, many=True).data

    def validate_time_limit_minutes(self, value):
        if value < 1:
            raise serializers.ValidationError(
                "Time limit must be at least one minute."
            )
        return value


class TestOptionCreateSerializer(serializers.Serializer):
    option_text = serializers.CharField(max_length=500)
    is_correct = serializers.BooleanField()

    def validate(self, attrs):
        if "option_text" not in attrs or "is_correct" not in attrs:
            raise serializers.ValidationError("Provide an option text and mark whether it is correct.")
        return attrs


class TestQuestionCreateSerializer(serializers.Serializer):
    question_text = serializers.CharField()
    question_type = serializers.ChoiceField(
        choices=Question.QuestionType.choices, default=Question.QuestionType.MULTIPLE_CHOICE
    )
    points = serializers.IntegerField(min_value=0, max_value=9999, default=1)
    options = TestOptionCreateSerializer(many=True, required=False)

    def validate(self, attrs):
        if "question_text" not in attrs:
            raise serializers.ValidationError({"question_text": "Enter the question text."})
        options = attrs.get("options", [])
        question_type = attrs.setdefault("question_type", Question.QuestionType.MULTIPLE_CHOICE)
        if question_type == Question.QuestionType.TEXT:
            if options:
                raise serializers.ValidationError({"options": "Text questions cannot have answer options."})
        elif len(options) < 2 or sum(option["is_correct"] for option in options) != 1:
            raise serializers.ValidationError({"options": "Add at least two options and mark exactly one correct."})
        return attrs


class TestCreateSerializer(serializers.ModelSerializer):
    questions = TestQuestionCreateSerializer(many=True, allow_empty=False, write_only=True)

    class Meta:
        model = Test
        fields = [
            "test_id", "title", "description", "difficulty", "time_limit_minutes",
            "max_attempts", "status", "questions",
        ]
        read_only_fields = ["test_id"]

    def to_representation(self, instance):
        return TestSerializer(instance, context=self.context).data

    @transaction.atomic
    def create(self, validated_data):
        questions = validated_data.pop("questions")
        test = Test.objects.create(**validated_data)
        self.write_questions(test, questions)
        return test

    @transaction.atomic
    def update(self, instance, validated_data):
        questions = validated_data.pop("questions", None)
        test = Test.objects.select_for_update().get(pk=instance.pk)
        test = super().update(test, validated_data)
        if questions is not None:
            test.questions.filter(archived=False).update(archived=True)
            self.write_questions(test, questions)
        return test

    def write_questions(self, test, questions):
        for question_data in questions:
            options = question_data.pop("options", [])
            question = Question.objects.create(test=test, **question_data)
            AnswerOption.objects.bulk_create([
                AnswerOption(question=question, **option) for option in options
            ])


class TestAttemptSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    pending_review = serializers.SerializerMethodField()

    def get_pending_review(self, attempt):
        if attempt.status != TestAttempt.Status.SUBMITTED:
            return 0
        return sum(
            answer.is_correct is None and bool((answer.answer_text or "").strip())
            for answer in attempt.answers.all()
        )

    class Meta:
        model = TestAttempt
        fields = [
            "attempt_id",
            "test",
            "test_title",
            "student",
            "started_at",
            "submitted_at",
            "time_limit_minutes",
            "pending_review",
            "score",
            "status",
        ]
        read_only_fields = [
            "attempt_id",
            "student",
            "started_at",
            "submitted_at",
            "score",
            "status",
        ]


class StudentAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentAnswer
        fields = [
            "student_answer_id",
            "attempt",
            "question",
            "selected_option",
            "answer_text",
            "is_correct",
            "points_awarded",
        ]
        read_only_fields = [
            "student_answer_id",
            "is_correct",
            "points_awarded",
        ]

    def validate(self, attrs):
        attempt = attrs.get(
            "attempt",
            getattr(self.instance, "attempt", None),
        )
        question = attrs.get(
            "question",
            getattr(self.instance, "question", None),
        )
        option = attrs.get(
            "selected_option",
            getattr(self.instance, "selected_option", None),
        )
        request = self.context.get("request")

        if attempt and request:
            if attempt.student_id != request.user.pk:
                raise serializers.ValidationError(
                    "You can only submit answers for your own attempts."
                )

        if attempt and attempt.status != TestAttempt.Status.IN_PROGRESS:
            raise serializers.ValidationError(
                "This attempt has already been submitted."
            )

        if attempt and question and question.test_id != attempt.test_id:
            raise serializers.ValidationError(
                "The question must belong to the test being attempted."
            )

        snapshot = (
            next((item for item in attempt.question_snapshot if item["question_id"] == question.pk), None)
            if attempt and question else None
        )
        if attempt and question and snapshot is None:
            raise serializers.ValidationError({"question": "This question is not part of your attempt."})
        if option and snapshot and not any(item["option_id"] == option.pk for item in snapshot["options"]):
            raise serializers.ValidationError({"selected_option": "This option is not part of your attempt."})

        if option and question and option.question_id != question.question_id:
            raise serializers.ValidationError(
                "The selected option must belong to this question."
            )

        if question:
            if snapshot["question_type"] == Question.QuestionType.MULTIPLE_CHOICE:
                attrs["answer_text"] = None
                if option is None:
                    raise serializers.ValidationError(
                        {"selected_option": "Select an answer option."}
                    )
            elif snapshot["question_type"] == Question.QuestionType.TEXT:
                if option is not None:
                    raise serializers.ValidationError(
                        "Text questions must not have a selected option."
                    )

        return attrs


class SubmitAttemptSerializer(serializers.Serializer):
    """Validates a request to submit an attempt."""

    attempt_id = serializers.IntegerField()

    def validate_attempt_id(self, value):
        request = self.context.get("request")

        try:
            attempt = TestAttempt.objects.select_for_update().get(
                attempt_id=value,
                student=request.user,
            )
        except TestAttempt.DoesNotExist:
            raise serializers.ValidationError(
                "Attempt not found."
            )

        self.context["attempt"] = attempt
        return value

    @transaction.atomic
    def save(self, **kwargs):
        attempt = self.context["attempt"]

        if attempt.status == TestAttempt.Status.SUBMITTED:
            return attempt

        questions = {question["question_id"]: question for question in attempt.question_snapshot}
        for answer in attempt.answers.all():
            question = questions[answer.question_id]
            if question["question_type"] == Question.QuestionType.MULTIPLE_CHOICE:
                answer.is_correct = any(
                    option["option_id"] == answer.selected_option_id and option["is_correct"]
                    for option in question["options"]
                )
                answer.points_awarded = question["points"] if answer.is_correct else 0
                answer.save(update_fields=["is_correct", "points_awarded"])

        update_score(attempt)
        attempt.status = TestAttempt.Status.SUBMITTED
        attempt.submitted_at = timezone.now()
        attempt.save(update_fields=["score", "status", "submitted_at"])
        return attempt


class AnswerGradeSerializer(serializers.Serializer):
    is_correct = serializers.BooleanField()


class StudyMaterialSerializer(serializers.ModelSerializer):
    file = serializers.FileField(write_only=True, validators=[
        FileExtensionValidator(["pdf", "docx", "pptx", "txt"]),
    ])
    uploaded_by = serializers.CharField(source="uploaded_by.username", read_only=True)

    class Meta:
        model = StudyMaterial
        fields = ["id", "title", "description", "file", "original_name", "uploaded_by", "uploaded_at"]
        read_only_fields = ["original_name", "uploaded_at"]

    def validate_file(self, file):
        if file.size > 20 * 1024 * 1024:
            raise serializers.ValidationError("The file must be 20 MB or smaller.")
        return file

    def create(self, validated_data):
        validated_data["original_name"] = PurePath(validated_data["file"].name).name
        return super().create(validated_data)
