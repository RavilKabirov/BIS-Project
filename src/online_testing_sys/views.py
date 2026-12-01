
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.db.models import Count, Prefetch, Q
from django.db.models.deletion import ProtectedError
from django.http import FileResponse, Http404

from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.authentication import BasicAuthentication, TokenAuthentication
from rest_framework.authtoken.models import Token
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from django.contrib.auth import authenticate
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.conf import settings
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from datetime import timedelta
from django.utils import timezone
import logging
import re
from .attempts import public_questions, snapshot_questions, update_score
from .achievements import get_student_achievements
from .ai_service import AIError, generate_questions, teacher_advice
from .serializers import UserSerializer
from .serializers import (
    RegistrationSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
)

from .models import (
    User,
    AnswerOption,
    Test,
    Question,
    TestAttempt,
    StudentAnswer,
    LevelAssessmentAttempt,
    StudyMaterial,
)
from .serializers import (
    TestSerializer,
    TestListFiltersSerializer,
    TestCreateSerializer,
    QuestionSerializer,
    TestAttemptSerializer,
    StudentAnswerSerializer,
    SubmitAttemptSerializer,
    AnswerGradeSerializer,
    StudyMaterialSerializer,
)


# ---------- Authentication and accounts ----------

password_reset_logger = logging.getLogger(__name__)


def attempt_deadline_passed(attempt):
    deadline = attempt.started_at + timedelta(minutes=attempt.time_limit_minutes)
    return timezone.now() >= deadline

@api_view(["POST"])
@authentication_classes([])
@permission_classes([])
def api_login(request):
    username = request.data.get("username", "")
    password = request.data.get("password", "")
    user = authenticate(request, username=username, password=password)
    if user is None:
        return Response({"detail": "Invalid username or password."}, status=401)
    token, _ = Token.objects.get_or_create(user=user)
    return Response({**UserSerializer(user).data, "token": token.key})


@api_view(["POST"])
@authentication_classes([TokenAuthentication])
@permission_classes([IsAuthenticated])
def api_logout(request):
    request.auth.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([])
def api_register(request):
    serializer = RegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.save()
    return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@authentication_classes([])
@permission_classes([])
def password_reset_request(request):
    email = request.data.get("email", "")
    if isinstance(email, str) and email.strip():
        users = User.objects.filter(email__iexact=email.strip(), is_active=True)
        for user in users:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = (
                f"{settings.FRONTEND_BASE_URL.rstrip('/')}/reset-password"
                f"?uid={uid}&token={token}"
            )
            try:
                send_mail(
                    "Reset your Basis password",
                    f"Use this link to choose a new password.\n\n{reset_url}\n\n"
                    "If you did not request a reset, you can ignore this message.",
                    settings.DEFAULT_FROM_EMAIL,
                    [user.email],
                    fail_silently=False,
                )
            except Exception:
                password_reset_logger.exception("Could not send password reset email")

    return Response({
        "detail": "If an active account uses that email, a password reset link has been sent."
    })


@api_view(["POST"])
@authentication_classes([])
@permission_classes([])
def password_reset_confirm(request):
    serializer = PasswordResetConfirmSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    user = serializer.validated_data["user"]
    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password"])
    Token.objects.filter(user=user).delete()
    return Response({"detail": "Password reset successfully."})


@api_view(["POST"])
@authentication_classes([TokenAuthentication, BasicAuthentication])
@permission_classes([IsAuthenticated])
def password_change(request):
    serializer = PasswordChangeSerializer(
        data=request.data,
        context={"request": request},
    )
    serializer.is_valid(raise_exception=True)
    user = request.user
    user.set_password(serializer.validated_data["new_password"])
    user.save(update_fields=["password"])
    Token.objects.filter(user=user).delete()
    return Response({"detail": "Password changed successfully."})


class IsTeacher(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.TEACHER
        )


class IsStudent(BasePermission):
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated
            and request.user.role == User.Role.STUDENT
        )


class AccountListView(generics.ListAPIView):
    serializer_class = UserSerializer
    authentication_classes = [TokenAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated, IsTeacher]

    def get_queryset(self):
        return User.objects.order_by("user_id")


