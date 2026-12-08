from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.core.config import settings
from tests.services.test_extraction import make_valid_docx_bytes, make_valid_pdf_bytes


def test_resume_upload_versions_download_and_ownership(
    client: TestClient,
    superuser_token_headers: dict[str, str],
    normal_user_token_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setattr(settings, "UPLOAD_DIR", str(tmp_path))

    docx_bytes = make_valid_docx_bytes("Jane Doe\nStaff Backend Engineer")
    upload_resp = client.post(
        f"{settings.API_V1_STR}/resumes/",
        headers=normal_user_token_headers,
        data={"title": "Backend Resume", "is_primary": "true"},
        files={
            "file": (
                "jane_resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert upload_resp.status_code == 201
    resume = upload_resp.json()
    resume_id = resume["id"]
    assert resume["is_primary"] is True
    assert len(resume["versions"]) == 1
    assert "Staff Backend Engineer" in resume["versions"][0]["extracted_text"]

    # Upload second version (PDF)
    pdf_bytes = make_valid_pdf_bytes()
    v2_resp = client.post(
        f"{settings.API_V1_STR}/resumes/{resume_id}/versions",
        headers=normal_user_token_headers,
        files={"file": ("jane_v2.pdf", pdf_bytes, "application/pdf")},
    )
    assert v2_resp.status_code == 201
    v2_detail = v2_resp.json()
    assert len(v2_detail["versions"]) == 2
    assert v2_detail["versions"][0]["version_number"] == 2
    v1_id = v2_detail["versions"][1]["id"]

    # List resumes
    list_resp = client.get(
        f"{settings.API_V1_STR}/resumes/",
        headers=normal_user_token_headers,
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["count"] >= 1
    assert list_resp.json()["data"][0]["version_count"] == 2

    # Download v1
    dl_resp = client.get(
        f"{settings.API_V1_STR}/resumes/{resume_id}/versions/{v1_id}/download",
        headers=normal_user_token_headers,
    )
    assert dl_resp.status_code == 200
    assert dl_resp.content == docx_bytes

    # Ownership check
    other_read = client.get(
        f"{settings.API_V1_STR}/resumes/{resume_id}",
        headers=superuser_token_headers,
    )
    assert other_read.status_code == 404

    # Invalid file rejected
    bad_resp = client.post(
        f"{settings.API_V1_STR}/resumes/",
        headers=normal_user_token_headers,
        data={"title": "Bad"},
        files={"file": ("bad.txt", b"plain text", "text/plain")},
    )
    assert bad_resp.status_code == 400

    # Delete resume cleans up files
    del_resp = client.delete(
        f"{settings.API_V1_STR}/resumes/{resume_id}",
        headers=normal_user_token_headers,
    )
    assert del_resp.status_code == 200
    stored_files = [p for p in tmp_path.rglob("*") if p.is_file()]
    assert stored_files == []
