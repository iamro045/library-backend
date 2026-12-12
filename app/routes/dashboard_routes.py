from datetime import datetime, timezone

from fastapi import APIRouter, Depends

from app.models.collections import (
    books_collection,
    book_copies_collection,
    members_collection,
    transactions_collection,
)
from app.services.auth_dependencies import require_librarian_or_admin

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats(current_staff=Depends(require_librarian_or_admin)):
    inventory_filter = {
        "book_id": {"$exists": True, "$nin": [None, "TEST001"]},
        "is_active": {"$ne": False},
    }
    now = datetime.now(timezone.utc)

    total_titles = books_collection.count_documents(inventory_filter)
    total_copies = book_copies_collection.count_documents({})
    available_copies = book_copies_collection.count_documents({"status": "available"})
    issued_copies = book_copies_collection.count_documents({"status": "issued"})
    active_members = members_collection.count_documents({"is_active": True})
    inactive_members = members_collection.count_documents({"is_active": False})
    overdue_books = transactions_collection.count_documents({
        "status": "issued",
        "due_at": {"$lt": now},
    })
    pending_fines = list(transactions_collection.aggregate([
        {"$match": {"fine_status": "pending", "fine_amount": {"$gt": 0}}},
        {"$group": {"_id": None, "amount": {"$sum": "$fine_amount"}, "count": {"$sum": 1}}},
    ]))
    fine_summary = pending_fines[0] if pending_fines else {}

    return {
        "total_titles": total_titles,
        "total_copies": total_copies,
        "available_copies": available_copies,
        "issued_copies": issued_copies,
        "active_members": active_members,
        "inactive_members": inactive_members,
        "overdue_books": overdue_books,
        "pending_fine_amount": float(fine_summary.get("amount", 0)),
        "pending_fine_count": int(fine_summary.get("count", 0)),
    }


@router.get("/recent-activity")
def get_recent_activity(current_staff=Depends(require_librarian_or_admin)):
    transactions = list(
        transactions_collection.find(
            {},
            {
                "_id": 0,
                "transaction_id": 1,
                "book_title": 1,
                "member_name": 1,
                "member_id": 1,
                "barcode": 1,
                "status": 1,
                "issued_at": 1,
                "returned_at": 1,
                "fine_amount": 1,
                "fine_status": 1,
            },
        ).sort("issued_at", -1).limit(8)
    )
    return transactions