class CurrentAccountView(APIView):
    authentication_classes = [TokenAuthentication, BasicAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data)


class StudentAchievementsView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    def get(self, request):
        return Response(get_student_achievements(request.user))


class StudentLevelAssessmentView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    QUESTION_PLAN = (
        (Test.Difficulty.BEGINNER, 2),
        (Test.Difficulty.INTERMEDIATE, 2),
        (Test.Difficulty.ADVANCED, 1),
    )

    def build_payload(self, attempt):
        questions = Question.objects.filter(
            question_id__in=attempt.question_ids,
            test__status=Test.Status.PUBLISHED,
        ).select_related("test").prefetch_related("options")
        question_map = {question.question_id: question for question in questions}
        if len(question_map) != 5:
            return None

        ordered_questions = [question_map[qid] for qid in attempt.question_ids]
        return {
            "attempt_id": attempt.attempt_id,
            "questions": [{
                "question_id": question.question_id,
                "question_text": question.question_text,
                "difficulty": question.test.difficulty,
                "options": [{
                    "option_id": option.option_id,
                    "option_text": option.option_text,
                } for option in question.options.all()],
            } for question in ordered_questions],
        }

    def get(self, request):
        attempt = LevelAssessmentAttempt.objects.filter(
            student=request.user,
            submitted_at__isnull=True,
        ).order_by("-started_at").first()
        if attempt:
            payload = self.build_payload(attempt)
            if payload:
                return Response(payload)

        selected_questions = []
        for difficulty, amount in self.QUESTION_PLAN:
            pool = list(Question.objects.filter(
                test__status=Test.Status.PUBLISHED,
                test__difficulty=difficulty,
                archived=False,
                question_type=Question.QuestionType.MULTIPLE_CHOICE,
            ).select_related("test").prefetch_related("options").order_by("?")[:30])
            pool = [question for question in pool if len(question.options.all()) >= 2]
            if len(pool) < amount:
                level_name = Test.Difficulty(difficulty).label
                return Response({
                    "detail": (
                        f"The level check needs {amount} published {level_name.lower()} "
                        "questions with answer options. Ask a teacher to add more tests."
                    )
                }, status=status.HTTP_400_BAD_REQUEST)
            selected_questions.extend(pool[:amount])

        random_questions = list(selected_questions)
        import random
        random.shuffle(random_questions)
        attempt = LevelAssessmentAttempt.objects.create(
            student=request.user,
            question_ids=[question.question_id for question in random_questions],
        )
        return Response(self.build_payload(attempt), status=status.HTTP_201_CREATED)

    def post(self, request):
        attempt_id = request.data.get("attempt_id")
        answers = request.data.get("answers")
        if not isinstance(answers, list) or len(answers) != 5:
            return Response({"detail": "Submit exactly five answers."}, status=400)
        attempt = get_object_or_404(
            LevelAssessmentAttempt,
            attempt_id=attempt_id,
            student=request.user,
            submitted_at__isnull=True,
        )
        try:
            submitted_ids = [int(answer["question_id"]) for answer in answers]
            option_ids = [int(answer["option_id"]) for answer in answers]
        except (KeyError, TypeError, ValueError):
            return Response({"detail": "Each answer needs a question and option."}, status=400)
        if len(set(submitted_ids)) != 5 or set(submitted_ids) != set(attempt.question_ids):
            return Response({"detail": "These answers do not match the current level check."}, status=400)

        questions = Question.objects.filter(
            question_id__in=attempt.question_ids,
            test__status=Test.Status.PUBLISHED,
        ).select_related("test")
        question_map = {question.question_id: question for question in questions}
        correct = 0
        correct_by_difficulty = {difficulty: 0 for difficulty, _ in self.QUESTION_PLAN}
        for question_id, option_id in zip(submitted_ids, option_ids):
            question = question_map.get(question_id)
            option = AnswerOption.objects.filter(
                option_id=option_id,
                question_id=question_id,
            ).first()
            if not question or not option:
                return Response({"detail": "An answer option is invalid."}, status=400)
            if option.is_correct:
                correct += 1
                correct_by_difficulty[question.test.difficulty] += 1

        if correct >= 4 and correct_by_difficulty[Test.Difficulty.ADVANCED]:
            level = User.ProficiencyLevel.ADVANCED
        elif correct >= 3 and correct_by_difficulty[Test.Difficulty.INTERMEDIATE]:
            level = User.ProficiencyLevel.INTERMEDIATE
        else:
            level = User.ProficiencyLevel.BEGINNER

        from django.utils import timezone
        attempt.score = correct
        attempt.resulting_level = level
        attempt.submitted_at = timezone.now()
        attempt.save(update_fields=["score", "resulting_level", "submitted_at"])
        request.user.proficiency_level = level
        request.user.save(update_fields=["proficiency_level"])
        return Response({
            "score": correct,
            "total": 5,
            "level": level,
            "level_label": User.ProficiencyLevel(level).label,
        })


