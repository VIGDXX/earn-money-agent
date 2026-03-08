import httpx

_USER_AGENT = "earn-money-agent/0.1.0"
_DEFAULT_TIMEOUT = 30.0


def create_http_client() -> httpx.AsyncClient:
    try:
        import h2  # noqa: F401

        http2 = True
    except ImportError:
        http2 = False

    return httpx.AsyncClient(
        timeout=httpx.Timeout(_DEFAULT_TIMEOUT),
        headers={"User-Agent": _USER_AGENT},
        follow_redirects=True,
        http2=http2,
    )
