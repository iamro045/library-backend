from datetime import datetime, timezone

from pymongo import UpdateOne
from pymongo.errors import DuplicateKeyError

from app.models.collections import students_collection


def _student_view(student):
    if not student:
        return None
    student.pop("_id", None)
    return student


def create_student(student_data, staff):
    data = student_data.model_dump()
    data["student_id"] = data["student_id"].strip().upper()
    data["full_name"] = data["full_name"].strip()
    data["email"] = data["email"].strip().lower()
    data["mobile"] = data["mobile"].strip()
    now = datetime.now(timezone.utc)
    data.update({
        "is_active": True,
        "created_at": now,
        "updated_at": now,
        "created_by": staff.get("staff_id"),
    })
    try:
        students_collection.insert_one(data)
    except DuplicateKeyError:
        raise ValueError("Student ID already exists")
    return {"message": "Student registered successfully", "student": get_student(data["student_id"])}


def get_students(search=None, status=None):
    query = {}
    if status == "active":
        query["is_active"] = True
    elif status == "inactive":
        query["is_active"] = False
    if search and search.strip():
        term = search.strip()
        query["$or"] = [
            {"student_id": {"$regex": term, "$options": "i"}},
            {"full_name": {"$regex": term, "$options": "i"}},
            {"mobile": {"$regex": term, "$options": "i"}},
            {"email": {"$regex": term, "$options": "i"}},
        ]
    return [_student_view(item) for item in students_collection.find(query).sort("full_name", 1)]


def get_student(student_id):
    return _student_view(students_collection.find_one({
        "student_id": student_id.strip().upper()
    }))


def update_student(student_id, update_data, staff):
    normalized_id = student_id.strip().upper()
    student = students_collection.find_one({"student_id": normalized_id})
    if not student:
        raise ValueError("Student not found")

    updates = {
        key: value for key, value in update_data.items()
        if key in {"full_name", "email", "mobile", "is_active"} and value is not None
    }
    if not updates:
        raise ValueError("No valid fields provided for update")
    for key in ("full_name", "email", "mobile"):
        if key in updates:
            updates[key] = updates[key].strip()
    if "email" in updates:
        updates["email"] = updates["email"].lower()
    updates.update({
        "updated_at": datetime.now(timezone.utc),
        "updated_by": staff.get("staff_id"),
    })
    students_collection.update_one({"student_id": normalized_id}, {"$set": updates})
    return {"message": "Student updated successfully", "student": get_student(normalized_id)}


def import_students(records, staff):
    now = datetime.now(timezone.utc)
    operations = []
    for record in records:
        data = record.model_dump() if hasattr(record, "model_dump") else dict(record)
        student_id = str(data["student_id"]).strip().upper()
        student_data = {
            "student_id": student_id,
            "full_name": str(data["full_name"]).strip(),
            "email": str(data["email"]).strip().lower(),
            "mobile": str(data["mobile"]).strip(),
            "updated_at": now,
            "updated_by": staff.get("staff_id"),
        }
        operations.append(UpdateOne(
            {"student_id": student_id},
            {"$set": student_data, "$setOnInsert": {
                "is_active": True,
                "created_at": now,
                "created_by": staff.get("staff_id"),
            }},
            upsert=True,
        ))
    if not operations:
        return {"inserted_or_updated": 0}
    result = students_collection.bulk_write(operations, ordered=False)
    return {
        "inserted": result.upserted_count,
        "updated": result.modified_count,
        "matched": result.matched_count,
    }
