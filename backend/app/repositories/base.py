from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.schemas.common import PageParams


def paginate(db: Session, statement: Select, params: PageParams) -> tuple[list, int]:
    """Run a SELECT with a total count and page window. Returns (items, total)."""
    total = db.scalar(select(func.count()).select_from(statement.order_by(None).subquery())) or 0
    items = list(db.scalars(statement.limit(params.page_size).offset(params.offset)).unique().all())
    return items, total
