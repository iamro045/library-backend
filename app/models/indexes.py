from app.models.collections import (
    books_collection,
    book_copies_collection,
    members_collection,
    students_collection,
    transactions_collection,
    users_collection,
    email_notifications_collection,
)


def create_indexes():
    books_collection.create_index("book_id", unique=True)
    books_collection.create_index("barcode", unique=True)
    books_collection.create_index("title")

    book_copies_collection.create_index("barcode", unique=True)
    book_copies_collection.create_index("book_id")

    # Member ID is unique; phone is indexed but may be shared.
    members_collection.create_index("member_id", unique=True)
    members_collection.create_index("full_name")
    members_collection.create_index("phone")

    # Student ID is unique; mobile numbers may be shared.
    students_collection.create_index("student_id", unique=True)
    students_collection.create_index("full_name")
    students_collection.create_index("mobile")

    # Issue/return history
    transactions_collection.create_index("transaction_id", unique=True)
    transactions_collection.create_index([("barcode", 1), ("status", 1)])
    transactions_collection.create_index([("member_id", 1), ("issued_at", -1)])

    # Email delivery history and reminder deduplication support.
    email_notifications_collection.create_index([("reference_id", 1), ("notification_type", 1)])
    email_notifications_collection.create_index("created_at")

    users_collection.create_index("username", unique=True)
    users_collection.create_index(
        "email",
        unique=True,
        partialFilterExpression={"email": {"$type": "string"}}
    )

    print("Database indexes created successfully!")
