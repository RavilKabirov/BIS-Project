import { Component, inject, OnInit } from '@angular/core';
import { AuthService, Account } from './auth.service';
import { Message, TranslatePipe } from './i18n';
import { roleLabels } from './translations';
@Component({
    selector: 'app-accounts',
    standalone: true,
  imports: [TranslatePipe],
    templateUrl: './accounts.component.html',
    styleUrl: './accounts.component.css',
})
export class AccountsComponent implements OnInit {
    readonly roleLabels = roleLabels;
    private readonly auth = inject(AuthService);
    me: Account | null = null;
    accounts: Account[] = [];
    loading = true;
    error: Message = '';
    ngOnInit(): void {
        this.auth.currentAccount().subscribe({
            next: (user) => {
                this.me = user;
                this.loading = false;
                if (user.role === 'teacher') {
                    this.auth.accounts().subscribe({
                        next: (accounts) => (this.accounts = accounts),
                        error: () => (this.error = 'accountDirectoryFailed'),
                    });
                }
            },
            error: () => {
                this.error = 'sessionExpired';
                this.loading = false;
                this.auth.logout();
            },
        });
    }
    name(account: Account): string {
        return `${account.first_name} ${account.last_name}`.trim() || account.username;
    }
    initials(account: Account): string {
        return this.name(account)
            .split(/\s+/)
            .map((part) => part[0])
            .join('')
            .slice(0, 2)
            .toUpperCase();
    }
}
