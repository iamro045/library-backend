from datetime import datetime, timedelta, timezone
from uuid import uuid4

from bson import ObjectId
from pymongo import ReturnDocument

FINE_PER_DAY = 5  # INR per overdue calendar day

from app.services.email_service import send_email

from app.models.collections import (
    books_collection,
    book_copies_collection,
    members_collection,
    students_collection,
    transactions_collection,
)


def _transaction_view(transaction):
    if not transaction:
        return None
    transaction.pop("_id", None)
    if isinstance(transaction.get("copy_id"), ObjectId):
        transaction["copy_id"] = str(transaction["copy_id"])
    if isinstance(transaction.get("book_object_id"), ObjectId):
        transaction.pop("book_object_id", None)
    return transaction


def issue_book(barcode: str, loan_days: int, staff, member_id: str | None = None, student_id: str | None = None):
    barcode = barcode.strip()
    borrower = None
    borrower_id = None
    borrower_type = None

    if student_id:
        student_id = student_id.strip().upper()
        borrower = students_collection.find_one({"student_id": student_id, "is_active": True})
        if not borrower:
            raise ValueError("Active student not found. Check the Student ID or student status.")
        borrower_id = student_id
        borrower_type = "student"
    elif member_id:
        member_id = member_id.strip().upper()
        borrower = members_collection.find_one({"member_id": member_id, "is_active": True})
        if not borrower:
            raise ValueError("Active member not found. Check the Member ID or member status.")
        borrower_id = member_id
        borrower_type = "member"
    else:
        raise ValueError("Provide a Student ID or Member ID.")

    copy = book_copies_collection.find_one({"barcode": barcode})
    if not copy:
        raise ValueError("Physical book copy not found. Register this barcode as a book copy first.")

    if copy.get("status", "available") != "available":
        raise ValueError(f"This copy is not available (current status: {copy.get('status', 'unknown')}).")

    book = books_collection.find_one({"_id": copy["book_id"]})
    if not book or book.get("is_deleted", False):
        raise ValueError("The catalogue book linked to this copy is unavailable.")

    now = datetime.now(timezone.utc)
    transaction = {
        "transaction_id": str(uuid4()),
        "member_id": borrower_id if borrower_type == "member" else None,
        "student_id": borrower_id if borrower_type == "student" else None,
        "borrower_type": borrower_type,
        "member_name": borrower.get("full_name"),
        "member_email": borrower.get("email"),
        "student_name": borrower.get("full_name") if borrower_type == "student" else None,
        "student_email": borrower.get("email") if borrower_type == "student" else None,
        "copy_id": copy["_id"],
        "barcode": barcode,
        "book_id": str(book.get("book_id", "")),
        "book_title": book.get("title"),
        "issued_at": now,
        "due_at": now + timedelta(days=loan_days),
        "returned_at": None,
        "status": "issued",
        "issued_by": staff.get("staff_id"),
        "returned_by": None,
    }

    # Conditional update prevents two staff members issuing the same copy concurrently.
    reserved = book_copies_collection.find_one_and_update(
        {"_id": copy["_id"], "status": "available"},
        {"$set": {"status": "issued", "updated_at": now}},
        return_document=ReturnDocument.AFTER
    )
    if not reserved:
        raise ValueError("This copy was just issued by another staff member. Refresh and try again.")

    try:
        transactions_collection.insert_one(transaction)
    except Exception:
        book_copies_collection.update_one(
            {"_id": copy["_id"], "status": "issued"},
            {"$set": {"status": "available", "updated_at": datetime.now(timezone.utc)}}
        )
        raise

    notification_email = transaction.get("student_email") or transaction.get("member_email")
    if notification_email:
        send_email(
            notification_email,
            "LibraDesk: Book issue confirmation",
            f"Hello {transaction.get('member_name') or 'Member'},\\n\\n"
            f'The book "{transaction.get("book_title")}" (barcode: {barcode}) '
            f'was issued to you. Due date: {transaction["due_at"].date().isoformat()}.\\n\\n'
            "Please return the book on or before the due date.\\nLibraDesk Library",
            "issue_confirmation",
            transaction["transaction_id"],
        )

    return {
        "message": "Book issued successfully",
        "transaction": _transaction_view(transaction.copy())
    }


