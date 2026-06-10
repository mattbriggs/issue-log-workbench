"""Concrete SQLAlchemy repository implementations — EAV schema."""
from __future__ import annotations

import logging

from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from issue_workbench.domain.models import (
    ActionItem,
    Attachment,
    Column,
    Decision,
    Issue,
    IssueValue,
    Link,
    SourceRecord,
    _infer_col_type,
)
from issue_workbench.domain.repositories import (
    AbstractActionItemRepository,
    AbstractAttachmentRepository,
    AbstractColumnRepository,
    AbstractDecisionRepository,
    AbstractIssueRepository,
    AbstractLinkRepository,
    AbstractSourceRecordRepository,
)
from issue_workbench.domain.schemas import IssueListParams

logger = logging.getLogger(__name__)

# Eager-load options used on every Issue query so that issue.values works.
_ISSUE_LOAD = [
    selectinload(Issue.issue_values),
    selectinload(Issue.links),
    selectinload(Issue.attachments),
    selectinload(Issue.decisions),
    selectinload(Issue.action_items),
]

# Light-weight load for list views (no child entities).
_ISSUE_LIST_LOAD = [selectinload(Issue.issue_values)]


class SQLAlchemyColumnRepository(AbstractColumnRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> Column | None:
        return self.db.get(Column, id)

    def list_all(self) -> list[Column]:
        return self.db.query(Column).order_by(Column.display_order, Column.id).all()

    def list_ordered(self) -> list[Column]:
        return self.list_all()

    def get_by_name(self, name: str) -> Column | None:
        return self.db.query(Column).filter(Column.name == name).first()

    def get_or_create(self, name: str) -> Column:
        col = self.db.query(Column).filter(Column.name == name).first()
        if col is None:
            max_order = self.db.query(func.max(Column.display_order)).scalar() or -1
            col = Column(
                name=name,
                col_type=_infer_col_type(name),
                display_order=max_order + 1,
            )
            self.db.add(col)
            self.db.flush()  # Get id without committing
        return col

    def update_type(self, id: int, col_type: str) -> Column | None:
        col = self.db.get(Column, id)
        if col is None:
            return None
        col.col_type = col_type
        self.db.commit()
        self.db.refresh(col)
        return col

    def save(self, entity: Column) -> Column:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        col = self.db.get(Column, id)
        if col is None:
            return False
        self.db.delete(col)
        self.db.commit()
        return True


class SQLAlchemyIssueRepository(AbstractIssueRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> Issue | None:
        return (
            self.db.query(Issue)
            .options(*_ISSUE_LOAD)
            .filter(Issue.id == id)
            .first()
        )

    def list_all(self) -> list[Issue]:
        return (
            self.db.query(Issue)
            .options(*_ISSUE_LIST_LOAD)
            .order_by(Issue.id)
            .all()
        )

    def list_filtered(self, params: IssueListParams) -> tuple[list[Issue], int]:
        query = self.db.query(Issue)

        if params.search:
            term = f"%{params.search}%"
            query = (
                query
                .join(Issue.issue_values)
                .filter(IssueValue.value.ilike(term))
                .distinct()
            )

        if params.filter_col and params.filter_val is not None:
            col = self.db.query(Column).filter(Column.name == params.filter_col).first()
            if col:
                # Alias needed to avoid conflict with search join above
                from sqlalchemy.orm import aliased
                iv2 = aliased(IssueValue)
                query = (
                    query
                    .join(iv2, (iv2.issue_id == Issue.id) & (iv2.column_id == col.id))
                    .filter(iv2.value == params.filter_val)
                    .distinct()
                )

        total: int = query.count()

        sort_col = getattr(Issue, params.sort_by, None)
        if sort_col is None:
            sort_col = Issue.updated_at
        if params.sort_dir == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        offset = (params.page - 1) * params.page_size
        items = (
            query
            .options(*_ISSUE_LIST_LOAD)
            .offset(offset)
            .limit(params.page_size)
            .all()
        )
        return items, total

    def save(self, entity: Issue) -> Issue:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def set_value(self, issue: Issue, column: Column, value: str) -> None:
        iv = (
            self.db.query(IssueValue)
            .filter(
                IssueValue.issue_id == issue.id,
                IssueValue.column_id == column.id,
            )
            .first()
        )
        if iv is None:
            iv = IssueValue(issue_id=issue.id, column_id=column.id, value=value)
            self.db.add(iv)
        else:
            iv.value = value
        # Caller commits (batch import) or we commit here for single-row edits.
        self.db.flush()

    def delete(self, id: int) -> bool:
        entity = self.db.get(Issue, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True

    def delete_all(self) -> int:
        count: int = self.db.query(Issue).count()
        self.db.query(Issue).delete(synchronize_session=False)
        self.db.commit()
        return count


# ---------------------------------------------------------------------------
# Unchanged child-entity repositories
# ---------------------------------------------------------------------------


class SQLAlchemyLinkRepository(AbstractLinkRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> Link | None:
        return self.db.get(Link, id)

    def list_all(self) -> list[Link]:
        return self.db.query(Link).all()

    def list_for_issue(self, issue_id: int) -> list[Link]:
        return self.db.query(Link).filter(Link.issue_id == issue_id).all()

    def save(self, entity: Link) -> Link:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        entity = self.db.get(Link, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemyAttachmentRepository(AbstractAttachmentRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> Attachment | None:
        return self.db.get(Attachment, id)

    def list_all(self) -> list[Attachment]:
        return self.db.query(Attachment).all()

    def list_for_issue(self, issue_id: int) -> list[Attachment]:
        return self.db.query(Attachment).filter(Attachment.issue_id == issue_id).all()

    def save(self, entity: Attachment) -> Attachment:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        entity = self.db.get(Attachment, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemyDecisionRepository(AbstractDecisionRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> Decision | None:
        return self.db.get(Decision, id)

    def list_all(self) -> list[Decision]:
        return self.db.query(Decision).all()

    def list_for_issue(self, issue_id: int) -> list[Decision]:
        return self.db.query(Decision).filter(Decision.issue_id == issue_id).all()

    def save(self, entity: Decision) -> Decision:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        entity = self.db.get(Decision, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemyActionItemRepository(AbstractActionItemRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> ActionItem | None:
        return self.db.get(ActionItem, id)

    def list_all(self) -> list[ActionItem]:
        return self.db.query(ActionItem).all()

    def list_for_issue(self, issue_id: int) -> list[ActionItem]:
        return self.db.query(ActionItem).filter(ActionItem.issue_id == issue_id).all()

    def save(self, entity: ActionItem) -> ActionItem:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        entity = self.db.get(ActionItem, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True


class SQLAlchemySourceRecordRepository(AbstractSourceRecordRepository):
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, id: int) -> SourceRecord | None:
        return self.db.get(SourceRecord, id)

    def get_by_issue_id(self, issue_id: int) -> SourceRecord | None:
        return (
            self.db.query(SourceRecord)
            .filter(SourceRecord.issue_id == issue_id)
            .first()
        )

    def list_all(self) -> list[SourceRecord]:
        return self.db.query(SourceRecord).all()

    def save(self, entity: SourceRecord) -> SourceRecord:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def delete(self, id: int) -> bool:
        entity = self.db.get(SourceRecord, id)
        if entity is None:
            return False
        self.db.delete(entity)
        self.db.commit()
        return True
