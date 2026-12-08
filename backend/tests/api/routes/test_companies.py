import uuid

from fastapi.testclient import TestClient

from app.core.config import settings


def test_company_crud_and_ownership(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    # Create as normal user
    create_resp = client.post(
        f"{settings.API_V1_STR}/companies/",
        headers=normal_user_token_headers,
        json={
            "name": "Acme Robotics",
            "website": "https://acme.example.com",
            "industry": "Robotics",
            "location": "Remote",
            "notes": "Great engineering team",
        },
    )
    assert create_resp.status_code == 201
    company = create_resp.json()
    company_id = company["id"]
    assert company["name"] == "Acme Robotics"

    # List & search as owner
    list_resp = client.get(
        f"{settings.API_V1_STR}/companies/",
        headers=normal_user_token_headers,
        params={"q": "Robotics"},
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["count"] >= 1
    assert any(c["id"] == company_id for c in list_resp.json()["data"])

    # Another user cannot read/update/delete it
    other_get = client.get(
        f"{settings.API_V1_STR}/companies/{company_id}",
        headers=superuser_token_headers,
    )
    assert other_get.status_code == 404

    other_patch = client.patch(
        f"{settings.API_V1_STR}/companies/{company_id}",
        headers=superuser_token_headers,
        json={"name": "Hijacked"},
    )
    assert other_patch.status_code == 404

    other_delete = client.delete(
        f"{settings.API_V1_STR}/companies/{company_id}",
        headers=superuser_token_headers,
    )
    assert other_delete.status_code == 404

    # Owner updates company
    patch_resp = client.patch(
        f"{settings.API_V1_STR}/companies/{company_id}",
        headers=normal_user_token_headers,
        json={"location": "San Francisco, CA"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["location"] == "San Francisco, CA"

    # Owner deletes company
    del_resp = client.delete(
        f"{settings.API_V1_STR}/companies/{company_id}",
        headers=normal_user_token_headers,
    )
    assert del_resp.status_code == 200

    # Missing company
    missing = client.get(
        f"{settings.API_V1_STR}/companies/{uuid.uuid4()}",
        headers=normal_user_token_headers,
    )
    assert missing.status_code == 404
