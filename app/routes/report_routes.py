from datetime import datetime, time, timezone

from fastapi import APIRouter, Depends, Query, HTTPException
from bson import ObjectId

from app.models.collections import transactions_collection
from app.services.auth_dependencies import require_librarian_or_admin

router = APIRouter(prefix="/reports", tags=["Reports"])


def _serialize_mongo_values(value):
    """Convert MongoDB-only types into JSON-safe values recursively."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, dict):
        return {key: _serialize_mongo_values(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_serialize_mongo_values(item) for item in value]
    return value


def _date_bound(value: str | None, end_of_day: bool = False):
    if not value:
        return None
    try:
        parsed = datetime.strptime(value, "%Y-%m-%d").date()
        moment = datetime.combine(parsed, time.max if end_of_day else time.min)
        return moment.replace(tzinfo=timezone.utc)
    except ValueError:
        raise HTTPException(status_code=422, detail="Dates must use YYYY-MM-DD format.")


@router.get("/transactions")
def transaction_report(
    start_date: str | None = Query(default=None),
    end_date: str | None = Query(default=None),
    status: str | None = Query(default=None, pattern="^(issued|returned)$"),
    staff=Depends(require_librarian_or_admin),
):
    start = _date_bound(start_date)
    end = _date_bound(end_date, True)
    if start and end and start > end:
        raise HTTPException(status_code=422, detail="Start date cannot be after end date.")
    query = {}
    date_filter = {}
    if start:
        date_filter["$gte"] = start
    if end:
        date_filter["$lte"] = end
    if date_filter:
        query["issued_at"] = date_filter
    if status:
        query["status"] = status
    rows = list(transactions_collection.find(query, {"_id": 0}).sort("issued_at", -1).limit(2000))
    rows = _serialize_mongo_values(rows)
    rows = _serialize_mongo_values(rows)
    return {"count": len(rows), "items": rows}


@router.get("/overdue")
def overdue_report(staff=Depends(require_librarian_or_admin)):
    now = datetime.now(timezone.utc)
    rows = list(transactions_collection.find(
        {"status": "issued", "due_at": {"$lt": now}},
        {"_id": 0},
    ).sort("due_at", 1).limit(2000))
    rows = _serialize_mongo_values(rows)
    return {"count": len(rows), "items": rows}


@router.get("/fines")
def fine_report(
    payment_status: str | None = Query(default=None, pattern="^(pending|paid|not_applicable)$"),
    staff=Depends(require_librarian_or_admin),
):
    query = {"fine_amount": {"$gt": 0}}
    if payment_status:
        query["fine_status"] = payment_status
    rows = list(transactions_collection.find(query, {"_id": 0}).sort("returned_at", -1).limit(2000))
    pending = sum(float(row.get("fine_amount", 0)) for row in rows if row.get("fine_status") == "pending")
    paid = sum(float(row.get("fine_paid_amount", 0)) for row in rows if row.get("fine_status") == "paid")
    return {"count": len(rows), "pending_amount": pending, "collected_amount": paid, "items": rows}


@router.get("/members")
def member_activity_report(
    member_id: str | None = Query(default=None, max_length=40),
    staff=Depends(require_librarian_or_admin),
):
    query = {"member_id": member_id.strip().upper()} if member_id and member_id.strip() else {}
    rows = list(transactions_collection.find(query, {"_id": 0}).sort("issued_at", -1).limit(2000))
    rows = _serialize_mongo_values(rows)
    return {"count": len(rows), "items": rows}
