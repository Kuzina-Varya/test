import httpx


class InvalidUrlError(ValueError):
    pass


def shorten_url(api_url: str, long_url: str) -> str:
    response = httpx.post(
        f"{api_url.rstrip('/')}/api/links",
        json={"long_url": long_url},
        timeout=5.0,
    )
    if response.status_code == 422:
        raise InvalidUrlError("Введите корректный URL, начинающийся с http:// или https://.")
    response.raise_for_status()
    return response.json()["short_url"]
