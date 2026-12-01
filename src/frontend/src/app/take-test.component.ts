import { Component, inject, OnDestroy, OnInit } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Observable } from 'rxjs';
import { catchError, concatMap, forkJoin, of, timer } from 'rxjs';
import { AuthService, Attempt, SavedAnswer, Question } from './auth.service';
import { apiMessage, Message, TranslatePipe } from './i18n';

interface AttemptDraft {
    selected: Record<number, number>;
    textAnswers: Record<number, string>;
}

@Component({
    selector: 'app-take-test',
    standalone: true,
    imports: [TranslatePipe, RouterLink],
    templateUrl: './take-test.component.html',
    styleUrl: './take-test.component.css',
})
export class TakeTestComponent implements OnInit, OnDestroy {
    private readonly route = inject(ActivatedRoute);
    private readonly auth = inject(AuthService);
    private timer?: ReturnType<typeof setInterval>;
    private readonly answerTimers = new Map<number, ReturnType<typeof setTimeout>>();
    private readonly savingQuestions = new Set<number>();

    test: (Attempt & { questions: Question[] }) | null = null;
    attempt: Attempt | null = null;
    result: Attempt | null = null;
    selected: Record<number, number> = {};
    textAnswers: Record<number, string> = {};
    saved: Record<number, SavedAnswer> = {};
    remainingSeconds = 0;
    loading = true;
    saving = false;
    error: Message = '';

    ngOnInit(): void {
        const testId = Number(this.route.snapshot.paramMap.get('testId'));
        this.auth.startAttempt(testId).pipe(
            concatMap((attempt) => {
                this.test = attempt;
                this.attempt = attempt;
                return this.auth.answers(attempt.attempt_id);
            }),
        ).subscribe({
            next: (answers) => {
                for (const answer of answers) {
                    this.saved[answer.question] = answer;
                    if (answer.selected_option) this.selected[answer.question] = answer.selected_option;
                    if (answer.answer_text) this.textAnswers[answer.question] = answer.answer_text;
                }

                // The server is the source of truth; local storage also preserves a
                // very recent edit if the browser closed before its autosave finished.
                const draft = this.readDraft();
                if (draft) {
                    Object.assign(this.selected, draft.selected);
                    Object.assign(this.textAnswers, draft.textAnswers);
                    this.persistDraft();
                }

                this.loading = false;
                this.startTimer();
                if (draft && this.remainingSeconds > 0) {
                    for (const question of this.test?.questions ?? []) {
                        this.scheduleAnswerSave(question.question_id, 0);
                    }
                }
            },
            error: (response) => {
                this.error = apiMessage(response.error?.detail, 'testOpenFailed');
                this.loading = false;
            },
        });
    }

    ngOnDestroy(): void {
        if (this.timer) clearInterval(this.timer);
        for (const timeout of this.answerTimers.values()) clearTimeout(timeout);
    }

    get formattedTime(): string {
        const minutes = Math.floor(this.remainingSeconds / 60).toString().padStart(2, '0');
        const seconds = (this.remainingSeconds % 60).toString().padStart(2, '0');
        return `${minutes}:${seconds}`;
    }

    choose(questionId: number, optionId: number): void {
        this.selected[questionId] = optionId;
        this.persistDraft();
        this.scheduleAnswerSave(questionId, 0);
    }

    writeText(questionId: number, event: Event): void {
        this.textAnswers[questionId] = (event.target as HTMLTextAreaElement).value;
        this.persistDraft();
        this.scheduleAnswerSave(questionId, 350);
    }

    submit(automatic = false): void {
        if (!this.test || !this.attempt || this.saving || this.result) return;
        automatic ||= this.remainingSeconds === 0;
        if (!automatic) {
            const unanswered = this.test.questions.find((question) => question.question_type === 'multiple_choice'
                ? !this.selected[question.question_id]
                : !this.textAnswers[question.question_id]?.trim());
            if (unanswered) {
                this.error = 'answerEveryQuestion';
                document.getElementById(`question-${unanswered.question_id}`)
                    ?.scrollIntoView({ behavior: 'smooth', block: 'center' });
                return;
            }
        }

        this.saving = true;
        this.error = '';
        for (const timeout of this.answerTimers.values()) clearTimeout(timeout);
        this.answerTimers.clear();

        const requests = this.test.questions
            .filter((question) => this.hasAnswer(question.question_id))
            .map((question) => this.persistAnswer(question.question_id));
        const saveAnswers = requests.length
            ? forkJoin(requests)
            : of([] as Array<SavedAnswer | null>);

        saveAnswers.pipe(
            // At timeout, the server may reject an autosave that arrived after the
            // deadline. Submit all answers already stored on the attempt regardless.
            catchError((response) => {
                if (automatic || this.remainingSeconds === 0) return of([] as Array<SavedAnswer | null>);
                throw response;
            }),
            concatMap(() => this.auth.submitAttempt(this.attempt!.attempt_id)),
        ).subscribe({
            next: (result) => {
                this.result = result;
                this.saving = false;
                this.clearDraft();
                if (this.timer) clearInterval(this.timer);
            },
            error: (response) => {
                this.error = apiMessage(response.error?.detail, 'testSubmitFailed');
                this.saving = false;
            },
        });
    }

