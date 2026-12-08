from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.core.config import settings


def test_reminders_crud_filtering_and_ownership(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    app_resp = client.post(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        json={"title": "ML Engineer", "company_name": "DeepCo"},
    )
    assert app_resp.status_code == 201
    app_id = app_resp.json()["id"]

    future_dt = (datetime.now(UTC) + timedelta(days=3)).isoformat()
    create_resp = client.post(
        f"{settings.API_V1_STR}/reminders/",
        headers=normal_user_token_headers,
        json={
            "application_id": app_id,
            "reminder_type": "follow_up",
            "remind_at": future_dt,
            "message": "Follow up with hiring manager",
        },
    )
    assert create_resp.status_code == 201
    reminder_id = create_resp.json()["id"]

    # List upcoming
    list_resp = client.get(
        f"{settings.API_V1_STR}/reminders/",
        headers=normal_user_token_headers,
        params={"application_id": app_id, "upcoming_only": True},
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["count"] == 1

    # Other user cannot create reminder on owner's application or read/delete it
    other_create = client.post(
        f"{settings.API_V1_STR}/reminders/",
        headers=superuser_token_headers,
        json={
            "application_id": app_id,
            "reminder_type": "deadline",
            "remind_at": future_dt,
            "message": "Unauthorized",
        },
    )
    assert other_create.status_code == 404

    other_patch = client.patch(
        f"{settings.API_V1_STR}/reminders/{reminder_id}",
        headers=superuser_token_headers,
        json={"is_dismissed": True},
    )
    assert other_patch.status_code == 404

    # Owner dismisses reminder
    patch_resp = client.patch(
        f"{settings.API_V1_STR}/reminders/{reminder_id}",
        headers=normal_user_token_headers,
        json={"is_dismissed": True},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["is_dismissed"] is True

    # Filter excluding dismissed
    filtered_resp = client.get(
        f"{settings.API_V1_STR}/reminders/",
        headers=normal_user_token_headers,
        params={"application_id": app_id, "include_dismissed": False},
    )
    assert filtered_resp.status_code == 200
    assert filtered_resp.json()["count"] == 0

    # Delete reminder & application
    del_resp = client.delete(
        f"{settings.API_V1_STR}/reminders/{reminder_id}",
        headers=normal_user_token_headers,
    )
    assert del_resp.status_code == 200
    client.delete(
        f"{settings.API_V1_STR}/applications/{app_id}",
        headers=normal_user_token_headers,
    )
