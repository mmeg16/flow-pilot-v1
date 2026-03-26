from __future__ import annotations

import logging
from typing import Any

from app.config import Settings
from app.db import Database, OPERATION_COLUMNS


LOGGER = logging.getLogger(__name__)
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class SheetsService:
    def __init__(self, settings: Settings, db: Database) -> None:
        self.settings = settings
        self.db = db
        self._client = None
        self._worksheet = None
        self._log_configuration()

    def enabled(self) -> bool:
        return bool(
            self.settings.sheets_enabled
            and self.settings.google_sheets_spreadsheet_id
            and self.settings.google_sheets_oauth_client_file
        )

    def _log_configuration(self) -> None:
        client_file = self.settings.google_sheets_oauth_client_file
        if not self.settings.sheets_enabled:
            LOGGER.info("Google Sheets sync is disabled.")
            return

        if not self.settings.google_sheets_spreadsheet_id:
            LOGGER.info("Google Sheets sync is enabled but no spreadsheet ID is configured.")
            return

        if client_file is None:
            LOGGER.info("Google Sheets sync is enabled but no OAuth client file is configured.")
            return

        LOGGER.info(
            "Google Sheets OAuth client file resolved to: %s | found=%s",
            client_file,
            client_file.exists(),
        )

    def sync_reference(self, reference_id: str) -> bool:
        if not self.enabled():
            LOGGER.info("Google Sheets sync skipped for %s because the integration is not configured.", reference_id)
            return False

        row = self.db.get_operational_record(reference_id)
        if not row:
            LOGGER.warning("Google Sheets sync skipped because reference %s was not found locally.", reference_id)
            return False

        try:
            worksheet = self._get_worksheet()
            row_values = self._row_values(row)
            row_index = self._find_reference_row(worksheet, reference_id)
            if row_index:
                worksheet.update(f"A{row_index}:J{row_index}", [row_values])
                LOGGER.info("Updated Google Sheets row for %s.", reference_id)
            else:
                worksheet.append_row(row_values, value_input_option="USER_ENTERED")
                LOGGER.info("Appended Google Sheets row for %s.", reference_id)
            return True
        except Exception as exc:  # noqa: BLE001
            LOGGER.warning("Google Sheets sync failed for %s: %s", reference_id, exc)
            return False

    def _get_worksheet(self) -> Any:
        if self._worksheet is not None:
            return self._worksheet

        try:
            import gspread
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("gspread is not installed.") from exc

        credentials = self._get_credentials()
        client = gspread.authorize(credentials)
        spreadsheet = client.open_by_key(self.settings.google_sheets_spreadsheet_id)
        worksheet_name = self.settings.google_sheets_worksheet_name
        try:
            worksheet = spreadsheet.worksheet(worksheet_name)
        except gspread.WorksheetNotFound:
            worksheet = spreadsheet.add_worksheet(title=worksheet_name, rows=1000, cols=len(OPERATION_COLUMNS))

        header_row = worksheet.row_values(1)
        if header_row[: len(OPERATION_COLUMNS)] != list(OPERATION_COLUMNS):
            worksheet.update("A1:J1", [list(OPERATION_COLUMNS)])

        self._worksheet = worksheet
        return worksheet

    def _get_credentials(self) -> Any:
        try:
            from google.auth.transport.requests import Request
            from google.oauth2.credentials import Credentials
            from google_auth_oauthlib.flow import InstalledAppFlow
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError("Google OAuth dependencies are not installed.") from exc

        token_file = self.settings.google_sheets_oauth_token_file
        if token_file is None:
            raise RuntimeError("GOOGLE_SHEETS_OAUTH_TOKEN_FILE is not configured.")

        credentials = None
        if token_file.exists():
            credentials = Credentials.from_authorized_user_file(str(token_file), SCOPES)

        if credentials and credentials.valid:
            return credentials

        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        else:
            client_file = self.settings.google_sheets_oauth_client_file
            if client_file is None or not client_file.exists():
                raise RuntimeError(f"Google OAuth client file is not available at: {client_file}")
            flow = InstalledAppFlow.from_client_secrets_file(str(client_file), SCOPES)
            credentials = flow.run_local_server(port=0)

        token_file.parent.mkdir(parents=True, exist_ok=True)
        token_file.write_text(credentials.to_json(), encoding="utf-8")
        return credentials

    @staticmethod
    def _row_values(row: Any) -> list[str]:
        return [str(row[column] or "") for column in OPERATION_COLUMNS]

    @staticmethod
    def _find_reference_row(worksheet: Any, reference_id: str) -> int | None:
        reference_values = worksheet.col_values(3)
        for index, value in enumerate(reference_values[1:], start=2):
            if value == reference_id:
                return index
        return None
