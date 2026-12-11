from datetime import datetime, timezone

from pymongo.errors import DuplicateKeyError

from app.models.collections import members_collection


def _clean_member(member):
    if not member:
        return None
    member.pop("_id", None)
    return member


def create_member(member_data, staff):
    data = member_data.model_dump()
    data["member_id"] = data["member_id"].strip().upper()
    data["full_name"] = data["full_name"].strip()
    data["phone"] = data["phone"].strip()
    data["email"] = data.get("email") or None
    data["address"] = data.get("address") or None
    data["is_active"] = True
    data["created_at"] = datetime.now(timezone.utc)
    data["updated_at"] = data["created_at"]
    data["created_by"] = staff.get("staff_id")

    try:
        members_collection.insert_one(data)
    except DuplicateKeyError:
        raise ValueError("Member ID already exists")

    return {
        "message": "Member registered successfully",
        "member": _clean_member(members_collection.find_one({"member_id": data["member_id"]}))
    }


def get_members(search=None, status=None):
    query = {}
    if status == "active":
        query["is_active"] = True
    elif status == "inactive":
        query["is_active"] = False

    if search and search.strip():
        value = search.strip()
        query["$or"] = [
            {"member_id": {"$regex": value, "$options": "i"}},
            {"full_name": {"$regex": value, "$options": "i"}},
            {"phone": {"$regex": value, "$options": "i"}},
        ]

    return [
        _clean_member(member)
        for member in members_collection.find(query).sort("created_at", -1)
    ]


def get_member(member_id):
    return _clean_member(members_collection.find_one({
        "member_id": member_id.strip().upper()
    }))


def update_member(member_id, update_data, staff):
    member = members_collection.find_one({"member_id": member_id.strip().upper()})
    if not member:
        raise ValueError("Member not found")

    updates = {
        key: value
        for key, value in update_data.items()
        if key in {"full_name", "phone", "email", "address", "is_active"}
    }

    if not updates:
        raise ValueError("No valid fields provided for update")

    if "full_name" in updates and updates["full_name"] is not None:
        updates["full_name"] = updates["full_name"].strip()
    if "phone" in updates and updates["phone"] is not None:
        updates["phone"] = updates["phone"].strip()
    if "email" in updates:
        updates["email"] = updates["email"] or None
    if "address" in updates:
        updates["address"] = updates["address"] or None

    updates["updated_at"] = datetime.now(timezone.utc)
    updates["updated_by"] = staff.get("staff_id")

    members_collection.update_one(
        {"member_id": member_id.strip().upper()},
        {"$set": updates}
    )

    updated = get_member(member_id)
    return {"message": "Member updated successfully", "member": updated}
