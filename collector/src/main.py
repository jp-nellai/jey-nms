import logging
import sys

import uvicorn
from opentelemetry.instrumentation.logging import LoggingInstrumentor

from src.api import app
from src.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)

LoggingInstrumentor().instrument(set_logging_format=True)

if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=settings.api_port,
        log_level="info",
    )
