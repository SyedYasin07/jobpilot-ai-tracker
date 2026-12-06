import uuid

from sqlmodel import Session, col, func, select

from app.models import (
    CompaniesPublic,
    Company,
    CompanyCreate,
    CompanyPublic,
    CompanyUpdate,
    get_datetime_utc,
)
from app.services.errors import NotFoundError


def list_companies(
    *,
    session: Session,
    owner_id: uuid.UUID,
    q: str | None = None,
    skip: int = 0,
    limit: int = 100,
) -> CompaniesPublic:
    count_stmt = (
        select(func.count()).select_from(Company).where(Company.owner_id == owner_id)
    )
    stmt = select(Company).where(Company.owner_id == owner_id)

    if q and q.strip():
        pattern = f"%{q.strip()}%"
        search_filter = col(Company.name).ilike(pattern)
        count_stmt = count_stmt.where(search_filter)
        stmt = stmt.where(search_filter)

    count = session.exec(count_stmt).one()
    rows = session.exec(
        stmt.order_by(col(Company.name).asc()).offset(skip).limit(limit)
    ).all()
    return CompaniesPublic(
        data=[CompanyPublic.model_validate(row) for row in rows],
        count=count,
    )


def get_company(
    *, session: Session, owner_id: uuid.UUID, company_id: uuid.UUID
) -> Company:
    company = session.get(Company, company_id)
    if not company or company.owner_id != owner_id:
        raise NotFoundError("Company not found")
    return company


def get_or_create_company_by_name(
    *, session: Session, owner_id: uuid.UUID, name: str
) -> Company:
    normalized = name.strip()
    stmt = select(Company).where(
        Company.owner_id == owner_id,
        func.lower(Company.name) == normalized.lower(),
    )
    existing = session.exec(stmt).first()
    if existing:
        return existing

    company = Company(name=normalized, owner_id=owner_id)
    session.add(company)
    session.flush()
    return company


def create_company(
    *, session: Session, owner_id: uuid.UUID, data: CompanyCreate
) -> Company:
    company = Company.model_validate(data, update={"owner_id": owner_id})
    session.add(company)
    session.commit()
    session.refresh(company)
    return company


def update_company(
    *,
    session: Session,
    owner_id: uuid.UUID,
    company_id: uuid.UUID,
    data: CompanyUpdate,
) -> Company:
    company = get_company(session=session, owner_id=owner_id, company_id=company_id)
    update_dict = data.model_dump(exclude_unset=True)
    update_dict["updated_at"] = get_datetime_utc()
    company.sqlmodel_update(update_dict)
    session.add(company)
    session.commit()
    session.refresh(company)
    return company


def delete_company(
    *, session: Session, owner_id: uuid.UUID, company_id: uuid.UUID
) -> None:
    company = get_company(session=session, owner_id=owner_id, company_id=company_id)
    session.delete(company)
    session.commit()
