"""Staff using the dashboard in a real browser, against the running stack.

No answer here depends on a model: a request for a person is passed on whether a model reads it
or none can be reached.
"""

import os
import re
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Page, expect

from backend.tests.e2e.test_answers import API, create_business

pytestmark = pytest.mark.e2e

SITE = os.environ.get("E2E_FRONTEND_URL", "http://localhost:3000")
QUESTION = "Please ask a person to call me on 9123456780"


def ask_for_a_person(business: dict) -> str:
    response = httpx.post(
        f"{API}/v1/chat",
        json={"message": QUESTION},
        headers={"Authorization": f"Bearer {business['widget_key']}"},
        timeout=90,
    )
    response.raise_for_status()
    return response.json()["conversation_id"]


def sign_in(page: Page, business: dict, password: str | None = None) -> None:
    page.goto(f"{SITE}/login")
    page.get_by_label("Email").fill(f"{business['slug']}@example.com")
    page.get_by_label("Password").fill(password or business["password"])
    page.get_by_role("button", name="Sign in").click()


def open_page(page: Page, name: str) -> None:
    page.get_by_role("navigation", name="Dashboard").get_by_role("link", name=name).click()
    expect(page.get_by_role("heading", level=1, name=name)).to_be_visible()


def test_staff_sign_in_add_a_document_and_read_every_page(page: Page):
    business = create_business("Sunrise Family Clinic")
    ask_for_a_person(business)

    sign_in(page, business)
    expect(page).to_have_url(f"{SITE}/dashboard")
    expect(page.get_by_role("banner")).to_contain_text("Sunrise Family Clinic")
    expect(page.get_by_role("heading", name="Last 30 days")).to_be_visible()
    expect(page.locator("dl").first).to_contain_text("Conversations1")
    page.get_by_role("link", name="7 days").click()
    expect(page.get_by_role("heading", name="Last 7 days")).to_be_visible()
    expect(page.get_by_test_id("bar")).to_have_count(7)
    page.get_by_role("group", name=re.compile("Conversations per day")).press("ArrowLeft")
    expect(page.get_by_text(re.compile(r": 1 conversation$"))).to_be_visible()

    open_page(page, "Documents")
    page.get_by_label("PDF file, up to 10 MB").set_input_files(
        Path("evals/documents/synthetic_clinic.pdf")
    )
    page.get_by_role("button", name="Upload PDF").click()
    expect(page.get_by_text("synthetic_clinic.pdf was added.")).to_be_visible()
    row = page.get_by_role("listitem").filter(has_text="PDF, added")
    expect(row).to_contain_text("Ready", timeout=240_000)

    open_page(page, "Conversations")
    page.get_by_role("link", name=re.compile("Please ask a person")).click()
    expect(page.get_by_role("heading", level=1)).to_contain_text("Website conversation")
    expect(page.get_by_text("Contact: 9123456780")).to_be_visible()
    expect(page.get_by_role("main").get_by_role("listitem").first).to_contain_text("[PHONE_1]")

    open_page(page, "Passed to you")
    # The page left behind stays in the document, hidden.
    expect(page.get_by_text("Contact: 9123456780").filter(visible=True)).to_be_visible()
    page.get_by_role("link", name="Read the conversation").click()
    expect(page.get_by_role("heading", level=1)).to_contain_text("Website conversation")

    # Someone writes while the dashboard is open: going back to the list shows it.
    ask_for_a_person(business)
    open_page(page, "Conversations")
    links = page.get_by_role("link", name=re.compile("Please ask a person"))
    expect(links).to_have_count(2)

    open_page(page, "Passed to you")
    page.get_by_role("button", name="Mark as done").filter(visible=True).first.click()
    expect(page.get_by_role("button", name="Open again").filter(visible=True)).to_have_count(1)

    open_page(page, "Documents")
    page.get_by_role("button", name="Remove synthetic_clinic.pdf").click()
    page.get_by_role("button", name="Yes, remove").click()
    expect(page.get_by_text("Nothing added yet.", exact=False)).to_be_visible()

    page.get_by_role("button", name="Sign out").click()
    expect(page).to_have_url(f"{SITE}/login")
    page.goto(f"{SITE}/dashboard")
    expect(page).to_have_url(f"{SITE}/login")


def test_staff_of_one_business_cannot_open_anothers_pages(page: Page):
    clinic = create_business("Sunrise Family Clinic")
    conversation = ask_for_a_person(clinic)
    shop = create_business("Lakshmi Silks")

    sign_in(page, shop)
    expect(page).to_have_url(f"{SITE}/dashboard")
    open_page(page, "Conversations")
    expect(page.get_by_text("No one has written yet.", exact=False)).to_be_visible()
    open_page(page, "Passed to you")
    expect(page.get_by_text("Nothing is waiting.", exact=False)).to_be_visible()
    page.goto(f"{SITE}/dashboard/conversations/{conversation}")
    expect(page.get_by_text("This page could not be found.")).to_be_visible()
    expect(page.get_by_text("9123456780")).to_have_count(0)


def test_nothing_is_left_in_the_tab_for_the_next_person_to_sign_in(page: Page):
    clinic = create_business("Sunrise Family Clinic")
    ask_for_a_person(clinic)
    shop = create_business("Lakshmi Silks")

    sign_in(page, clinic)
    open_page(page, "Conversations")
    expect(page.get_by_role("link", name=re.compile("Please ask a person"))).to_be_visible()
    open_page(page, "Passed to you")
    expect(page.get_by_text("Contact: 9123456780")).to_be_visible()
    page.get_by_role("button", name="Sign out").click()
    expect(page).to_have_url(f"{SITE}/login")

    # The same tab, without reloading it, as on a shared counter computer.
    page.get_by_label("Email").fill(f"{shop['slug']}@example.com")
    page.get_by_label("Password").fill(shop["password"])
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("banner")).to_contain_text("Lakshmi Silks")
    for name in ("Conversations", "Passed to you", "Overview"):
        page.get_by_role("navigation", name="Dashboard").get_by_role("link", name=name).click()
        for left_over in ("9123456780", "Please ask a person", "Sunrise Family Clinic"):
            assert left_over not in page.locator("body").text_content(), (name, left_over)

    # Going back through the history must not bring it back either.
    for _ in range(6):
        page.go_back()
        page.wait_for_load_state("networkidle")
        assert "9123456780" not in page.locator("body").text_content(), page.url


def test_a_wrong_password_is_refused_and_the_cookie_is_hidden_from_scripts(page: Page):
    business = create_business("Sunrise Family Clinic")
    sign_in(page, business, password="not the password")
    expect(page.get_by_role("alert").filter(has_text="Wrong email or password.")).to_be_visible()

    sign_in(page, business)
    expect(page).to_have_url(f"{SITE}/dashboard")
    [cookie] = page.context.cookies()
    assert cookie["httpOnly"] and cookie["sameSite"] == "Lax"
    assert page.evaluate("document.cookie") == ""
