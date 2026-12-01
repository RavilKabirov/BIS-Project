
from django.urls import path

from .views import (
    api_login,
    api_logout,
    api_register,
    password_reset_request,
    password_reset_confirm,
    password_change,
    AccountListView,
    CurrentAccountView,
    StudentAchievementsView,
    StudentLevelAssessmentView,
    TestListCreateView,
    TestDetailView,
    QuestionListCreateView,
    QuestionDetailView,
    AnswerOptionListCreateView,
    StartAttemptView,
    AttemptAnswerListCreateView,
    AttemptAnswerDetailView,
    SubmitAttemptView,
    MyAttemptsView,
    TeacherTestResultsView,
    AIGenerateQuestionsView,
    TeacherAdviceView,
    AttemptReviewView,
    GradeAnswerView,
    StudyMaterialListView,
    StudyMaterialDownloadView,
)

urlpatterns = [
    path("auth/logout/", api_logout, name="api-logout"),
    path("attempts/<int:attempt_id>/", AttemptReviewView.as_view(), name="attempt-review"),
    path("attempts/<int:attempt_id>/grade/<int:answer_id>/", GradeAnswerView.as_view(), name="grade-answer"),
    path("materials/", StudyMaterialListView.as_view(), name="materials"),
    path("materials/<int:material_id>/download/", StudyMaterialDownloadView.as_view(), name="material-download"),
    path("auth/login/", api_login, name="api-login"),
    path("auth/register/", api_register, name="api-register"),
    path("auth/password-reset/", password_reset_request, name="password-reset-request"),
    path("auth/password-reset/confirm/", password_reset_confirm, name="password-reset-confirm"),
    path("auth/password-change/", password_change, name="password-change"),
    path("accounts/", AccountListView.as_view(), name="account-list"),
    path("accounts/me/", CurrentAccountView.as_view(), name="current-account"),
    path("achievements/", StudentAchievementsView.as_view(), name="student-achievements"),
    path("level-assessment/", StudentLevelAssessmentView.as_view(), name="student-level-assessment"),
    # Tests
    path("tests/", TestListCreateView.as_view(), name="test-list"),
    path(
        "tests/<int:test_id>/",
        TestDetailView.as_view(),
        name="test-detail",
    ),

    # Questions
    path(
        "tests/<int:test_id>/questions/",
        QuestionListCreateView.as_view(),
        name="question-list",
    ),
    path(
        "questions/<int:question_id>/",
        QuestionDetailView.as_view(),
        name="question-detail",
    ),

    # Answer options
    path(
        "questions/<int:question_id>/options/",
        AnswerOptionListCreateView.as_view(),
        name="option-list",
    ),

    # Student attempts and answers
    path(
        "tests/<int:test_id>/start/",
        StartAttemptView.as_view(),
        name="start-attempt",
    ),
    path(
        "attempts/<int:attempt_id>/answers/",
        AttemptAnswerListCreateView.as_view(),
        name="attempt-answers",
    ),
    path(
        "attempts/<int:attempt_id>/answers/<int:student_answer_id>/",
        AttemptAnswerDetailView.as_view(),
        name="attempt-answer-detail",
    ),
    path(
        "attempts/<int:attempt_id>/submit/",
        SubmitAttemptView.as_view(),
        name="submit-attempt",
    ),

    # Results
    path(
        "my-attempts/",
        MyAttemptsView.as_view(),
        name="my-attempts",
    ),
    path(
        "tests/<int:test_id>/results/",
        TeacherTestResultsView.as_view(),
        name="teacher-test-results",
    ),

    # AI for teachers
    path("ai/generate-questions/", AIGenerateQuestionsView.as_view(), name="ai-generate-questions"),
    path("tests/<int:test_id>/advice/", TeacherAdviceView.as_view(), name="teacher-advice"),
]
