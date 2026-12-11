from app.models.collections import (
    books_collection,
    book_copies_collection,
    members_collection,
    users_collection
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

    users_collection.create_index("username", unique=True)
    users_collection.create_index(
        "email",
        unique=True,
        partialFilterExpression={"email": {"$type": "string"}}
    )

    print("Database indexes created successfully!")
