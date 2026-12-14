from fastapi.testclient import TestClient

from app.core.config import settings


def test_create_application_rejects_blank_title(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        json={
            "title": "   ",
            "company_name": "Acme Corp",
        },
    )
    assert response.status_code == 422


def test_create_application_rejects_invalid_salary_range(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    response = client.post(
        f"{settings.API_V1_STR}/applications/",
        headers=normal_user_token_headers,
        json={
            "title": "Backend Engineer",
            "company_name": "Acme Corp",
            "salary_min": 150000,
            "salary_max": 100000,
        },
    )
    assert response.status_code == 422


def test_list_applications_rejects_invalid_limit(
    client: TestClient,
    normal_user_token_headers: dict[str, str],
) -> None:
    response = client.get(
        f"{settings.API_V1_STR}/applications/?limit=0",
        headers=normal_user_token_headers,
    )
    assert response.status_code == 422
