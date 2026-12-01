import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { AuthService } from './auth.service';
import { TranslatePipe } from './i18n';
@Component({
    selector: 'app-home',
    standalone: true,
    imports: [TranslatePipe, RouterLink],
    templateUrl: './home.component.html',
    styleUrl: './home.component.css',
})
export class HomeComponent {
    readonly auth = inject(AuthService);
}
