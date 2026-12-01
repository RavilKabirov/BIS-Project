import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders } from '@angular/common/http';
import { Router, CanActivateFn } from '@angular/router';
import { map, Observable, tap } from 'rxjs';
export interface Account {
    user_id: number;
    username: string;
    email: string;
    first_name: string;
    last_name: string;
    role: 'student' | 'teacher';
    proficiency_level: 'unknown' | 'beginner' | 'intermediate' | 'advanced';
}
export interface AnswerOption {
    option_id: number;
    question: number;
    option_text: string;
    is_correct?: boolean;
}
export interface Question {
    question_id: number;
    test: number;
    question_text: string;
    question_type: 'multiple_choice' | 'text';
    points: number;
    options: AnswerOption[];
}
export interface TestItem {
    test_id: number;
    title: string;
    description: string;
    created_by: Account;
    time_limit_minutes: number;
    max_attempts: number;
    difficulty: 'beginner' | 'intermediate' | 'advanced';
    status: 'draft' | 'published';
    questions: Question[];
}

export interface TestFilters {
    search: string;
    difficulty: TestItem['difficulty'] | '';
    status: TestItem['status'] | '';
}
export interface Attempt {
    attempt_id: number;
    test: number;
    test_title: string;
    started_at: string;
    submitted_at: string | null;
    time_limit_minutes: number;
    student: Account;
    pending_review: number;
    score: string;
    status: 'in_progress' | 'submitted';
}
export interface SavedAnswer {
    student_answer_id: number;
    attempt: number;
    question: number;
    selected_option: number | null;
    answer_text: string | null;
    is_correct: boolean | null;
    points_awarded: string;
}
export interface Achievement {
    code: string;
    title: string;
    description: string;
    icon: string;
    xp_reward: number;
    progress: number;
    target: number;
    unlocked: boolean;
    unlocked_at: string | null;
}
export interface AchievementSummary {
    xp_total: number;
    unlocked_count: number;
    total_count: number;
    achievements: Achievement[];
}
export interface LevelAssessmentQuestion {
    question_id: number;
    question_text: string;
    difficulty: 'beginner' | 'intermediate' | 'advanced';
    options: Array<{ option_id: number; option_text: string }>;
}
export interface LevelAssessment {
    attempt_id: number;
    questions: LevelAssessmentQuestion[];
}
export interface AttemptDetail extends Attempt {
    questions: Question[];
    answers: Record<number, SavedAnswer | undefined>;
}

export interface StudyMaterial {
    id: number;
    title: string;
    description: string;
    original_name: string;
    uploaded_by: string;
    uploaded_at: string;
}

export interface TestInput {
    title: string;
    description: string;
    difficulty: TestItem['difficulty'];
    time_limit_minutes: number;
    max_attempts: number;
    status: TestItem['status'];
    questions: Array<{
        question_text: string;
        question_type: Question['question_type'];
        points: number;
        options: Array<{ option_text: string; is_correct: boolean }>;
    }>;
}

const tokenKey = 'bis.token';
@Injectable({ providedIn: 'root' })
export class AuthService {
    private http = inject(HttpClient);
    constructor() {
        sessionStorage.removeItem('bis.credentials');
    }

