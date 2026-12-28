"""Staff sign-in and what the dashboard shows. One business can never see another's."""

import asyncio
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from backend.agents.handoff import open_ticket
from backend.db.models import StaffSession
from backend.tenants.set_password import run as set_password
from backend.tests.integration.conftest import PASSWORD
from backend.tests.integration.test_documents_and_chat import route

pytestmark = pytest.mark.integration


def staff_of(harness, name: str):
    """A business, with a member of staff signed in to it."""
    business = harness.business(name)
    body = {"email": business.email, "password": PASSWORD}
    response = harness.client.post("/v1/staff/login", json=body)
    assert response.status_code == 200, response.text
    return business, {"Authorization": f"Bearer {response.json()['token']}"}


def get(harness, path: str, headers: dict):
    response = harness.client.get(path, headers=headers)
    assert response.status_code == 200, response.text
    return response.json()


def talk(harness, business, message: str = "Please call me, 9123456780") -> str:
    harness.use_router(route("handoff"))
    reply = harness.client.post("/v1/chat", json={"message": message}, headers=business.widget)
    assert reply.status_code == 200, reply.text
    return reply.json()["conversation_id"]


def test_a_new_business_has_an_empty_dashboard(harness):
    business, staff = staff_of(harness, "Sunrise Family Clinic")
    overview = get(harness, "/v1/dashboard/overview?days=7", staff)
    assert (overview["conversations"], overview["cost_usd"]) == (0, 0)
    assert overview["median_response_ms"] is None and len(overview["daily"]) == 7
    assert get(harness, "/v1/dashboard/conversations", staff)["items"] == []
    assert get(harness, "/v1/dashboard/tickets", staff) == []
    assert get(harness, "/v1/staff/me", staff) == {"business": "Sunrise Family Clinic"}


def test_staff_see_conversations_tickets_costs_and_times(harness):
    business, staff = staff_of(harness, "Sunrise Family Clinic")
    conversation = talk(harness, business)

    overview = get(harness, "/v1/dashboard/overview", staff)
    assert (overview["conversations"], overview["questions"]) == (1, 1)
    assert (overview["passed_on"], overview["open_tickets"]) == (1, 1)
    assert overview["cost_per_conversation_usd"] > 0
    assert overview["median_response_ms"] is not None
    assert overview["daily"][-1]["conversations"] == 1

    [row] = get(harness, "/v1/dashboard/conversations", staff)["items"]
    assert row["id"] == conversation and row["has_ticket"] and row["channel"] == "widget"
    assert row["cost_usd"] > 0 and "[PHONE_1]" in row["first_question"]

    detail = get(harness, f"/v1/dashboard/conversations/{conversation}", staff)
    assert [message["role"] for message in detail["messages"]] == ["user", "assistant"]
    assert detail["cost_usd"] == pytest.approx(row["cost_usd"])
    # Messages keep placeholders; the ticket has the number, so that staff can ring back.
    assert "9123456780" not in str(detail["messages"])
    [ticket] = get(harness, "/v1/dashboard/tickets", staff)
    assert "9123456780" in ticket["contact"] and ticket["conversation_id"] == conversation


def test_staff_of_one_business_cannot_see_another(harness):
    clinic, clinic_staff = staff_of(harness, "Sunrise Family Clinic")
    _, shop_staff = staff_of(harness, "Lakshmi Silks")
    conversation = talk(harness, clinic)
    document = harness.upload(clinic, "synthetic_clinic.pdf")

    other = harness.client.get(f"/v1/dashboard/conversations/{conversation}", headers=shop_staff)
    assert other.status_code == 404
    assert get(harness, "/v1/dashboard/conversations", shop_staff)["total"] == 0
    assert get(harness, "/v1/dashboard/tickets", shop_staff) == []
    overview = get(harness, "/v1/dashboard/overview", shop_staff)
    assert (overview["conversations"], overview["cost_usd"], overview["open_tickets"]) == (0, 0, 0)
    assert get(harness, "/v1/documents", shop_staff) == []
    path = f"/v1/documents/{document['id']}"
    assert harness.client.get(path, headers=shop_staff).status_code == 404
    assert [row["id"] for row in get(harness, "/v1/documents", clinic_staff)] == [document["id"]]


