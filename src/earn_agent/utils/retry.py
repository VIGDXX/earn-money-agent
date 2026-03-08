from collections.abc import Callable
from typing import Any

import httpx
import tenacity

from earn_agent.utils.logging import get_logger

_logger = get_logger(__name__)

_RETRYABLE_HTTP_STATUS_CODES = {429, 500, 502, 503}


def _is_retryable_httpx_error(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in _RETRYABLE_HTTP_STATUS_CODES
    return isinstance(exc, (httpx.TimeoutException, httpx.NetworkError, httpx.ConnectError))


def _log_retry_attempt(retry_state: tenacity.RetryCallState) -> None:
    _logger.warning(
        "retrying",
        attempt=retry_state.attempt_number,
        wait=retry_state.next_action.sleep if retry_state.next_action else None,
        exception=str(retry_state.outcome.exception()) if retry_state.outcome else None,
    )


def _is_openai_rate_limit_or_server_error(exc: BaseException) -> bool:
    try:
        import openai

        if isinstance(exc, openai.RateLimitError):
            return True
        if isinstance(exc, openai.APIStatusError):
            return exc.status_code in _RETRYABLE_HTTP_STATUS_CODES
    except ImportError:
        pass
    return False


def default_retry(func: Callable[..., Any]) -> Callable[..., Any]:
    return tenacity.retry(
        retry=tenacity.retry_if_exception(_is_retryable_httpx_error),
        wait=tenacity.wait_exponential(multiplier=1, min=1, max=4),
        stop=tenacity.stop_after_attempt(3),
        after=_log_retry_attempt,
        reraise=True,
    )(func)


def llm_retry(func: Callable[..., Any]) -> Callable[..., Any]:
    return tenacity.retry(
        retry=tenacity.retry_if_exception(_is_openai_rate_limit_or_server_error),
        wait=tenacity.wait_exponential(multiplier=1, min=2, max=8),
        stop=tenacity.stop_after_attempt(3),
        after=_log_retry_attempt,
        reraise=True,
    )(func)