    private get token(): string | null { return sessionStorage.getItem(tokenKey); }
    get isLoggedIn(): boolean { return !!this.token; }
    get user(): Account | null {
        const raw = sessionStorage.getItem('bis.user');
        return this.token && raw ? JSON.parse(raw) as Account : null;
    }
    headers(): HttpHeaders {
        return this.token ? new HttpHeaders({ Authorization: 'Token ' + this.token }) : new HttpHeaders();
    }
    login(username: string, password: string): Observable<Account> {
        return this.http.post<Account & { token: string }>('/api/auth/login/', { username, password }).pipe(
            map(({ token, ...user }) => {
                sessionStorage.setItem(tokenKey, token);
                sessionStorage.setItem('bis.user', JSON.stringify(user));
                return user;
            }),
        );
    }
  requestPasswordReset(email: string): Observable<{ detail: string }> {
    return this.http.post<{ detail: string }>('/api/auth/password-reset/', { email });
  }
  confirmPasswordReset(data: { uid: string; token: string; new_password: string; confirm_password: string }): Observable<{ detail: string }> {
    return this.http.post<{ detail: string }>('/api/auth/password-reset/confirm/', data);
  }
  changePassword(data: { current_password: string; new_password: string; confirm_password: string }): Observable<{ detail: string }> {
    return this.http.post<{ detail: string }>('/api/auth/password-change/', data, { headers: this.headers() });
  }
    register(data: {
        username: string;
        email: string;
        first_name: string;
        last_name: string;
        password: string;
        role: 'student' | 'teacher';
        teacher_code?: string;
    }): Observable<Account> {
        return this.http.post<Account>('/api/auth/register/', data);
    }
    logout(): void {
        if (this.token) {
            this.http.post('/api/auth/logout/', {}, { headers: this.headers() })
                .subscribe({ error: () => {} });
        }
        sessionStorage.removeItem(tokenKey);
        sessionStorage.removeItem('bis.user');
    }
    accounts(): Observable<Account[]> { return this.http.get<Account[]>('/api/accounts/', { headers: this.headers() }); }
    currentAccount(): Observable<Account> { return this.http.get<Account>('/api/accounts/me/', { headers: this.headers() }).pipe(tap(user => sessionStorage.setItem('bis.user', JSON.stringify(user)))); }
    achievements(): Observable<AchievementSummary> { return this.http.get<AchievementSummary>('/api/achievements/', { headers: this.headers() }); }
    levelAssessment(): Observable<LevelAssessment> { return this.http.get<LevelAssessment>('/api/level-assessment/', { headers: this.headers() }); }
    submitLevelAssessment(attemptId: number, answers: Array<{ question_id: number; option_id: number }>): Observable<{ score: number; total: number; level: 'beginner' | 'intermediate' | 'advanced'; level_label: string }> {
        return this.http.post<{ score: number; total: number; level: 'beginner' | 'intermediate' | 'advanced'; level_label: string }>('/api/level-assessment/', { attempt_id: attemptId, answers }, { headers: this.headers() });
    }
    aiGenerateQuestions(topic: string, difficulty: string, count: number): Observable<{ questions: { text: string; options: string[]; correct: number }[] }> {
        return this.http.post<{ questions: { text: string; options: string[]; correct: number }[] }>('/api/ai/generate-questions/', { topic, difficulty, count }, { headers: this.headers() });
    }
    aiTeacherAdvice(testId: number): Observable<{ advice: string }> {
        return this.http.get<{ advice: string }>(`/api/tests/${testId}/advice/`, { headers: this.headers() });
    }
    tests({ search, difficulty, status }: TestFilters): Observable<TestItem[]> {
        const params: Record<string, string> = {};
        if (search.trim()) params['search'] = search.trim();
        if (difficulty) params['difficulty'] = difficulty;
        if (status) params['status'] = status;
        return this.http.get<TestItem[]>('/api/tests/', { headers: this.headers(), params });
    }
    test(id: number): Observable<TestItem> { return this.http.get<TestItem>(`/api/tests/${id}/`, { headers: this.headers() }); }
    myAttempts(): Observable<Attempt[]> { return this.http.get<Attempt[]>('/api/my-attempts/', { headers: this.headers() }); }
    startAttempt(testId: number): Observable<Attempt & { questions: Question[] }> { return this.http.post<Attempt & { questions: Question[] }>(`/api/tests/${testId}/start/`, {}, { headers: this.headers() }); }
    answers(attemptId: number): Observable<SavedAnswer[]> { return this.http.get<SavedAnswer[]>(`/api/attempts/${attemptId}/answers/`, { headers: this.headers() }); }
    saveAnswer(attemptId: number, questionId: number, optionId: number | null, answerText: string | null): Observable<SavedAnswer> {
        const body: Record<string, unknown> = { question: questionId };
        if (optionId !== null)
            body['selected_option'] = optionId;
        if (answerText !== null)
            body['answer_text'] = answerText;
        return this.http.post<SavedAnswer>(`/api/attempts/${attemptId}/answers/`, body, { headers: this.headers() });
    }
    updateAnswer(attemptId: number, answerId: number, optionId: number | null, answerText: string | null): Observable<SavedAnswer> {
        const body: Record<string, unknown> = {};
        if (optionId !== null)
            body['selected_option'] = optionId;
        if (answerText !== null)
            body['answer_text'] = answerText;
        return this.http.patch<SavedAnswer>(`/api/attempts/${attemptId}/answers/${answerId}/`, body, { headers: this.headers() });
    }
    submitAttempt(attemptId: number): Observable<Attempt> { return this.http.post<Attempt>(`/api/attempts/${attemptId}/submit/`, {}, { headers: this.headers() }); }
    createTest(body: TestInput): Observable<TestItem> {
        return this.http.post<TestItem>('/api/tests/', body, { headers: this.headers() });
    }
    editTest(id: number, body: TestInput): Observable<TestItem> {
        return this.http.patch<TestItem>(`/api/tests/${id}/`, body, { headers: this.headers() });
    }
    teacherAttempts(testId: number): Observable<Attempt[]> {
        return this.http.get<Attempt[]>(`/api/tests/${testId}/results/`, { headers: this.headers() });
    }
    attemptDetail(id: number): Observable<AttemptDetail> {
        return this.http.get<AttemptDetail>(`/api/attempts/${id}/`, { headers: this.headers() });
    }
    gradeAnswer(attemptId: number, answerId: number, is_correct: boolean): Observable<AttemptDetail> {
        return this.http.patch<AttemptDetail>(`/api/attempts/${attemptId}/grade/${answerId}/`, { is_correct }, { headers: this.headers() });
    }
    materials(): Observable<StudyMaterial[]> {
        return this.http.get<StudyMaterial[]>('/api/materials/', { headers: this.headers() });
    }
    uploadMaterial(body: FormData): Observable<StudyMaterial> {
        return this.http.post<StudyMaterial>('/api/materials/', body, { headers: this.headers() });
    }
    downloadMaterial(id: number): Observable<Blob> {
        return this.http.get(`/api/materials/${id}/download/`, { headers: this.headers(), responseType: 'blob' });
    }
}
export const authGuard: CanActivateFn = () => {
    const auth = inject(AuthService);
    const router = inject(Router);
    return auth.isLoggedIn ? true : router.createUrlTree(['/login']);
};
export const roleGuard = (role: Account['role']): CanActivateFn => () => {
    const auth = inject(AuthService);
    const router = inject(Router);
    if (!auth.isLoggedIn)
        return router.createUrlTree(['/login']);
    return auth.user?.role === role ? true : router.createUrlTree([auth.user?.role === 'teacher' ? '/teacher/tests' : '/tests']);
};