@pytest.mark.parametrize("path", ["overview", "conversations", "tickets"])
def test_the_dashboard_needs_a_signed_in_person(harness, path):
    business = harness.business("Sunrise Family Clinic")
    url = f"/v1/dashboard/{path}"
    assert harness.client.get(url).status_code == 401
    assert (
        harness.client.get(url, headers={"Authorization": "Bearer st_made_up"}).status_code == 401
    )
    # Neither API key is a signed-in person.
    for headers in (business.widget, business.secret):
        assert harness.client.get(url, headers=headers).status_code == 403


def test_wrong_passwords_and_unknown_addresses_look_the_same(harness):
    business = harness.business("Sunrise Family Clinic")
    answers = [
        harness.client.post("/v1/staff/login", json={"email": email, "password": "not it at all"})
        for email in (business.email, "nobody@example.com")
    ]
    assert [a.status_code for a in answers] == [401, 401]
    assert answers[0].json() == answers[1].json()


def test_signing_out_and_expiry_end_the_session(harness):
    _, staff = staff_of(harness, "Sunrise Family Clinic")
    assert harness.client.post("/v1/staff/logout", headers=staff).status_code == 204
    assert harness.client.get("/v1/staff/me", headers=staff).status_code == 401

    _, staff = staff_of(harness, "Lakshmi Silks")

    async def expire() -> None:
        async with harness.services.sessions() as session:
            past = datetime.now(UTC) - timedelta(minutes=1)
            await session.execute(update(StaffSession).values(expires_at=past))
            await session.commit()

    harness.run(expire)
    assert harness.client.get("/v1/staff/me", headers=staff).status_code == 401


def test_a_ticket_can_be_closed_and_a_new_request_opens_another(harness):
    clinic, staff = staff_of(harness, "Sunrise Family Clinic")
    _, outsider = staff_of(harness, "Lakshmi Silks")
    conversation = talk(harness, clinic, "Please call me back")

    def tickets():
        return get(harness, "/v1/dashboard/tickets", staff)

    def set_status(headers, ticket, status):
        path = f"/v1/dashboard/tickets/{ticket}/status"
        return harness.client.put(path, json={"status": status}, headers=headers)

    first = tickets()[0]["id"]
    assert set_status(outsider, first, "closed").status_code == 404
    assert set_status(clinic.secret, first, "closed").status_code == 403
    assert set_status(staff, first, "done").status_code == 422
    assert set_status(staff, first, "closed").json()["status"] == "closed"

    harness.client.post(
        "/v1/chat",
        json={"message": "Please call me again", "conversation_id": conversation},
        headers=clinic.widget,
    )
    assert [ticket["status"] for ticket in tickets()] == ["open", "closed"]
    assert tickets()[1]["id"] == first
    assert set_status(staff, first, "open").status_code == 409


def test_two_messages_at_once_open_one_ticket(harness):
    clinic, staff = staff_of(harness, "Sunrise Family Clinic")
    conversation = uuid.UUID(talk(harness, clinic, "Please call me back"))
    state = {"tenant_id": clinic.id, "conversation_id": conversation, "message": "Call me"}
    tickets = get(harness, "/v1/dashboard/tickets", staff)
    path = f"/v1/dashboard/tickets/{tickets[0]['id']}/status"
    harness.client.put(path, json={"status": "closed"}, headers=staff)

    async def together():
        return await asyncio.gather(
            *[open_ticket(harness.services, state, "needs a person") for _ in range(5)]
        )

    assert len(set(harness.run(together))) == 1


def test_the_operator_can_reset_a_password(harness):
    business, staff = staff_of(harness, "Sunrise Family Clinic")

    def sign_in(password):
        body = {"email": business.email, "password": password}
        return harness.client.post("/v1/staff/login", json=body).status_code

    assert not asyncio.run(set_password("nobody@example.com", "another-long-password"))
    assert asyncio.run(set_password(business.email.upper(), "another-long-password"))
    assert harness.client.get("/v1/staff/me", headers=staff).status_code == 401
    assert sign_in(PASSWORD) == 401
    assert sign_in("another-long-password") == 200
