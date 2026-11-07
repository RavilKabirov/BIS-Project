import { DOCUMENT } from '@angular/common';
import { inject, Injectable, Pipe, PipeTransform, signal } from '@angular/core';
import { Title } from '@angular/platform-browser';
import { Locale, locales, MessageKey, translations } from './translations';

export type Message = MessageKey | '' | { key: MessageKey; detail: string };

const localeKey = 'bis.locale';
const apiMessages: Partial<Record<string, MessageKey>> = {
    'Invalid username or password.': 'invalidLogin',
    'Current password is incorrect.': 'incorrectCurrentPassword',
    'Passwords do not match.': 'passwordMismatch',
    'This reset link is invalid or has expired.': 'invalidResetLink',
    'You have used all available attempts.': 'testNoAttempts',
    'This test has no questions yet.': 'testNoQuestions',
    'This attempt has already been submitted.': 'attemptAlreadySubmitted',
    'The time limit has expired. Submit the attempt to see your result.': 'timeExpired',
    'Only open answers can be graded manually.': 'onlyOpenAnswers',
    'There is no answer to grade.': 'noAnswerToGrade',
    'Not enough data yet: at least 2 submitted attempts are needed.': 'notEnoughAdviceData',
    'Enter a topic (at least 3 characters).': 'topicTooShort',
    'The file must be 20 MB or smaller.': 'fileTooLarge',
};

export function apiMessage(detail: unknown, fallback: MessageKey): Message {
    if (typeof detail !== 'string' || !detail) return fallback;
    if (Object.hasOwn(apiMessages, detail)) return apiMessages[detail] ?? fallback;
    if (detail.startsWith('The level check needs ')) {
        return { key: 'placementMissingPool', detail };
    }
    if (detail.startsWith('File extension ') && detail.includes('Allowed extensions are:')) {
        return { key: 'fileKindInvalid', detail };
    }
    return { key: fallback, detail };
}

export function firstError(payload: unknown, ...fields: string[]): string | undefined {
    if (!payload || typeof payload !== 'object') return undefined;
    const errors = payload as Record<string, unknown>;
    for (const field of fields) {
        const value = errors[field];
        const message = Array.isArray(value) ? value[0] : value;
        if (typeof message === 'string' && message) return message;
    }
    return undefined;
}

@Injectable({ providedIn: 'root' })
export class LocaleService {
    private readonly document = inject(DOCUMENT);
    private readonly title = inject(Title);
    private readonly currentLocale = signal<Locale>('en');
    readonly locale = this.currentLocale.asReadonly();

    constructor() {
        try {
            this.setLocale(this.document.defaultView?.localStorage.getItem(localeKey));
        } catch {
            // The current language still works when browser storage is blocked.
        }
    }

    setLocale(value: string | null | undefined): void {
        const locale = locales.find((candidate) => candidate === value);
        if (!locale) return;

        this.currentLocale.set(locale);
        this.document.documentElement.lang = locale;
        this.title.setTitle(this.text('documentTitle'));
        try {
            this.document.defaultView?.localStorage.setItem(localeKey, locale);
        } catch {
            // Persistence is optional in private or storage-restricted contexts.
        }
    }

    text(message: Message, ...values: (string | number)[]): string {
        if (!message) return '';
        const locale = this.locale();
        if (typeof message === 'object' && locale === 'en') return message.detail;
        const key = typeof message === 'string' ? message : message.key;
        return translations[key][locales.indexOf(locale)].replace(/\{(\d+)\}/g,
            (placeholder, index) => values[Number(index)]?.toString() ?? placeholder);
    }
}

@Pipe({ name: 't', standalone: true, pure: false })
export class TranslatePipe implements PipeTransform {
    private readonly i18n = inject(LocaleService);

    transform(message: Message, ...values: (string | number)[]): string {
        return this.i18n.text(message, ...values);
    }
}

const dateOptions = {
    date: { dateStyle: 'medium' },
    dateTime: { dateStyle: 'medium', timeStyle: 'medium' },
} as const satisfies Record<string, Intl.DateTimeFormatOptions>;

@Pipe({ name: 'localDate', standalone: true, pure: false })
export class LocalDatePipe implements PipeTransform {
    private readonly i18n = inject(LocaleService);
    private readonly formatters = new Map<string, Intl.DateTimeFormat>();

    transform(value: string | null, style: keyof typeof dateOptions = 'date'): string {
        if (!value) return '';

        const locale = this.i18n.locale();
        const key = locale + style;
        let formatter = this.formatters.get(key);
        if (!formatter) {
            formatter = new Intl.DateTimeFormat(locale, dateOptions[style]);
            this.formatters.set(key, formatter);
        }
        return formatter.format(new Date(value));
    }
}
