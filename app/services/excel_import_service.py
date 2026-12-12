from openpyxl import load_workbook
from app.models.collections import books_collection, book_copies_collection
from pymongo.errors import BulkWriteError


EXCEL_FILE = "data/Gayatri_BookNo_Barcode(1).xlsx"


def preview_excel_import():
    workbook = load_workbook(
        EXCEL_FILE,
        data_only=True
    )

    sheet = workbook["Book Catalog"]
    records = []
    seen_ids = set()

    for row in sheet.iter_rows(
        min_row=3,
        min_col=2,
        max_col=7,
        values_only=True
    ):
        book_id, title, author, publication, price, barcode = row

        if not book_id or not title:
            continue

        book_id = str(book_id).strip()

        if book_id in seen_ids:
            continue

        seen_ids.add(book_id)

        records.append({
            "book_id": book_id,
            "title": str(title).strip(),
            "author": str(author).strip() if author else None,
            "publication": str(publication).strip() if publication else None,
            "price": float(price) if isinstance(price, (int, float)) else None,
            "barcode": book_id
        })

    workbook.close()
    return records


def import_books_from_excel():
    records = preview_excel_import()

    if not records:
        return {"message": "No valid records found"}

    record_ids = [record["book_id"] for record in records]

    existing_ids = {
        book["book_id"]
        for book in books_collection.find(
            {"book_id": {"$in": record_ids}},
            {"book_id": 1}
        )
    }

    new_records = [
        record for record in records
        if record["book_id"] not in existing_ids
    ]

    books_inserted = 0
    if new_records:
        try:
            result = books_collection.insert_many(new_records, ordered=False)
            books_inserted = len(result.inserted_ids)
        except BulkWriteError as error:
            books_inserted = error.details.get("nInserted", 0)

    # Every Excel row represents exactly one physical copy.
    # Create only missing copy records; never overwrite an existing copy's status.
    books = list(books_collection.find(
        {"book_id": {"$in": record_ids}},
        {"_id": 1, "book_id": 1, "barcode": 1}
    ))

    existing_barcodes = {
        copy["barcode"]
        for copy in book_copies_collection.find(
            {"barcode": {"$in": [book.get("barcode") for book in books if book.get("barcode")]}},
            {"barcode": 1}
        )
    }

    new_copies = [
        {
            "book_id": book["_id"],
            "barcode": book["barcode"],
            "status": "available",
            "shelf_location": None
        }
        for book in books
        if book.get("barcode") and book["barcode"] not in existing_barcodes
    ]

    copies_inserted = 0
    if new_copies:
        try:
            result = book_copies_collection.insert_many(new_copies, ordered=False)
            copies_inserted = len(result.inserted_ids)
        except BulkWriteError as error:
            copies_inserted = error.details.get("nInserted", 0)

    return {
        "total_valid_records": len(records),
        "books_already_in_database": len(existing_ids),
        "books_inserted": books_inserted,
        "physical_copies_already_registered": len(existing_barcodes),
        "physical_copies_registered": copies_inserted
    }
