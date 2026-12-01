import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { Message, TranslatePipe } from './i18n';

@Component({
  selector: 'app-forgot-password',
  standalone: true,
  imports: [TranslatePipe, ReactiveFormsModule, RouterLink],
  templateUrl: './forgot-password.component.html',
  styleUrls: ['./login.component.css', './password-flow.component.css'],
})
export class ForgotPasswordComponent {
  private readonly formBuilder = inject(FormBuilder);
  private readonly auth = inject(AuthService);

  readonly form = this.formBuilder.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
  });

  loading = false;
  submitted = false;
  error: Message = '';

  submit(): void {
    if (this.form.invalid || this.loading) return;

    this.loading = true;
    this.error = '';

    this.auth.requestPasswordReset(this.form.controls.email.value).subscribe({
      next: () => {
        this.loading = false;
        this.submitted = true;
      },
      error: () => {
        this.loading = false;
        this.error = 'requestFailed';
      },
    });
  }
}
