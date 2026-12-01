import { Routes } from '@angular/router';
import { HomeComponent } from './home.component';
import { LoginComponent } from './login.component';
import { RegisterComponent } from './register.component';
import { AccountsComponent } from './accounts.component';
import { authGuard, roleGuard } from './auth.service';
import { TestsComponent } from './tests.component';
import { TakeTestComponent } from './take-test.component';
import { CreateTestComponent } from './create-test.component';
import { ForgotPasswordComponent } from './forgot-password.component';
import { ResetPasswordComponent } from './reset-password.component';
import { ChangePasswordComponent } from './change-password.component';
import { AchievementsComponent } from './achievements.component';
import { LevelAssessmentComponent } from './level-assessment.component';
import { AttemptsComponent } from './attempts.component';
import { AttemptDetailComponent } from './attempt-detail.component';
import { MaterialsComponent } from './materials.component';
export const routes: Routes = [
    { path: '', component: HomeComponent },
    { path: 'login', component: LoginComponent },
    { path: 'register', component: RegisterComponent },
    { path: 'forgot-password', component: ForgotPasswordComponent },
    { path: 'reset-password', component: ResetPasswordComponent },
    { path: 'account/change-password', component: ChangePasswordComponent, canActivate: [authGuard] },
    { path: 'accounts', component: AccountsComponent, canActivate: [authGuard] },
    { path: 'tests', component: TestsComponent, canActivate: [roleGuard('student')] },
    { path: 'achievements', component: AchievementsComponent, canActivate: [roleGuard('student')] },
    { path: 'level-assessment', component: LevelAssessmentComponent, canActivate: [roleGuard('student')] },
    { path: 'tests/:testId', component: TakeTestComponent, canActivate: [roleGuard('student')] },
    { path: 'teacher/tests', component: TestsComponent, canActivate: [roleGuard('teacher')] },
    { path: 'teacher/tests/create', component: CreateTestComponent, canActivate: [roleGuard('teacher')] },
    { path: 'teacher/tests/:testId/edit', component: CreateTestComponent, canActivate: [roleGuard('teacher')] },
    { path: 'teacher/tests/:testId/attempts', component: AttemptsComponent, canActivate: [roleGuard('teacher')] },
    { path: 'attempts', component: AttemptsComponent, canActivate: [roleGuard('student')] },
    { path: 'attempts/:attemptId', component: AttemptDetailComponent, canActivate: [authGuard] },
    { path: 'materials', component: MaterialsComponent, canActivate: [authGuard] },
    { path: '**', redirectTo: '' }
];
