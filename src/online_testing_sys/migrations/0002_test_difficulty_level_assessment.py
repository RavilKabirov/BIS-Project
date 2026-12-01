from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("online_testing_sys", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="test",
            name="difficulty",
            field=models.CharField(
                choices=[
                    ("beginner", "Beginner"),
                    ("intermediate", "Intermediate"),
                    ("advanced", "Advanced"),
                ],
                default="intermediate",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="proficiency_level",
            field=models.CharField(
                choices=[
                    ("unknown", "Not assessed"),
                    ("beginner", "Beginner"),
                    ("intermediate", "Intermediate"),
                    ("advanced", "Advanced"),
                ],
                default="unknown",
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="LevelAssessmentAttempt",
            fields=[
                ("attempt_id", models.AutoField(primary_key=True, serialize=False)),
                ("question_ids", models.JSONField(default=list)),
                ("started_at", models.DateTimeField(auto_now_add=True)),
                ("submitted_at", models.DateTimeField(blank=True, null=True)),
                ("score", models.PositiveSmallIntegerField(blank=True, null=True)),
                ("resulting_level", models.CharField(
                    blank=True,
                    choices=[
                        ("unknown", "Not assessed"),
                        ("beginner", "Beginner"),
                        ("intermediate", "Intermediate"),
                        ("advanced", "Advanced"),
                    ],
                    max_length=20,
                )),
                ("student", models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name="level_assessments",
                    to=settings.AUTH_USER_MODEL,
                )),
            ],
        ),
    ]
