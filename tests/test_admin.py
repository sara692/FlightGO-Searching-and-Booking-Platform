from typing import Any

from fastapi.testclient import TestClient

from .helpers import ADMIN_EMAIL, ADMIN_PASSWORD
from .test_backend import auth, booking_payload, first_offer, login, make_user


def admin_token(client: TestClient) -> str:
    return login(client, email=ADMIN_EMAIL, password=ADMIN_PASSWORD)["token"]


def customer_token(client: TestClient, email: str = "ada@example.com") -> str:
    return login(client, email=email)["token"]


def book(client: TestClient, token: str) -> dict[str, Any]:
    offer = first_offer(client)
    response = client.post("/api/bookings", json=booking_payload(offer), headers=auth(token))
    assert response.status_code == 200, response.text
    return response.json()


def test_seeded_admin_signs_in_with_the_super_admin_role(client: TestClient) -> None:
    session = login(client, email=ADMIN_EMAIL, password=ADMIN_PASSWORD)
    assert session["user"]["email"] == ADMIN_EMAIL
    assert session["user"]["role"] == "super_admin"
    assert session["user"]["is_active"] is True


def test_customers_cannot_reach_staff_endpoints(client: TestClient) -> None:
    make_user(client)
    token = customer_token(client)
    for path in (
        "/api/admin/overview",
        "/api/admin/users?query=",
        "/api/admin/bookings?query=",
        "/api/admin/audit",
    ):
        assert client.get(path, headers=auth(token)).status_code == 403, path
    assert (
        client.patch(
            "/api/admin/users/1",
            json={"role": "admin", "is_active": True},
            headers=auth(token),
        ).status_code
        == 403
    )
    assert (
        client.put("/api/admin/content", json={"body": "hi"}, headers=auth(token)).status_code
        == 403
    )
    assert client.get("/api/admin/overview").status_code == 401


def test_overview_counts_users_and_bookings(client: TestClient) -> None:
    make_user(client)
    booking = book(client, customer_token(client))
    overview = client.get("/api/admin/overview", headers=auth(admin_token(client))).json()
    assert overview["users"] == 2
    assert overview["active_users"] == 2
    assert overview["staff"] == 1
    assert overview["bookings"] == 1
    assert overview["revenue"] == booking["total_price"]
    assert overview["currency"] == "USD"
    assert overview["bookings_by_status"] == {"confirmed": 1}


def test_admin_lists_users_with_activity(client: TestClient) -> None:
    user = make_user(client)
    booking = book(client, customer_token(client))
    token = admin_token(client)

    listed = client.get("/api/admin/users", params={"query": "ada"}, headers=auth(token)).json()
    assert [item["email"] for item in listed] == ["ada@example.com"]
    assert listed[0]["role"] == "customer"
    assert listed[0]["booking_count"] == 1
    assert listed[0]["total_spend"] == booking["total_price"]
    assert client.get("/api/admin/users", params={"query": "zzz"}, headers=auth(token)).json() == []

    found = client.get(f"/api/admin/users/{user['id']}", headers=auth(token)).json()
    assert found == listed[0]
    assert client.get("/api/admin/users/999", headers=auth(token)).status_code == 404


def test_super_admin_can_grant_staff_access_and_every_change_is_audited(
    client: TestClient,
) -> None:
    user = make_user(client)
    admin = admin_token(client)
    response = client.patch(
        f"/api/admin/users/{user['id']}",
        json={"role": "support", "is_active": True},
        headers=auth(admin),
    )
    assert response.status_code == 200, response.text
    assert response.json()["role"] == "support"

    support = customer_token(client)
    staff_session = login(client, email="ada@example.com")
    assert staff_session["user"]["role"] == "support"
    assert client.get("/api/admin/overview", headers=auth(support)).status_code == 200
    assert client.get("/api/admin/audit", headers=auth(support)).status_code == 403

    events = client.get("/api/admin/audit", headers=auth(admin)).json()
    actions = [event["action"] for event in events]
    assert "user.update" in actions
    assert "staff.login" in actions
    change = next(event for event in events if event["action"] == "user.update")
    assert change["actor_email"] == ADMIN_EMAIL
    assert "role=support" in change["detail"]


