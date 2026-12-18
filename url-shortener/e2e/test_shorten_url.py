import re

from playwright.sync_api import Page, expect

ORIGINAL_URL = "https://example.com/articles?id=1#top"


def test_user_creates_working_short_link(page: Page, frontend_url: str):
    page.goto(frontend_url)
    page.get_by_role("textbox", name="Длинный URL").fill(ORIGINAL_URL)
    page.get_by_role("button", name="Сократить").click()

    short_url = re.compile(r"^http:\/\/127\.0\.0\.1:\d+\/s\/[A-Za-z0-9_-]{8}$")
    link = page.get_by_role("link", name=short_url)
    expect(link).to_be_visible()
    expect(link).to_have_attribute("href", short_url)

    response = page.request.get(link.get_attribute("href"), max_redirects=0)
    assert response.status == 307
    assert response.headers["location"] == ORIGINAL_URL


def test_user_sees_error_for_invalid_url(page: Page, frontend_url: str):
    page.goto(frontend_url)
    page.get_by_role("textbox", name="Длинный URL").fill("не ссылка")
    page.get_by_role("button", name="Сократить").click()

    expect(page.get_by_text("Введите корректный URL", exact=False)).to_be_visible()
    expect(page.get_by_role("link", name=re.compile(r"\/s\/[A-Za-z0-9_-]{8}$"))).to_have_count(0)