class IsTeacherOwner(BasePermission):
    """Object-level permission: teacher must own the test."""

    def has_object_permission(self, request, view, obj):
        return (
            request.user.role == User.Role.TEACHER
            and obj.created_by_id == request.user.pk
        )


# ---------- Tests ----------

def tests_with_active_questions(queryset):
    return queryset.select_related("created_by").prefetch_related(Prefetch(
        "questions",
        queryset=Question.objects.filter(archived=False).order_by("pk").prefetch_related("options"),
        to_attr="active_questions",
    ))

class TestListCreateView(generics.ListCreateAPIView):
    serializer_class = TestSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return TestCreateSerializer
        return TestSerializer

    def get_queryset(self):
        user = self.request.user

        if user.role == User.Role.TEACHER:
            tests = Test.objects.filter(created_by=user)
        else:
            tests = Test.objects.filter(status=Test.Status.PUBLISHED)

        filters = TestListFiltersSerializer(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        search = filters.validated_data.get("search")
        if search:
            # SQLite's case-insensitive LIKE only folds ASCII. Its Django-provided
            # regex lookup also folds Cyrillic. Escape input for a literal search.
            tests = tests.filter(title__iregex=re.escape(search))

        for field in ("difficulty", "status"):
            value = filters.validated_data.get(field)
            if value:
                tests = tests.filter(**{field: value})

        return tests_with_active_questions(tests.order_by("test_id"))

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsTeacher()]
        return [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)


class TestDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = TestSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "test_id"

    def get_serializer_class(self):
        if self.request.method in ["PUT", "PATCH"]:
            return TestCreateSerializer
        return TestSerializer

    def destroy(self, request, *args, **kwargs):
        try:
            return super().destroy(request, *args, **kwargs)
        except ProtectedError:
            return Response({"detail": "A test with attempts cannot be deleted."}, status=409)

    def get_queryset(self):
        user = self.request.user

        if user.role == User.Role.TEACHER:
            return tests_with_active_questions(Test.objects.filter(created_by=user))
        return tests_with_active_questions(Test.objects.filter(status=Test.Status.PUBLISHED))

    def get_permissions(self):
        if self.request.method in ["PUT", "PATCH", "DELETE"]:
            return [IsAuthenticated(), IsTeacher()]
        return [IsAuthenticated()]


# ---------- Questions ----------