def test_admin_cannot_change_their_own_access(client: TestClient) -> None:
    admin = admin_token(client)
    me = client.get("/api/me", headers=auth(admin)).json()
    for update in (
        {"role": "customer", "is_active": True},
        {"role": "super_admin", "is_active": False},
    ):
        assert (
            client.patch(
                f"/api/admin/users/{me['id']}", json=update, headers=auth(admin)
            ).status_code
            == 422
        )


def test_administrator_cannot_manage_other_administrators(client: TestClient) -> None:
    first = make_user(client, email="first@example.com")
    second = make_user(client, email="second@example.com")
    customer = make_user(client, email="customer@example.com")
    super_admin = admin_token(client)

    for user in (first, second):
        assert (
            client.patch(
                f"/api/admin/users/{user['id']}",
                json={"role": "admin", "is_active": True},
                headers=auth(super_admin),
            ).status_code
            == 200
        )
    admin = customer_token(client, email="first@example.com")

    assert (
        client.patch(
            f"/api/admin/users/{second['id']}",
            json={"role": "customer", "is_active": True},
            headers=auth(admin),
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/admin/users/{customer['id']}",
            json={"role": "admin", "is_active": True},
            headers=auth(admin),
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/admin/users/{customer['id']}",
            json={"role": "support", "is_active": True},
            headers=auth(admin),
        ).status_code
        == 200
    )
    assert (
        client.patch(
            f"/api/admin/users/{second['id']}",
            json={"role": "customer", "is_active": True},
            headers=auth(super_admin),
        ).status_code
        == 200
    )


def test_disabling_an_account_ends_its_sessions(client: TestClient) -> None:
    user = make_user(client)
    customer = customer_token(client)
    admin = admin_token(client)

    disabled = client.patch(
        f"/api/admin/users/{user['id']}",
        json={"role": "customer", "is_active": False},
        headers=auth(admin),
    )
    assert disabled.status_code == 200
    assert disabled.json()["is_active"] is False
    assert client.get("/api/me", headers=auth(customer)).status_code == 401
    assert (
        client.post(
            "/api/login", json={"email": "ada@example.com", "password": "correct-horse"}
        ).status_code
        == 403
    )

    assert (
        client.patch(
            f"/api/admin/users/{user['id']}",
            json={"role": "customer", "is_active": True},
            headers=auth(admin),
        ).status_code
        == 200
    )
    assert customer_token(client)


def test_admin_lists_and_reads_every_booking(client: TestClient) -> None:
    make_user(client)
    booking = book(client, customer_token(client))
    admin = admin_token(client)

    listed = client.get(
        "/api/admin/bookings", params={"query": booking["booking_reference"]}, headers=auth(admin)
    ).json()
    assert len(listed) == 1
    assert listed[0]["customer_email"] == "ada@example.com"
    assert listed[0]["passengers"] == booking["passengers"]

    by_email = client.get(
        "/api/admin/bookings", params={"query": "ada@"}, headers=auth(admin)
    ).json()
    assert [item["booking_reference"] for item in by_email] == [booking["booking_reference"]]
    assert (
        client.get("/api/admin/bookings", params={"query": "nope"}, headers=auth(admin)).json()
        == []
    )

    found = client.get(
        f"/api/admin/bookings/{booking['booking_reference']}", headers=auth(admin)
    ).json()
    assert found == listed[0]
    assert client.get("/api/admin/bookings/FG-NOPE", headers=auth(admin)).status_code == 404


def test_admins_manage_the_site_announcement(client: TestClient) -> None:
    assert client.get("/api/content").json() == {"body": ""}
    admin = admin_token(client)

    saved = client.put(
        "/api/admin/content",
        json={"body": "Flights are virtual."},
        headers=auth(admin),
    )
    assert saved.status_code == 200
    assert client.get("/api/content").json() == {"body": "Flights are virtual."}

    events = client.get("/api/admin/audit", headers=auth(admin)).json()
    assert events[0]["action"] == "content.update"
    assert events[0]["target"] == "announcement"
