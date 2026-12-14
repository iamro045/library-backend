from fastapi import APIRouter, Depends, HTTPException

from app.services.auth_dependencies import require_librarian_or_admin
from app.services.email_service import send_test_email

router = APIRouter(prefix="/notifications", tags=["Email Notifications"])


@router.post("/test-email")
def test_email(staff=Depends(require_librarian_or_admin)):
    if not send_test_email():
        raise HTTPException(
            status_code=503,
            detail="Test email could not be sent. Check SMTP configuration and email_notifications logs."
        )
    return {"message": "Test email sent successfully."}
