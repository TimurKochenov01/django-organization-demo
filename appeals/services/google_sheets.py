"""Google Sheets-compatible row mapping and a local demo adapter."""
import json

from django.conf import settings

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def build_row(appeal):
    return [
        appeal.created_at.isoformat(), appeal.full_name, appeal.phone,
        appeal.email, appeal.address, appeal.message,
        ", ".join(json.loads(appeal.files)),
        appeal.consent_given, appeal.consent_text_version,
    ]


def append_appeal_to_sheet(appeal):
    """Simulate a spreadsheet append locally; never authorize against Google."""
    path = settings.DEMO_SHEET_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as stream:
        stream.write(json.dumps(build_row(appeal), ensure_ascii=False) + "\n")
    return f"demo-{appeal.pk}"


def append_to_google_sheet(appeal, *, spreadsheet_id, credentials_path):
    """Reference implementation; blocked in the public demo configuration."""
    if settings.DEMO_MODE:
        raise RuntimeError("External integrations are disabled in the portfolio demo.")
    import gspread
    from google.oauth2.service_account import Credentials

    credentials = Credentials.from_service_account_file(str(credentials_path), scopes=SCOPES)
    sheet = gspread.authorize(credentials).open_by_key(spreadsheet_id).sheet1
    result = sheet.append_row(build_row(appeal), value_input_option="RAW")
    return result.get("updates", {}).get("updatedRange", "")
