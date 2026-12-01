import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { apiMessage, Message, TranslatePipe } from './i18n';
@Component({
    selector: 'app-login',
    standalone: true,
    imports: [TranslatePipe, ReactiveFormsModule, RouterLink],
    templateUrl: './login.component.html',
  styleUrls: ['./login.component.css', './password-flow.component.css'],
})
export class LoginComponent {
    private readonly formBuilder = inject(FormBuilder);
    private readonly router = inject(Router);
    private readonly auth = inject(AuthService);
    readonly form = this.formBuilder.nonNullable.group({
        username: ['', Validators.required],
        password: ['', Validators.required],
    });
    error: Message = '';
    loading = false;
    submit(): void {
        if (this.form.invalid || this.loading)
            return;
        this.loading = true;
        this.error = '';
        const { username, password } = this.form.getRawValue();
        this.auth.login(username, password).subscribe({
            next: (user) => {
                this.router.navigate([
                    user.role === 'teacher' ? '/teacher/tests' : '/tests',
                ]);
            },
            error: (response) => {
                this.error =
                    apiMessage(response.error?.detail, 'loginFailed');
                this.loading = false;
            },
        });
    }
}
