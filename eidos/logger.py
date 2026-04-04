import sys
from typing import Any

from loguru import logger

_LEVEL_SYMBOLS: dict[str, str] = {
    "DEBUG": "[.]",
    "INFO": "[i]",
    "SUCCESS": "[-]",
    "WARNING": "[!]",
    "ERROR": "[x]",
    "CRITICAL": "[!!]",
}


def _log_format(record: Any) -> str:
    symbol = _LEVEL_SYMBOLS.get(record["level"].name, "[?]")
    return f"<green>{{time:HH:mm:ss}}</green> <level>{symbol}</level> {{message}}\n"


def configure_logging(verbose: bool = False) -> None:
    logger.remove()
    level = "DEBUG" if verbose else "INFO"
    logger.add(sys.stderr, format=_log_format, level=level, colorize=True)


# Keep for backward compatibility if needed, but we'll use 'logger' directly
def get_logger(_name: str = "eidos") -> Any:
    return logger