def return_book(barcode: str, staff):
    barcode = barcode.strip()
    transaction = transactions_collection.find_one({
        "barcode": barcode,
        "status": "issued"
    })
    if not transaction:
        raise ValueError("No active issue transaction found for this barcode.")

    now = datetime.now(timezone.utc)
    due_at = transaction.get("due_at")
    overdue_days = max(0, (now.date() - due_at.date()).days) if due_at else 0
    fine_amount = overdue_days * FINE_PER_DAY

    updated = transactions_collection.find_one_and_update(
        {"_id": transaction["_id"], "status": "issued"},
        {"$set": {
            "status": "returned",
            "returned_at": now,
            "returned_by": staff.get("staff_id"),
            "overdue_days": overdue_days,
            "fine_per_day": FINE_PER_DAY,
            "fine_amount": fine_amount,
            "fine_status": "pending" if fine_amount > 0 else "not_applicable",
            "fine_paid_at": None,
        }},
        return_document=ReturnDocument.AFTER
    )
    if not updated:
        raise ValueError("This book has already been returned. Refresh the transaction list.")

    copy_result = book_copies_collection.update_one(
        {"_id": transaction["copy_id"], "status": "issued"},
        {"$set": {"status": "available", "updated_at": now}}
    )
    if copy_result.modified_count != 1:
        # Keep the transaction visible as returned, but report an inventory inconsistency.
        raise RuntimeError("Return recorded, but copy availability could not be updated. Inventory reconciliation is required.")

    notification_email = transaction.get("student_email") or transaction.get("member_email")
    if notification_email:
        send_email(
            notification_email,
            "LibraDesk: Book return confirmation",
            f"Hello {transaction.get('member_name') or 'Member'},\\n\\n"
            f'The book "{transaction.get("book_title")}" (barcode: {barcode}) '
            "has been marked as returned.\\n"
            f"Overdue days: {overdue_days}\\nFine amount: ₹{fine_amount:.2f}\\n\\n"
            "LibraDesk Library",
            "return_confirmation",
            transaction["transaction_id"],
        )

    return {
        "message": "Book returned successfully",
        "transaction": _transaction_view(updated)
    }


def get_transactions(status=None, search=None):
    query = {}
    if status in {"issued", "returned"}:
        query["status"] = status
    if search and search.strip():
        term = search.strip()
        query["$or"] = [
            {"member_id": {"$regex": term, "$options": "i"}},
            {"student_id": {"$regex": term, "$options": "i"}},
            {"member_name": {"$regex": term, "$options": "i"}},
            {"book_title": {"$regex": term, "$options": "i"}},
            {"barcode": {"$regex": term, "$options": "i"}},
            {"transaction_id": {"$regex": term, "$options": "i"}},
        ]
    return [
        _transaction_view(item)
        for item in transactions_collection.find(query).sort("issued_at", -1).limit(500)
    ]


def pay_fine(transaction_id: str, payment_method: str, staff):
    now = datetime.now(timezone.utc)
    updated = transactions_collection.find_one_and_update(
        {
            "transaction_id": transaction_id,
            "status": "returned",
            "fine_status": "pending",
            "fine_amount": {"$gt": 0},
        },
        {"$set": {
            "fine_status": "paid",
            "fine_paid_at": now,
            "fine_paid_by": staff.get("staff_id"),
            "fine_payment_method": payment_method,
        }},
        return_document=ReturnDocument.AFTER
    )
    if not updated:
        raise ValueError("No unpaid fine found. It may already be paid or no fine is due.")

    # Store the exact collected amount as a numeric value from the transaction.
    amount = float(updated.get("fine_amount", 0))
    transactions_collection.update_one(
        {"transaction_id": transaction_id, "fine_status": "paid"},
        {"$set": {"fine_paid_amount": amount}}
    )
    updated["fine_paid_amount"] = amount
    return {
        "message": f"Fine payment of ₹{amount:.2f} recorded successfully.",
        "transaction": _transaction_view(updated)
    }
