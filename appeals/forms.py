from pathlib import Path

from django import forms
from django.conf import settings
from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

from .models import Appeal

CONSENT_VERSION = "demo-1.0"
IMAGE_FORMATS = {
    "image/jpeg": ("JPEG", ".jpg"),
    "image/png": ("PNG", ".png"),
    "image/webp": ("WEBP", ".webp"),
}
VIDEO_EXTENSIONS = {"video/mp4": ".mp4", "video/quicktime": ".mov"}
ATTACHMENT_EXTENSIONS = {
    **{mime: extension for mime, (_, extension) in IMAGE_FORMATS.items()},
    **VIDEO_EXTENSIONS,
}


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        if not data:
            return []
        single_clean = super().clean
        return [single_clean(item, initial) for item in data]


class AppealForm(forms.ModelForm):
    files = MultipleFileField(
        required=False, label="Прикрепить файлы",
        widget=MultipleFileInput(attrs={"accept": ",".join(ATTACHMENT_EXTENSIONS)}),
    )
    consent = forms.BooleanField(
        label="Подтверждаю, что использую тестовые данные", required=True,
        error_messages={"required": "Подтвердите использование тестовых данных."},
    )

    class Meta:
        model = Appeal
        fields = ["full_name", "phone", "email", "address", "message"]
        widgets = {
            "full_name": forms.TextInput(attrs={"placeholder": "Тестовый Пользователь"}),
            "phone": forms.TextInput(attrs={"placeholder": "+7 (000) 000-00-00"}),
            "email": forms.EmailInput(attrs={"placeholder": "demo@example.invalid"}),
            "address": forms.TextInput(attrs={"placeholder": "Тестовая улица, 1"}),
            "message": forms.Textarea(attrs={"rows": 5, "placeholder": "Опишите тестовое обращение"}),
        }

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        digits = "".join(char for char in phone if char.isdigit())
        if len(digits) != 11 or any(char not in "+0123456789 ()-" for char in phone):
            raise ValidationError("Укажите номер из 11 цифр.")
        return phone

    def clean_files(self):
        files = self.cleaned_data["files"]
        if len(files) > 5:
            raise ValidationError("Можно прикрепить не более 5 файлов.")
        for file in files:
            mime = file.content_type
            if mime not in ATTACHMENT_EXTENSIONS:
                raise ValidationError("Допустимы JPEG, PNG, WebP, MP4 и MOV.")
            if file.size > settings.MAX_ATTACHMENT_BYTES:
                raise ValidationError("Размер каждого файла — не более 10 МБ.")
            if mime in IMAGE_FORMATS:
                try:
                    with Image.open(file) as image:
                        if image.format != IMAGE_FORMATS[mime][0]:
                            raise ValidationError("Формат изображения не соответствует типу файла.")
                        image.verify()
                except (OSError, UnidentifiedImageError, Image.DecompressionBombError):
                    raise ValidationError("Не удалось прочитать изображение.")
                finally:
                    file.seek(0)
            elif Path(file.name).suffix.lower() != VIDEO_EXTENSIONS[mime]:
                raise ValidationError("Недопустимое расширение видеофайла.")
        return files
