import { Component, inject, OnInit } from '@angular/core';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { finalize } from 'rxjs';
import { AuthService, StudyMaterial } from './auth.service';
import { apiMessage, firstError, LocalDatePipe, Message, TranslatePipe } from './i18n';

@Component({
    selector: 'app-materials',
    standalone: true,
    imports: [TranslatePipe, LocalDatePipe, ReactiveFormsModule],
    templateUrl: './materials.component.html',
    styleUrl: './learning-records.css',
})
export class MaterialsComponent implements OnInit {
    private readonly auth = inject(AuthService);
    readonly teacher = this.auth.user?.role === 'teacher';
    readonly form = inject(FormBuilder).nonNullable.group({
        title: ['', [Validators.required, Validators.maxLength(150)]],
        description: [''],
    });
    materials: StudyMaterial[] = [];
    loading = true;
    uploading = false;
    downloading: number | null = null;
    fileName = '';
    error: Message = '';
    private loaded = false;

    ngOnInit(): void {
        this.auth.materials().pipe(finalize(() => this.loading = false)).subscribe({
            next: (materials) => {
                this.materials = materials;
                this.loaded = true;
            },
            error: () => this.error = 'materialsLoadFailed',
        });
    }

    upload(input: HTMLInputElement): void {
        if (this.uploading) return;
        const file = input.files?.[0];
        if (this.form.invalid || !file) {
            this.error = 'titleAndFile';
            return;
        }

        const { title, description } = this.form.getRawValue();
        const body = new FormData();
        body.set('file', file);
        body.set('title', title);
        body.set('description', description);
        this.uploading = true;
        this.error = '';
        this.auth.uploadMaterial(body).pipe(finalize(() => this.uploading = false)).subscribe({
            next: (material) => {
                this.materials = [material, ...this.materials];
                this.form.reset();
                input.value = '';
                this.fileName = '';
            },
            error: (response) => {
                this.error = apiMessage(firstError(response.error, 'file', 'title', 'detail'), 'fileUploadFailed');
            },
        });
    }

    get showEmptyState(): boolean {
        return this.loaded && !this.materials.length;
    }

    download(material: StudyMaterial): void {
        if (this.downloading !== null) return;
        this.downloading = material.id;
        this.error = '';
        this.auth.downloadMaterial(material.id).pipe(finalize(() => this.downloading = null)).subscribe({
            next: (file) => {
                const url = URL.createObjectURL(file);
                const link = document.createElement('a');
                link.href = url;
                link.download = material.original_name;
                link.click();
                setTimeout(() => URL.revokeObjectURL(url), 1000);
            },
            error: () => this.error = 'fileDownloadFailed',
        });
    }
}
