import { Component, inject } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { apiMessage, firstError, Message, TranslatePipe } from './i18n';

@Component({
  selector: 'app-change-password',
  standalone: true,
  imports: [TranslatePipe, ReactiveFormsModule, RouterLink],
  templateUrl: './change-password.component.html',
  styleUrls: ['./login.component.css', './password-flow.component.css'],
})
export class ChangePasswordComponent {
  private readonly formBuilder = inject(FormBuilder);
  private readonly auth = inject(AuthService);

  readonly form = this.formBuilder.nonNullable.group({
    current_password: ['', Validators.required],
    new_password: ['', [Validators.required, Validators.minLength(8)]],
    confirm_password: ['', Validators.required],
  });

  loading = false;
  complete = false;
  error: Message = '';

  submit(): void {
    if (this.form.invalid || this.loading) return;
    const { new_password, confirm_password } = this.form.getRawValue();
    if (new_password !== confirm_password) {
      this.error = 'newPasswordsMismatch';
      return;
    }

    this.loading = true;
    this.error = '';
    this.auth.changePassword(this.form.getRawValue()).subscribe({
      next: () => {
        this.auth.logout();
        this.loading = false;
        this.complete = true;
      },
      error: (response) => {
        this.loading = false;
        this.error = apiMessage(
          firstError(response.error, 'current_password', 'new_password', 'confirm_password', 'detail'),
          firstError(response.error, 'new_password') ? 'weakPassword' : 'passwordChangeFailed',
        );
      },
    });
  }

}
