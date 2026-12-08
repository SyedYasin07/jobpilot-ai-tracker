from fastapi.testclient import TestClient

from app.core.config import settings


def test_tag_crud_conflict_and_ownership(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
) -> None:
    create_resp = client.post(
        f"{settings.API_V1_STR}/tags/",
        headers=normal_user_token_headers,
        json={"name": "Remote", "color": "#10b981"},
    )
    assert create_resp.status_code == 201
    tag = create_resp.json()
    tag_id = tag["id"]

    # Case-insensitive duplicate rejected
    dup_resp = client.post(
        f"{settings.API_V1_STR}/tags/",
        headers=normal_user_token_headers,
        json={"name": "remote", "color": "#000000"},
    )
    assert dup_resp.status_code == 409

    # Another user can create a tag with same name for themselves
    other_resp = client.post(
        f"{settings.API_V1_STR}/tags/",
        headers=superuser_token_headers,
        json={"name": "Remote", "color": "#3b82f6"},
    )
    assert other_resp.status_code == 201
    other_tag_id = other_resp.json()["id"]

    # Cross-user update fails
    forbidden_patch = client.patch(
        f"{settings.API_V1_STR}/tags/{tag_id}",
        headers=superuser_token_headers,
        json={"name": "Hacked"},
    )
    assert forbidden_patch.status_code == 404

    # Owner update & delete
    patch_resp = client.patch(
        f"{settings.API_V1_STR}/tags/{tag_id}",
        headers=normal_user_token_headers,
        json={"name": "Fully Remote"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["name"] == "Fully Remote"

    del_resp = client.delete(
        f"{settings.API_V1_STR}/tags/{tag_id}",
        headers=normal_user_token_headers,
    )
    assert del_resp.status_code == 200

    client.delete(
        f"{settings.API_V1_STR}/tags/{other_tag_id}",
        headers=superuser_token_headers,
    )
