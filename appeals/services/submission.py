import json
import logging
from uuid import uuid4

from django.core.files.storage import default_storage
from django.db import transaction

from appeals.forms import ATTACHMENT_EXTENSIONS, CONSENT_VERSION
from .email_sender import send_appeal_email
from .google_sheets import append_appeal_to_sheet

logger = logging.getLogger(__name__)


def save_appeal(form):
    """Validate via the form, store attachments and record delivery outcomes."""
    appeal = form.save(commit=False)
    appeal.consent_given = True
    appeal.consent_text_version = CONSENT_VERSION
    paths = []
    try:
        with transaction.atomic():
            for file in form.cleaned_data["files"]:
                extension = ATTACHMENT_EXTENSIONS[file.content_type]
                paths.append(default_storage.save(f"appeals/{uuid4().hex}{extension}", file))
            appeal.files = json.dumps(paths)
            appeal.save()
    except Exception:
        for path in paths:
            default_storage.delete(path)
        raise

    try:
        appeal.email_sent = bool(send_appeal_email(appeal))
    except Exception:
        logger.exception("Local email notification failed for appeal %s", appeal.pk)

    try:
        appeal.sheet_row_id = append_appeal_to_sheet(appeal) or ""
    except Exception:
        logger.exception("Local sheet append failed for appeal %s", appeal.pk)

    appeal.save(update_fields=["email_sent", "sheet_row_id"])
    return appeal