    private startTimer(): void {
        if (!this.attempt || !this.test) return;
        const deadline = new Date(this.attempt.started_at).getTime()
            + this.test.time_limit_minutes * 60_000;
        const tick = () => {
            this.remainingSeconds = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
            if (this.remainingSeconds === 0) {
                if (this.timer) clearInterval(this.timer);
                this.submit(true);
            }
        };
        tick();
        if (this.remainingSeconds > 0) this.timer = setInterval(tick, 1000);
    }

    private scheduleAnswerSave(questionId: number, delay: number): void {
        if (this.saving || this.remainingSeconds === 0 || !this.hasAnswer(questionId)) return;
        const previous = this.answerTimers.get(questionId);
        if (previous) clearTimeout(previous);
        this.answerTimers.set(questionId, setTimeout(() => {
            this.answerTimers.delete(questionId);
            this.persistAnswer(questionId).subscribe({
                error: () => { this.error = 'autosaveFailed'; },
            });
        }, delay));
    }

    private persistAnswer(questionId: number): Observable<SavedAnswer | null> {
        if (!this.attempt) return of(null);
        const question = this.test?.questions.find((item) => item.question_id === questionId);
        if (!question || !this.hasAnswer(questionId)) return of(null);
        if (this.savingQuestions.has(questionId)) {
            return timer(50).pipe(concatMap(() => this.persistAnswer(questionId)));
        }

        this.savingQuestions.add(questionId);
        const optionId = this.selected[questionId] ?? null;
        const answerText = question.question_type === 'text' ? this.textAnswers[questionId] : null;
        const existing = this.saved[questionId];
        if (existing && existing.selected_option === optionId
            && (existing.answer_text ?? '') === (answerText?.trim() ?? '')) {
            this.savingQuestions.delete(questionId);
            return of(existing);
        }
        const request = existing
            ? this.auth.updateAnswer(this.attempt.attempt_id, existing.student_answer_id, optionId, answerText)
            : this.auth.saveAnswer(this.attempt.attempt_id, questionId, optionId, answerText);

        return request.pipe(
            concatMap((answer) => {
                this.saved[questionId] = answer;
                const changedDuringSave = (this.selected[questionId] ?? null) !== optionId
                    || (question.question_type === 'text' && this.textAnswers[questionId] !== answerText);
                this.savingQuestions.delete(questionId);
                return changedDuringSave ? this.persistAnswer(questionId) : of(answer);
            }),
            catchError((error): Observable<SavedAnswer | null> => {
                this.savingQuestions.delete(questionId);
                throw error;
            }),
        );
    }

    private hasAnswer(questionId: number): boolean {
        return this.selected[questionId] !== undefined
            || !!this.textAnswers[questionId]?.trim()
            || this.saved[questionId]?.answer_text !== null
                && this.saved[questionId]?.answer_text !== undefined;
    }

    private draftKey(): string {
        return `bis.attempt.${this.attempt?.attempt_id ?? 'pending'}`;
    }

    private readDraft(): AttemptDraft | null {
        if (!this.attempt) return null;
        try {
            const value = localStorage.getItem(this.draftKey());
            return value ? JSON.parse(value) as AttemptDraft : null;
        } catch {
            return null;
        }
    }

    private persistDraft(): void {
        if (!this.attempt) return;
        localStorage.setItem(this.draftKey(), JSON.stringify({
            selected: this.selected,
            textAnswers: this.textAnswers,
        } satisfies AttemptDraft));
    }

    private clearDraft(): void {
        if (this.attempt) localStorage.removeItem(this.draftKey());
    }
}
