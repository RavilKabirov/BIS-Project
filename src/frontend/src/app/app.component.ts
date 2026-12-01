import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive, RouterOutlet, } from '@angular/router';
import { AuthService } from './auth.service';
import { LocaleService, TranslatePipe } from './i18n';
@Component({
    selector: 'app-root',
    standalone: true,
    imports: [TranslatePipe, RouterOutlet, RouterLink, RouterLinkActive],
    templateUrl: './app.component.html',
})
export class AppComponent {
    readonly auth = inject(AuthService);
    readonly i18n = inject(LocaleService);
    private readonly router = inject(Router);
    logout(): void {
        this.auth.logout();
        this.router.navigate(['/']);
    }
}
