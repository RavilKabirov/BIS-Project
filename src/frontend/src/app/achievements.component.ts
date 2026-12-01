import { Component, inject, OnInit } from '@angular/core';
import { AchievementSummary, AuthService } from './auth.service';
import { LocalDatePipe, Message, TranslatePipe } from './i18n';
import { achievementLabels } from './translations';

@Component({
  selector: 'app-achievements',
  standalone: true,
  imports: [TranslatePipe, LocalDatePipe],
  templateUrl: './achievements.component.html',
  styleUrl: './achievements.component.css',
})
export class AchievementsComponent implements OnInit {
  private readonly auth = inject(AuthService);
  readonly achievementLabels = achievementLabels;

  summary: AchievementSummary | null = null;
  loading = true;
  error: Message = '';

  ngOnInit(): void {
    this.auth.achievements().subscribe({
      next: (summary) => {
        this.summary = summary;
        this.loading = false;
      },
      error: () => {
        this.error = 'achievementLoadFailed';
        this.loading = false;
      },
    });
  }

  progressPercent(progress: number, target: number): number {
    return Math.min(100, Math.round((progress / target) * 100));
  }

}
