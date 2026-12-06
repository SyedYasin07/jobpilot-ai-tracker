import uuid

from fastapi import APIRouter, Query

from app.api.deps import CurrentUser, SessionDep
from app.models import (
    CompaniesPublic,
    CompanyCreate,
    CompanyPublic,
    CompanyUpdate,
    Message,
)
from app.services import companies as company_service

router = APIRouter(prefix="/companies", tags=["companies"])


@router.get("/", response_model=CompaniesPublic)
def read_companies(
    session: SessionDep,
    current_user: CurrentUser,
    q: str | None = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=200),
) -> CompaniesPublic:
    return company_service.list_companies(
        session=session, owner_id=current_user.id, q=q, skip=skip, limit=limit
    )


@router.post("/", response_model=CompanyPublic, status_code=201)
def create_company(
    *, session: SessionDep, current_user: CurrentUser, company_in: CompanyCreate
) -> CompanyPublic:
    company = company_service.create_company(
        session=session, owner_id=current_user.id, data=company_in
    )
    return CompanyPublic.model_validate(company)


@router.get("/{id}", response_model=CompanyPublic)
def read_company(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> CompanyPublic:
    company = company_service.get_company(
        session=session, owner_id=current_user.id, company_id=id
    )
    return CompanyPublic.model_validate(company)


@router.patch("/{id}", response_model=CompanyPublic)
def update_company(
    *,
    session: SessionDep,
    current_user: CurrentUser,
    id: uuid.UUID,
    company_in: CompanyUpdate,
) -> CompanyPublic:
    company = company_service.update_company(
        session=session, owner_id=current_user.id, company_id=id, data=company_in
    )
    return CompanyPublic.model_validate(company)


@router.delete("/{id}", response_model=Message)
def delete_company(
    session: SessionDep, current_user: CurrentUser, id: uuid.UUID
) -> Message:
    company_service.delete_company(
        session=session, owner_id=current_user.id, company_id=id
    )
    return Message(message="Company deleted successfully")