class QuestionListCreateView(generics.ListCreateAPIView):
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]

    def get_test(self):
        return get_object_or_404(
            Test,
            test_id=self.kwargs["test_id"],
        )

    def get_queryset(self):
        test = self.get_test()
        user = self.request.user

        if user.role == User.Role.TEACHER:
            if test.created_by_id != user.pk:
                return Question.objects.none()
        elif test.status != Test.Status.PUBLISHED:
            return Question.objects.none()

        return Question.objects.filter(
            test=test, archived=False
        ).prefetch_related("options")

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAuthenticated(), IsTeacher()]
        return [IsAuthenticated()]

    def create(self, request, *args, **kwargs):
        test = self.get_test()

        if (
            request.user.role != User.Role.TEACHER
            or test.created_by_id != request.user.pk
        ):
            return Response(
                {"detail": "You cannot add questions to this test."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(test=test)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class QuestionDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = "question_id"

    def get_queryset(self):
        user = self.request.user
        queryset = Question.objects.filter(archived=False).select_related("test").prefetch_related(
            "options"
        )

        if user.role == User.Role.TEACHER:
            return queryset.filter(test__created_by=user)

        return queryset.filter(test__status=Test.Status.PUBLISHED)

    def get_permissions(self):
        if self.request.method in ["PUT", "PATCH", "DELETE"]:
            return [IsAuthenticated(), IsTeacher()]
        return [IsAuthenticated()]

    def perform_update(self, serializer):
        question = self.get_object()
        if question.test.created_by_id != self.request.user.pk:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "You cannot edit another teacher's question."
            )
        serializer.save()

    def perform_destroy(self, instance):
        if instance.test.created_by_id != self.request.user.pk:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied(
                "You cannot delete another teacher's question."
            )
        instance.archived = True
        instance.save(update_fields=["archived"])


# ---------- Starting a test attempt ----------

class StartAttemptView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    @transaction.atomic
    def post(self, request, test_id):
        test = get_object_or_404(Test.objects.select_for_update(), pk=test_id)
        attempts = TestAttempt.objects.filter(student=request.user, test=test)
        attempt = attempts.filter(status=TestAttempt.Status.IN_PROGRESS).order_by("-pk").first()
        if attempt:
            return Response(self.take_payload(attempt))

        if test.status != Test.Status.PUBLISHED:
            raise Http404
        if attempts.count() >= test.max_attempts:
            return Response({"detail": "You have used all available attempts."}, status=400)

        questions = snapshot_questions(test)
        if not questions:
            return Response({"detail": "This test has no questions yet."}, status=400)
        attempt = TestAttempt.objects.create(
            student=request.user,
            test=test,
            test_title=test.title,
            time_limit_minutes=test.time_limit_minutes,
            question_snapshot=questions,
        )
        return Response(self.take_payload(attempt), status=status.HTTP_201_CREATED)

    def take_payload(self, attempt):
        return {**TestAttemptSerializer(attempt).data, "questions": public_questions(attempt)}


# ---------- Answers in an attempt ----------

class AttemptAnswerListCreateView(generics.ListCreateAPIView):
    serializer_class = StudentAnswerSerializer
    permission_classes = [IsAuthenticated, IsStudent]

    def get_attempt(self, lock=False):
        queryset = TestAttempt.objects.select_for_update() if lock else TestAttempt.objects.all()
        return get_object_or_404(
            queryset,
            attempt_id=self.kwargs["attempt_id"],
            student=self.request.user,
        )

    def get_queryset(self):
        attempt = self.get_attempt()
        return StudentAnswer.objects.filter(
            attempt=attempt
        ).select_related("question", "selected_option")

    @transaction.atomic
    def create(self, request, *args, **kwargs):
        attempt = self.get_attempt(lock=True)

        if attempt.status != TestAttempt.Status.IN_PROGRESS:
            return Response(
                {"detail": "This attempt has already been submitted."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if attempt_deadline_passed(attempt):
            return Response(
                {"detail": "The time limit has expired. Submit the attempt to see your result."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # The attempt is taken from the URL, not trusted from the client.
        data = request.data.copy()
        data["attempt"] = attempt.pk

        serializer = self.get_serializer(data=data)
        serializer.is_valid(raise_exception=True)

        # Prevent duplicate answers for the same question in this attempt.
        question = serializer.validated_data["question"]
        if StudentAnswer.objects.filter(
            attempt=attempt,
            question=question,
        ).exists():
            return Response(
                {
                    "detail": (
                        "An answer for this question already exists. "
                        "Use PATCH to update it."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class AttemptAnswerDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = StudentAnswerSerializer
    permission_classes = [IsAuthenticated, IsStudent]
    lookup_field = "student_answer_id"

    def get_queryset(self):
        return StudentAnswer.objects.filter(
            attempt__student=self.request.user,
            attempt__attempt_id=self.kwargs["attempt_id"],
            attempt__status=TestAttempt.Status.IN_PROGRESS,
        )

    @transaction.atomic
    def update(self, request, *args, **kwargs):
        attempt = get_object_or_404(
            TestAttempt.objects.select_for_update(), pk=self.kwargs["attempt_id"],
            student=request.user, status=TestAttempt.Status.IN_PROGRESS,
        )
        answer = self.get_object()
        if attempt_deadline_passed(attempt):
            return Response(
                {"detail": "The time limit has expired. Submit the attempt to see your result."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = request.data.copy()
        data["attempt"] = answer.attempt_id
        data["question"] = answer.question_id

        serializer = self.get_serializer(
            answer,
            data=data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)

from .models import AnswerOption
from .serializers import AnswerOptionSerializer, TeacherAnswerOptionSerializer


class AnswerOptionListCreateView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]

    def get_question(self):
        return get_object_or_404(
            Question.objects.select_related("test"),
            question_id=self.kwargs["question_id"],
            archived=False,
        )

    def get_queryset(self):
        question = self.get_question()

        if self.request.user.role == User.Role.TEACHER:
            if question.test.created_by_id != self.request.user.pk:
                return AnswerOption.objects.none()
        elif question.test.status != Test.Status.PUBLISHED:
            return AnswerOption.objects.none()

        return AnswerOption.objects.filter(question=question)

    def get_serializer_class(self):
        if self.request.user.role == User.Role.TEACHER:
            return TeacherAnswerOptionSerializer

        return AnswerOptionSerializer

    def create(self, request, *args, **kwargs):
        question = self.get_question()

        if (
            request.user.role != User.Role.TEACHER
            or question.test.created_by_id != request.user.pk
        ):
            return Response(
                {"detail": "You do not have permission to add options."},
                status=status.HTTP_403_FORBIDDEN,
            )

        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(question=question)

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )
# ---------- Submitting a test ----------

class SubmitAttemptView(APIView):
    permission_classes = [IsAuthenticated, IsStudent]

    @transaction.atomic
    def post(self, request, attempt_id):
        serializer = SubmitAttemptSerializer(
            data={"attempt_id": attempt_id},
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)
        attempt = serializer.save()

        return Response(
            TestAttemptSerializer(attempt).data,
            status=status.HTTP_200_OK,
        )


# ---------- Viewing results ----------

class MyAttemptsView(generics.ListAPIView):
    serializer_class = TestAttemptSerializer
    permission_classes = [IsAuthenticated, IsStudent]

    def get_queryset(self):
        return TestAttempt.objects.filter(
            student=self.request.user
        ).select_related("student", "test").prefetch_related("answers").order_by("-started_at", "-pk")


class TeacherTestResultsView(generics.ListAPIView):
    serializer_class = TestAttemptSerializer
    permission_classes = [IsAuthenticated, IsTeacher]

    def get_queryset(self):
        test = get_object_or_404(
            Test,
            test_id=self.kwargs["test_id"],
            created_by=self.request.user,
        )

        return TestAttempt.objects.filter(
            test=test,
            status=TestAttempt.Status.SUBMITTED,
        ).select_related("student", "test").prefetch_related("answers").order_by("-started_at", "-pk")


def get_visible_attempt(user, attempt_id, lock=False):
    queryset = TestAttempt.objects.filter(pk=attempt_id, status=TestAttempt.Status.SUBMITTED)
    if user.role == User.Role.TEACHER:
        queryset = queryset.filter(test__created_by=user)
    else:
        queryset = queryset.filter(student=user)
    if lock:
        queryset = queryset.select_for_update()
    return get_object_or_404(queryset)


def attempt_review_payload(attempt):
    serialized = StudentAnswerSerializer(attempt.answers.all(), many=True).data
    by_question = {answer["question"]: answer for answer in serialized}
    return {
        **TestAttemptSerializer(attempt).data,
        "questions": public_questions(attempt),
        "answers": by_question,
    }


class AttemptReviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        return Response(attempt_review_payload(get_visible_attempt(request.user, attempt_id)))


class GradeAnswerView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    @transaction.atomic
    def patch(self, request, attempt_id, answer_id):
        attempt = get_visible_attempt(request.user, attempt_id, lock=True)
        answer = get_object_or_404(attempt.answers, pk=answer_id)
        question = next(
            (item for item in attempt.question_snapshot if item["question_id"] == answer.question_id),
            None,
        )
        if not question or question["question_type"] != Question.QuestionType.TEXT:
            return Response({"detail": "Only open answers can be graded manually."}, status=400)
        if not (answer.answer_text or "").strip():
            return Response({"detail": "There is no answer to grade."}, status=400)

        serializer = AnswerGradeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        answer.is_correct = serializer.validated_data["is_correct"]
        answer.points_awarded = question["points"] if answer.is_correct else 0
        answer.save(update_fields=["is_correct", "points_awarded"])
        update_score(attempt)
        attempt.save(update_fields=["score"])
        return Response(attempt_review_payload(attempt))


class StudyMaterialListView(generics.ListCreateAPIView):
    serializer_class = StudyMaterialSerializer
    parser_classes = [MultiPartParser, FormParser]
    queryset = StudyMaterial.objects.select_related("uploaded_by").order_by("-uploaded_at")

    def get_permissions(self):
        return [IsAuthenticated(), IsTeacher()] if self.request.method == "POST" else [IsAuthenticated()]

    def perform_create(self, serializer):
        serializer.save(uploaded_by=self.request.user)


class StudyMaterialDownloadView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, material_id):
        material = get_object_or_404(StudyMaterial, pk=material_id)
        try:
            file = material.file.open("rb")
        except FileNotFoundError as exc:
            raise Http404 from exc
        response = FileResponse(file, as_attachment=True, filename=material.original_name)
        response["X-Content-Type-Options"] = "nosniff"
        return response


# ---------- AI helpers for teachers ----------

class AIGenerateQuestionsView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    def post(self, request):
        topic = str(request.data.get("topic", "")).strip()
        difficulty = request.data.get("difficulty", "intermediate")
        if difficulty not in Test.Difficulty.values:
            difficulty = Test.Difficulty.INTERMEDIATE
        try:
            count = max(1, min(int(request.data.get("count", 5)), 10))
        except (TypeError, ValueError):
            count = 5
        if len(topic) < 3:
            return Response({"detail": "Enter a topic (at least 3 characters)."}, status=400)
        try:
            return Response({"questions": generate_questions(topic[:200], difficulty, count)})
        except AIError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)


class TeacherAdviceView(APIView):
    permission_classes = [IsAuthenticated, IsTeacher]

    def get(self, request, test_id):
        test = get_object_or_404(Test, test_id=test_id, created_by=request.user)
        attempts = test.attempts.filter(status=TestAttempt.Status.SUBMITTED)
        attempts_count = attempts.count()
        if attempts_count < 2:
            return Response(
                {"detail": "Not enough data yet: at least 2 submitted attempts are needed."},
                status=400,
            )
        scores = [float(score) for score in attempts.values_list("score", flat=True)]
        per_question = (
            StudentAnswer.objects.filter(attempt__in=attempts, is_correct__isnull=False)
            .values("question_id", "question__question_text")
            .annotate(total=Count("pk"), wrong=Count("pk", filter=Q(is_correct=False)))
        )
        question_stats = sorted(
            (
                {
                    "question": row["question__question_text"][:120],
                    "answered": row["total"],
                    "wrong_percent": round(100 * row["wrong"] / row["total"]) if row["total"] else 0,
                }
                for row in per_question
            ),
            key=lambda item: -item["wrong_percent"],
        )
        stats = {
            "test_title": test.title,
            "declared_difficulty": test.difficulty,
            "questions_in_test": test.questions.filter(archived=False).count(),
            "submitted_attempts": attempts_count,
            "average_score_percent": round(sum(scores) / len(scores), 1),
            "min_score": min(scores),
            "max_score": max(scores),
            "hardest_questions": question_stats[:5],
        }
        try:
            return Response({"advice": teacher_advice(stats), "stats": stats})
        except AIError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
