from dataclasses import dataclass

from django.utils import timezone

from .models import TestAttempt


@dataclass(frozen=True)
class AchievementRule:
    code: str
    title: str
    description: str
    icon: str
    xp_reward: int
    target: int


ACHIEVEMENTS = (
    AchievementRule(
        "first_steps", "First Steps", "Complete your first test.", "🌱", 25, 1
    ),
    AchievementRule(
        "perfect_score", "Perfect Score", "Earn 100% on a test.", "💯", 50, 1
    ),
    AchievementRule(
        "triple_perfect", "Triple Perfect", "Earn 100% on three tests.", "✨", 100, 3
    ),
    AchievementRule(
        "steady_learner", "Steady Learner", "Complete three tests.", "📘", 40, 3
    ),
    AchievementRule(
        "dedicated", "Dedicated", "Complete five tests.", "🏅", 75, 5
    ),
    AchievementRule(
        "double_digits", "Double Digits", "Complete ten tests.", "🔟", 150, 10
    ),
    AchievementRule(
        "high_achiever", "High Achiever", "Score 80% or more on five tests.", "⭐", 100, 5
    ),
    AchievementRule(
        "question_collector", "Question Collector", "Answer 25 questions.", "🧩", 50, 25
    ),
    AchievementRule(
        "quiz_marathon", "Quiz Marathon", "Answer 50 questions.", "🏃", 100, 50
    ),
    AchievementRule(
        "three_day_streak", "Three-Day Streak", "Complete tests on three days in a row.", "🔥", 100, 3
    ),
)


def _milestone_time(attempts, target, qualifies=lambda attempt: True):
    qualifying = [attempt for attempt in attempts if qualifies(attempt)]
    if len(qualifying) < target:
        return len(qualifying), None
    return target, qualifying[target - 1].submitted_at


def _question_milestone(attempts, target):
    answered = 0
    for attempt in attempts:
        answered += len(attempt.answers.all())
        if answered >= target:
            return target, attempt.submitted_at
    return answered, None


def _streak_milestone(attempts, target=3):
    attempts_by_day = {}
    for attempt in attempts:
        day = timezone.localtime(attempt.submitted_at).date()
        attempts_by_day.setdefault(day, attempt.submitted_at)

    days = sorted(attempts_by_day)
    longest_streak = 0
    streak = 0
    previous_day = None
    unlocked_at = None

    for day in days:
        if previous_day is not None and (day - previous_day).days == 1:
            streak += 1
        else:
            streak = 1
        longest_streak = max(longest_streak, streak)
        if streak == target and unlocked_at is None:
            unlocked_at = attempts_by_day[day]
        previous_day = day

    return min(longest_streak, target), unlocked_at


def get_student_achievements(student):
    attempts = list(
        TestAttempt.objects.filter(
            student=student,
            status=TestAttempt.Status.SUBMITTED,
            submitted_at__isnull=False,
        )
        .prefetch_related("answers")
        .order_by("submitted_at", "attempt_id")
    )

    perfect = lambda attempt: float(attempt.score) >= 100
    high_score = lambda attempt: float(attempt.score) >= 80

    progress = {
        "first_steps": _milestone_time(attempts, 1),
        "perfect_score": _milestone_time(attempts, 1, perfect),
        "triple_perfect": _milestone_time(attempts, 3, perfect),
        "steady_learner": _milestone_time(attempts, 3),
        "dedicated": _milestone_time(attempts, 5),
        "double_digits": _milestone_time(attempts, 10),
        "high_achiever": _milestone_time(attempts, 5, high_score),
        "question_collector": _question_milestone(attempts, 25),
        "quiz_marathon": _question_milestone(attempts, 50),
        "three_day_streak": _streak_milestone(attempts),
    }

    achievements = []
    for rule in ACHIEVEMENTS:
        current, unlocked_at = progress[rule.code]
        unlocked = unlocked_at is not None
        achievements.append({
            "code": rule.code,
            "title": rule.title,
            "description": rule.description,
            "icon": rule.icon,
            "xp_reward": rule.xp_reward,
            "progress": min(current, rule.target),
            "target": rule.target,
            "unlocked": unlocked,
            "unlocked_at": unlocked_at,
        })

    unlocked_count = sum(item["unlocked"] for item in achievements)
    return {
        "xp_total": sum(item["xp_reward"] for item in achievements if item["unlocked"]),
        "unlocked_count": unlocked_count,
        "total_count": len(achievements),
        "achievements": achievements,
    }
