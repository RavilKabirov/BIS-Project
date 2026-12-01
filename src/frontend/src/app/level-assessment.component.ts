import { Component, inject, OnInit } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService, LevelAssessment, TestItem } from './auth.service';
import { apiMessage, Message, TranslatePipe } from './i18n';
import { difficultyLabels } from './translations';

@Component({
    selector: 'app-level-assessment',
    standalone: true,
    imports: [TranslatePipe, RouterLink],
    templateUrl: './level-assessment.component.html',
    styleUrl: './level-assessment.component.css',
})
export class LevelAssessmentComponent implements OnInit {
    private readonly auth = inject(AuthService);
    readonly difficultyLabels = difficultyLabels;
    assessment: LevelAssessment | null = null;
    selected: Record<number, number> = {};
    result: { score: number; total: number; level: TestItem['difficulty'] } | null = null;
    loading = true;
    saving = false;
    error: Message = '';

    ngOnInit(): void {
        this.auth.levelAssessment().subscribe({
            next: (assessment) => {
                this.assessment = assessment;
                this.loading = false;
            },
            error: (response) => {
                this.error = apiMessage(response.error?.detail, 'placementLoadFailed');
                this.loading = false;
            },
        });
    }

    choose(questionId: number, optionId: number): void {
        this.selected[questionId] = optionId;
    }

    submit(): void {
        if (!this.assessment || this.saving || this.result) return;
        const missing = this.assessment.questions.find((question) => !this.selected[question.question_id]);
        if (missing) {
            this.error = 'placementMissingAnswers';
            document.getElementById(`level-question-${missing.question_id}`)
                ?.scrollIntoView({ behavior: 'smooth', block: 'center' });
            return;
        }

        this.saving = true;
        this.error = '';
        const answers = this.assessment.questions.map((question) => ({
            question_id: question.question_id,
            option_id: this.selected[question.question_id],
        }));
        this.auth.submitLevelAssessment(this.assessment.attempt_id, answers).subscribe({
            next: (result) => {
                this.result = result;
                this.saving = false;
                this.auth.currentAccount().subscribe({ error: () => { } });
            },
            error: (response) => {
                this.error = apiMessage(response.error?.detail, 'placementSubmitFailed');
                this.saving = false;
            },
        });
    }
}
