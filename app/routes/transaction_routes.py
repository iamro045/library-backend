from fastapi import APIRouter, Depends, HTTPException, Query

from app.schemas.transaction_schema import IssueRequest, ReturnRequest, FinePaymentRequest
from app.services.auth_dependencies import require_librarian_or_admin
from app.services.transaction_service import issue_book, return_book, get_transactions, pay_fine

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("/issue", status_code=201)
def issue(
    request: IssueRequest,
    staff=Depends(require_librarian_or_admin)
):
    try:
        return issue_book(request.barcode, request.loan_days, staff, member_id=request.member_id, student_id=request.student_id)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))


@router.post("/return")
def return_copy(
    request: ReturnRequest,
    staff=Depends(require_librarian_or_admin)
):
    try:
        return return_book(request.barcode, staff)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
    except RuntimeError as error:
        raise HTTPException(status_code=500, detail=str(error))


@router.get("/")
def list_transactions(
    status: str | None = Query(default=None, pattern="^(issued|returned)$"),
    q: str | None = Query(default=None, max_length=120),
    staff=Depends(require_librarian_or_admin)
):
    return get_transactions(status, q)



@router.post("/{transaction_id}/pay-fine")
def record_fine_payment(
    transaction_id: str,
    request: FinePaymentRequest,
    staff=Depends(require_librarian_or_admin)
):
    try:
        return pay_fine(transaction_id, request.payment_method, staff)
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error))
