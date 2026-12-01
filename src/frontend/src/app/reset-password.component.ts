import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { finalize, timeout } from 'rxjs';
import { apiMessage, firstError, Message, TranslatePipe } from './i18n';

@Component({
  selector: 'app-reset-password',
  standalone: true,
  imports: [TranslatePipe, ReactiveFormsModule, RouterLink],
  templateUrl: './reset-password.component.html',
  styleUrls: ['./login.component.css', './password-flow.component.css'],
})
export class ResetPasswordComponent {
  private readonly formBuilder = inject(FormBuilder);
  private readonly auth = inject(AuthService);
  private readonly route = inject(ActivatedRoute);

  readonly form = this.formBuilder.nonNullable.group({
    new_password: ['', [Validators.required, Validators.minLength(8)]],
    confirm_password: ['', Validators.required],
  });

  readonly uid = this.route.snapshot.queryParamMap.get('uid') ?? '';
  readonly token = this.route.snapshot.queryParamMap.get('token') ?? '';
  loading = false;
  complete = false;
  error: Message = '';

  submit(): void {
    if (this.loading) return;
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      this.error = this.form.controls.new_password.hasError('minlength')
        ? 'passwordTooShort'
        : 'enterAndConfirmPassword';
      return;
    }
    const { new_password, confirm_password } = this.form.getRawValue();
    if (new_password !== confirm_password) {
      this.error = 'passwordMismatch';
      return;
    }

    this.loading = true;
    this.error = '';
    this.auth.confirmPasswordReset({
      uid: this.uid,
      token: this.token,
      new_password,
      confirm_password,
    }).pipe(
      timeout({ first: 15000 }),
      finalize(() => this.loading = false),
    ).subscribe({
      next: () => {
        this.auth.logout();
        this.complete = true;
      },
      error: (response) => {
        this.error = response.name === 'TimeoutError'
          ? 'serverTimeout'
          : apiMessage(
              firstError(response.error, 'token', 'new_password', 'confirm_password', 'non_field_errors', 'detail'),
              firstError(response.error, 'new_password') ? 'weakPassword' : 'requestNewResetLink',
          );
      },
    });
  }

}
