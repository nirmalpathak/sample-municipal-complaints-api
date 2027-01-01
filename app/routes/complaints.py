from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Complaint
from app.schemas import ComplaintCreate, ComplaintRead, ComplaintUpdate

router = APIRouter(prefix="/complaints", tags=["complaints"])


def _to_read(row: Complaint) -> ComplaintRead:
    now = datetime.now(timezone.utc)
    created = row.created_at if row.created_at.tzinfo else row.created_at.replace(tzinfo=timezone.utc)
    elapsed_hours = (now - created).total_seconds() / 3600.0
    breached = row.status != "resolved" and elapsed_hours > row.sla_hours

    return ComplaintRead(
        id=row.id,
        tracking_code=row.tracking_code,
        ward=row.ward,
        category=row.category,  # type: ignore[arg-type]
        summary=row.summary,
        channel=row.channel,  # type: ignore[arg-type]
        priority=row.priority,
        status=row.status,  # type: ignore[arg-type]
        sla_hours=row.sla_hours,
        created_at=created,
        resolved_at=row.resolved_at,
        sla_breached=breached,
    )


@router.post("", response_model=ComplaintRead, status_code=status.HTTP_201_CREATED)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db)):
    complaint = Complaint(**payload.model_dump())
    db.add(complaint)
    try:
        db.commit()
        db.refresh(complaint)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Complaint with tracking_code '{payload.tracking_code}' already exists",
        )
    return _to_read(complaint)


@router.get("", response_model=list[ComplaintRead])
def list_complaints(
    ward: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    breached_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = db.query(Complaint)
    if ward:
        stmt = stmt.filter(Complaint.ward == ward)
    if category:
        stmt = stmt.filter(Complaint.category == category)
    if status_filter:
        stmt = stmt.filter(Complaint.status == status_filter)

    rows = stmt.order_by(Complaint.id.desc()).limit(limit).all()
    items = [_to_read(r) for r in rows]
    if breached_only:
        items = [item for item in items if item.sla_breached]
    return items


@router.get("/summary")
def complaint_summary(db: Session = Depends(get_db)):
    rows = db.query(Complaint).all()
    by_status: dict[str, int] = {}
    by_ward: dict[str, int] = {}
    breached = 0

    for r in rows:
        by_status[r.status] = by_status.get(r.status, 0) + 1
        by_ward[r.ward] = by_ward.get(r.ward, 0) + 1
        if _to_read(r).sla_breached:
            breached += 1

    return {
        "total": len(rows),
        "sla_breached": breached,
        "by_status": by_status,
        "by_ward": by_ward,
    }


@router.get("/{complaint_id}", response_model=ComplaintRead)
def get_complaint(complaint_id: int, db: Session = Depends(get_db)):
    row = db.get(Complaint, complaint_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")
    return _to_read(row)


@router.patch("/{complaint_id}", response_model=ComplaintRead)
def update_complaint(complaint_id: int, payload: ComplaintUpdate, db: Session = Depends(get_db)):
    row = db.get(Complaint, complaint_id)
    if not row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Complaint not found")

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(row, field, value)

    if updates.get("status") == "resolved" and row.resolved_at is None:
        row.resolved_at = datetime.now(timezone.utc)
    elif "status" in updates and updates["status"] != "resolved":
        row.resolved_at = None

    db.commit()
    db.refresh(row)
    return _to_read(row)
