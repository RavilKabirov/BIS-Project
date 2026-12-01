import { Component, inject, OnInit } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { Attempt, AuthService } from './auth.service';
import { apiMessage, LocalDatePipe, Message, TranslatePipe } from './i18n';

@Component({
    selector: 'app-attempts',
    standalone: true,
    imports: [TranslatePipe, LocalDatePipe, RouterLink],
    templateUrl: './attempts.component.html',
    styleUrl: './learning-records.css',
})
export class AttemptsComponent implements OnInit {
    private readonly auth = inject(AuthService);
    readonly testId = Number(inject(ActivatedRoute).snapshot.paramMap.get('testId'));
    attempts: Attempt[] = [];
    loading = true;
    error: Message = '';

    ngOnInit(): void {
        const request = this.testId ? this.auth.teacherAttempts(this.testId) : this.auth.myAttempts();
        request.subscribe({
            next: (attempts) => {
                this.attempts = attempts.filter((attempt) => attempt.status === 'submitted');
                this.loading = false;
            },
            error: (response) => {
                this.error = apiMessage(response.error?.detail, 'attemptListLoadFailed');
                this.loading = false;
            },
        });
    }
}
