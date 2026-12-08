from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from app.core.config import settings


def test_application_lifecycle_filters_sorting_and_ownership(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    # Create tag
    tag_resp = client.post(
        f"{settings.API_V1_STR}/tags/",
        headers=normal_user_token_headers,
        json={"name": "Backend", "color": "#8b5cf6"},
    )
    assert tag_resp.status_code == 201
    tag_id = tag_resp.json()["id"]

    # Create application by company_name (auto-creates Company)
    app_resp = client.post(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        json={
            "title": "Senior Backend Engineer",
            "company_name": "VectorLabs",
            "url": "https://vectorlabs.dev/jobs/1",
            "location": "New York, NY",
            "salary_min": 160000,
            "salary_max": 195000,
            "salary_currency": "USD",
            "status": "wishlist",
            "job_description": "Build distributed FastAPI services.",
            "notes": "Referred by Alex",
            "tag_ids": [tag_id],
        },
    )
    assert app_resp.status_code == 201
    created = app_resp.json()
    app_id = created["id"]
    assert created["company"]["name"] == "VectorLabs"
    assert len(created["tags"]) == 1
    assert created["status"] == "wishlist"
    assert created["applied_at"] is None

    # Create second application for filtering & sorting checks
    app2_resp = client.post(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        json={
            "title": "Staff AI Platform Engineer",
            "company_id": created["company_id"],
            "salary_min": 210000,
            "salary_max": 250000,
            "status": "applied",
        },
    )
    assert app2_resp.status_code == 201
    app2_id = app2_resp.json()["id"]
    assert app2_resp.json()["applied_at"] is not None

    # Invalid salary range fails validation
    bad_salary = client.post(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        json={
            "title": "Invalid Salary",
            "company_name": "TestCo",
            "salary_min": 200000,
            "salary_max": 100000,
        },
    )
    assert bad_salary.status_code == 422

    # Filter by status, tag_id, text search, date range, and sort
    now = datetime.now(UTC)
    list_resp = client.get(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        params={
            "status": "wishlist",
            "tag_id": tag_id,
            "q": "VectorLabs",
            "date_from": (now - timedelta(days=1)).isoformat(),
            "date_to": (now + timedelta(days=1)).isoformat(),
            "sort_by": "salary_max",
            "sort_dir": "desc",
        },
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["count"] == 1
    assert list_resp.json()["data"][0]["id"] == app_id

    # Move status via Kanban endpoint -> records StatusHistory & sets applied_at
    move_resp = client.patch(
        f"{settings.API_V1_STR}/applications/{app_id}/status",
        headers=normal_user_token_headers,
        json={"status": "applied", "position": 2, "note": "Submitted via portal"},
    )
    assert move_resp.status_code == 200
    assert move_resp.json()["status"] == "applied"
    assert move_resp.json()["position"] == 2
    assert move_resp.json()["applied_at"] is not None

    # Update via PATCH -> records another StatusHistory entry
    patch_resp = client.patch(
        f"{settings.API_V1_STR}/applications/{app_id}",
        headers=normal_user_token_headers,
        json={"status": "interview", "status_note": "Recruiter screen scheduled"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "interview"

    # Detail & history check
    detail_resp = client.get(
        f"{settings.API_V1_STR}/applications/{app_id}",
        headers=normal_user_token_headers,
    )
    assert detail_resp.status_code == 200
    history = detail_resp.json()["status_history"]
    assert len(history) == 3
    assert history[0]["to_status"] == "interview"
    assert history[0]["from_status"] == "applied"

    history_resp = client.get(
        f"{settings.API_V1_STR}/applications/{app_id}/history",
        headers=normal_user_token_headers,
    )
    assert history_resp.status_code == 200
    assert len(history_resp.json()) == 3

    # Ownership check: another user cannot access or mutate
    other_detail = client.get(
        f"{settings.API_V1_STR}/applications/{app_id}",
        headers=superuser_token_headers,
    )
    assert other_detail.status_code == 404

    # Cleanup
    client.delete(
        f"{settings.API_V1_STR}/applications/{app_id}",
        headers=normal_user_token_headers,
    )
    client.delete(
        f"{settings.API_V1_STR}/applications/{app2_id}",
        headers=normal_user_token_headers,
    )
    client.delete(
        f"{settings.API_V1_STR}/tags/{tag_id}",
        headers=normal_user_token_headers,
    )
