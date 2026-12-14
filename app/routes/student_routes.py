from io import BytesIO

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from openpyxl import load_workbook

from app.schemas.student_schema import StudentCreate, StudentUpdate
from app.services.auth_dependencies import require_librarian_or_admin
from app.services.student_service import (
    create_student,
    get_student,
    get_students,
    import_students,
    update_student,
)

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("/", status_code=201)
def add_student(student: StudentCreate, staff=Depends(require_librarian_or_admin)):
    try:
        return create_student(student, staff)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.get("/")
def list_students(
    q: str | None = Query(default=None, max_length=120),
    status: str | None = Query(default=None, pattern="^(active|inactive)$"),
    staff=Depends(require_librarian_or_admin),
):
    return get_students(q, status)


@router.get("/{student_id}")
def student_details(student_id: str, staff=Depends(require_librarian_or_admin)):
    student = get_student(student_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return student


@router.patch("/{student_id}")
def edit_student(
    student_id: str,
    student_update: StudentUpdate,
    staff=Depends(require_librarian_or_admin),
):
    try:
        return update_student(
            student_id,
            student_update.model_dump(exclude_unset=True),
            staff,
        )
    except ValueError as error:
        code = 404 if str(error) == "Student not found" else 400
        raise HTTPException(status_code=code, detail=str(error))


@router.post("/import/preview")
async def preview_student_import(
    file: UploadFile = File(...),
    staff=Depends(require_librarian_or_admin),
):
    if not file.filename or not file.filename.lower().endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Upload an .xlsx Excel file")
    try:
        contents = await file.read()
        workbook = load_workbook(BytesIO(contents), read_only=True, data_only=True)
        sheet = workbook.active
        rows = list(sheet.iter_rows(values_only=True))
        workbook.close()
    except Exception:
        raise HTTPException(status_code=400, detail="Unable to read Excel file")

    if not rows:
        raise HTTPException(status_code=400, detail="Excel file is empty")

    header = [str(value or "").strip().lower() for value in rows[0]]
    required = ["student id", "name", "email", "mobile number"]
    positions = {}
    for expected in required:
        if expected not in header:
            raise HTTPException(
                status_code=400,
                detail="Required columns: Student ID, Name, Email, Mobile Number",
            )
        positions[expected] = header.index(expected)

    preview, seen = [], set()
    for row_number, row in enumerate(rows[1:], start=2):
        values = [row[positions[key]] if positions[key] < len(row) else None for key in required]
        if not any(value is not None and str(value).strip() for value in values):
            continue
        student_id, name, email, mobile = [str(value or "").strip() for value in values]
        errors = []
        if not student_id:
            errors.append("Student ID is required")
        if not name:
            errors.append("Name is required")
        if not email or "@" not in email:
            errors.append("Valid email is required")
        if not mobile or len(mobile) < 7:
            errors.append("Valid mobile number is required")
        normalized_id = student_id.upper()
        if normalized_id in seen:
            errors.append("Duplicate Student ID in uploaded file")
        seen.add(normalized_id)
        existing = bool(normalized_id and get_student(normalized_id))
        preview.append({
            "row": row_number,
            "student_id": normalized_id,
            "full_name": name,
            "email": email.lower(),
            "mobile": mobile,
            "existing_record": existing,
            "action": "update" if existing else "insert",
            "valid": not errors,
            "errors": errors,
        })

    return {
        "total_rows": len(preview),
        "valid_rows": sum(1 for item in preview if item["valid"]),
        "invalid_rows": sum(1 for item in preview if not item["valid"]),
        "records": preview,
    }


@router.post("/import/confirm")
def confirm_student_import(
    records: list[StudentCreate],
    staff=Depends(require_librarian_or_admin),
):
    if not records:
        raise HTTPException(status_code=400, detail="No student records supplied")
    ids = [record.student_id.strip().upper() for record in records]
    if len(ids) != len(set(ids)):
        raise HTTPException(status_code=400, detail="Duplicate Student IDs in confirmation data")
    try:
        return {
            "message": "Student import completed",
            "results": import_students(records, staff),
        }
    except Exception:
        raise HTTPException(status_code=500, detail="Student import failed")
