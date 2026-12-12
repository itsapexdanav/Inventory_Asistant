"""Secret-free structured request logging with rotation."""

import json
import logging
from logging.handlers import RotatingFileHandler
from time import perf_counter
from uuid import uuid4

from backend.app.config import ROOT


def configure_logging():
    (ROOT / "runtime").mkdir(exist_ok=True)
    handler = RotatingFileHandler(
        ROOT / "runtime/app.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    logger = logging.getLogger("inventory")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        logger.addHandler(handler)


async def request_logging(request, call_next):
    started = perf_counter()
    request_id = str(uuid4())
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    logging.getLogger("inventory.http").info(
        json.dumps(
            {
                "request_id": request_id,
                "method": request.method,
                "status": response.status_code,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
            }
        )
    )
    return response
