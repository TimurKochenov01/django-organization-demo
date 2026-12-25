from django.conf import settings
from django.core.mail import EmailMessage


def send_appeal_email(appeal):
    """Build a notification using Django's email API.

    The portfolio settings use ConsoleEmailBackend; no real SMTP calls occur.
    Attachments stay on disk and are available from the local admin.
    """
    message = EmailMessage(
        subject=f"Демообращение #{appeal.pk}",
        body=f"Заявитель: {appeal.full_name}\n"
             f"Текст: {appeal.message}\n"
             f"Номер обращения: {appeal.pk}",
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[settings.APPEAL_RECIPIENT_EMAIL],
    )
    return message.send(fail_silently=False)
