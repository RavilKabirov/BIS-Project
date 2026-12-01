import { Component, DestroyRef, inject, OnInit } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormBuilder, ReactiveFormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { catchError, of, startWith, switchMap, timer } from 'rxjs';
import { AuthService, Attempt, TestFilters, TestItem } from './auth.service';
import { apiMessage, Message, TranslatePipe } from './i18n';
import { difficultyLabels, proficiencyLabels, statusLabels } from './translations';

const emptyFilters: TestFilters = { search: '', difficulty: '', status: '' };

@Component({
    selector: 'app-tests',
    standalone: true,
    imports: [ReactiveFormsModule, RouterLink, TranslatePipe],
    templateUrl: './tests.component.html',
    styleUrl: './tests.component.css',
})
export class TestsComponent implements OnInit {
    private readonly auth = inject(AuthService);
    private readonly destroyRef = inject(DestroyRef);
    readonly isTeacher = this.auth.user?.role === 'teacher';
    readonly filters = inject(FormBuilder).nonNullable.group({
        search: emptyFilters.search,
        difficulty: emptyFilters.difficulty,
        status: emptyFilters.status,
    });
    readonly difficulties = Object.keys(difficultyLabels) as TestItem['difficulty'][];
    readonly statuses = Object.keys(statusLabels) as TestItem['status'][];
    readonly difficultyLabels = difficultyLabels;
    readonly statusLabels = statusLabels;
    readonly proficiencyLabels = proficiencyLabels;
    tests: TestItem[] = [];
    attempts: Attempt[] = [];
    attemptsLoaded = false;
    proficiencyLevel = this.auth.user?.proficiency_level ?? 'unknown';
    loading = true;
    error: Message = '';
    attemptsError: Message = '';
    advice: Record<number, string> = {};
    adviceErrors: Record<number, Message> = {};
    adviceLoading: Record<number, boolean> = {};

    ngOnInit(): void {
        if (!this.isTeacher) {
            this.auth.currentAccount().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
                next: (account) => this.proficiencyLevel = account.proficiency_level,
                error: () => {},
            });
            this.auth.myAttempts().pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
                next: (attempts) => {
                    this.attempts = attempts;
                    this.attemptsLoaded = true;
                },
                error: () => this.attemptsError = 'attemptsUnavailable',
            });
        }

        this.filters.valueChanges.pipe(
            startWith(null),
            switchMap((change) => {
                const filters = this.filters.getRawValue();
                this.loading = true;
                this.error = '';
                // Cancel the previous request immediately, including during the typing delay.
                return timer(change ? 250 : 0).pipe(
                    switchMap(() => this.auth.tests(filters)),
                    catchError((response) => {
                        this.error = apiMessage(response.error?.detail, 'testsUnavailable');
                        return of([]);
                    }),
                );
            }),
            takeUntilDestroyed(this.destroyRef),
        ).subscribe((tests) => {
            this.tests = tests;
            this.loading = false;
        });
    }

    get filtersActive(): boolean {
        const { search, difficulty, status } = this.filters.getRawValue();
        return Boolean(search.trim() || difficulty || status);
    }

    clearFilters(): void {
        this.filters.reset();
    }

    getAdvice(testId: number): void {
        if (this.adviceLoading[testId]) return;
        this.adviceLoading[testId] = true;
        this.adviceErrors[testId] = '';
        this.auth.aiTeacherAdvice(testId).pipe(takeUntilDestroyed(this.destroyRef)).subscribe({
            next: (res) => {
                this.advice[testId] = res.advice;
                this.adviceLoading[testId] = false;
            },
            error: (response) => {
                delete this.advice[testId];
                this.adviceErrors[testId] = apiMessage(response.error?.detail, 'adviceUnavailable');
                this.adviceLoading[testId] = false;
            },
        });
    }

    attemptsUsed(testId: number): number {
        return this.attempts.filter((attempt) => attempt.test === testId && attempt.status === 'submitted').length;
    }

    canResume(testId: number): boolean {
        return this.attempts.some((attempt) => attempt.test === testId && attempt.status === 'in_progress');
    }
}
