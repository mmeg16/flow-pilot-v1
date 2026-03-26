from __future__ import annotations

import uvicorn

from app.config import get_settings


if __name__ == "__main__":
    settings = get_settings(require_bot_token=False)
    uvicorn.run(
        "app.dashboard_app:app",
        host=settings.dashboard_host,
        port=settings.dashboard_port,
        reload=False,
    )
