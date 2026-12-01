import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { apiMessage, Message, TranslatePipe } from './i18n';
@Component({
    selector: 'app-register',
    standalone: true,
    imports: [TranslatePipe, ReactiveFormsModule, RouterLink],
    templateUrl: './register.component.html',
    styleUrl: './register.component.css',
})
export class RegisterComponent {
    private readonly formBuilder = inject(FormBuilder);
    private readonly router = inject(Router);
    private readonly auth = inject(AuthService);
    readonly form = this.formBuilder.nonNullable.group({
        first_name: ['', Validators.required],
        last_name: ['', Validators.required],
        username: ['', [Validators.required, Validators.minLength(3)]],
        email: ['', [Validators.required, Validators.email]],
        password: ['', [Validators.required, Validators.minLength(8)]],
        confirmPassword: ['', Validators.required],
        role: ['student' as 'student' | 'teacher'],
        teacher_code: [''],
    });
    error: Message = '';
    loading = false;
    submit(): void {
        if (this.form.invalid || this.loading)
            return;
        const { confirmPassword, ...account } = this.form.getRawValue();
        if (account.password !== confirmPassword) {
            this.error = 'passwordMismatch';
            return;
        }
        this.loading = true;
        this.error = '';
        this.auth.register(account).subscribe({
            next: (created) => {
                this.auth.login(account.username, account.password).subscribe({
                    next: () => this.router.navigate([created.role === 'teacher' ? '/teacher/tests' : '/tests']),
                    error: () => {
                        this.loading = false;
                        this.error = 'accountCreated';
                        this.router.navigate(['/login']);
                    },
                });
            },
            error: (response) => {
                this.loading = false;
                this.error = this.describeError(response.error);
            },
        });
    }
    private describeError(errors: Record<string, unknown> | null): Message {
        if (errors?.username)
            return 'usernameInvalid';
        if (errors?.email)
            return 'emailInvalid';
        if (errors?.password)
            return 'passwordTooShort';
        if (errors?.teacher_code)
            return 'teacherCodeInvalid';
        if (errors?.role)
            return 'chooseRole';
        return apiMessage(errors?.detail, 'registrationFailed');
    }
}
