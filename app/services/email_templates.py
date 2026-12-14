from html import escape

UNIVERSITY_NAME = "Kavayitri Bahinabai Chaudhari North Maharashtra University"
UNIVERSITY_LOCATION = "Jalgaon, Maharashtra"
LOGO_URL = "https://raw.githubusercontent.com/iamro045/library-frontend/feature/member-management/src/assets/university-header.jpg"


def _value(value):
    return escape(str(value)) if value not in (None, "") else "Not available"


def build_transaction_email_html(
    heading: str,
    intro: str,
    borrower_name: str,
    borrower_id: str,
    book_title: str,
    book_id: str,
    barcode: str,
    author: str,
    publication: str,
    event_date: str,
    event_label: str,
    status_label: str,
    overdue_days: int | None = None,
    fine_amount: float | None = None,
) -> str:
    fine_section = ""
    if fine_amount is not None:
        fine_section = f"""
        <tr><td style="padding:11px 14px;color:#64748b;">Overdue days</td>
            <td style="padding:11px 14px;text-align:right;font-weight:600;">{overdue_days or 0}</td></tr>
        <tr><td style="padding:11px 14px;color:#64748b;">Fine amount</td>
            <td style="padding:11px 14px;text-align:right;font-weight:700;color:#9a3412;">₹{fine_amount:.2f}</td></tr>"""

    return f"""<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:24px 10px;background:#f1f5f9;font-family:Arial,Helvetica,sans-serif;color:#172033;">
<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:620px;margin:0 auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:14px;overflow:hidden;">
<tr><td style="padding:22px 26px;text-align:center;background:#ffffff;border-bottom:4px solid #174a7e;">
<img src="{LOGO_URL}" alt="University header" style="display:block;width:100%;max-width:540px;height:auto;margin:0 auto 14px;">
<div style="font-size:17px;line-height:1.4;font-weight:700;color:#173b63;">{UNIVERSITY_NAME}</div>
<div style="font-size:12px;color:#64748b;margin-top:4px;">{UNIVERSITY_LOCATION}</div>
<div style="font-size:12px;letter-spacing:1.4px;text-transform:uppercase;color:#64748b;margin-top:12px;">Library Notification • LibraDesk</div>
</td></tr>
<tr><td style="padding:28px 28px 10px;">
<div style="display:inline-block;padding:7px 12px;border-radius:20px;background:#e8f5ee;color:#17633a;font-size:12px;font-weight:700;">{_value(status_label)}</div>
<h1 style="font-size:24px;line-height:1.25;margin:16px 0 10px;color:#132d4f;">{_value(heading)}</h1>
<p style="font-size:15px;line-height:1.7;color:#475569;margin:0;">Hello <strong>{_value(borrower_name)}</strong>, {_value(intro)}</p>
</td></tr>
<tr><td style="padding:18px 28px 8px;">
<h2 style="font-size:15px;color:#173b63;margin:0 0 10px;">{_value(event_label)}</h2>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="border:1px solid #dbe4ee;border-radius:10px;border-collapse:separate;border-spacing:0;font-size:14px;">
<tr><td style="padding:11px 14px;color:#64748b;width:42%;border-bottom:1px solid #e8edf3;">Book title</td><td style="padding:11px 14px;font-weight:700;border-bottom:1px solid #e8edf3;">{_value(book_title)}</td></tr>
<tr><td style="padding:11px 14px;color:#64748b;border-bottom:1px solid #e8edf3;">Book ID</td><td style="padding:11px 14px;border-bottom:1px solid #e8edf3;">{_value(book_id)}</td></tr>
<tr><td style="padding:11px 14px;color:#64748b;border-bottom:1px solid #e8edf3;">Barcode</td><td style="padding:11px 14px;border-bottom:1px solid #e8edf3;">{_value(barcode)}</td></tr>
<tr><td style="padding:11px 14px;color:#64748b;border-bottom:1px solid #e8edf3;">Author</td><td style="padding:11px 14px;border-bottom:1px solid #e8edf3;">{_value(author)}</td></tr>
<tr><td style="padding:11px 14px;color:#64748b;">Publication</td><td style="padding:11px 14px;">{_value(publication)}</td></tr>
</table>
</td></tr>
<tr><td style="padding:18px 28px 8px;">
<h2 style="font-size:15px;color:#173b63;margin:0 0 10px;">Borrower details</h2>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#f8fafc;border-radius:10px;font-size:14px;">
<tr><td style="padding:10px 14px;color:#64748b;">Name</td><td style="padding:10px 14px;text-align:right;font-weight:600;">{_value(borrower_name)}</td></tr>
<tr><td style="padding:10px 14px;color:#64748b;">Student / Member ID</td><td style="padding:10px 14px;text-align:right;font-weight:600;">{_value(borrower_id)}</td></tr>
{fine_section}
</table>
</td></tr>
<tr><td style="padding:20px 28px 28px;">
<div style="padding:16px 18px;background:#eff6ff;border-left:4px solid #2563eb;border-radius:8px;">
<div style="font-size:12px;color:#475569;text-transform:uppercase;letter-spacing:1px;">{_value(event_label)}</div>
<div style="font-size:23px;font-weight:700;color:#174a7e;margin-top:5px;">{_value(event_date)}</div>
</div>
<p style="font-size:13px;line-height:1.7;color:#64748b;margin:18px 0 0;">Please keep this email for your records. For assistance, contact the university library staff.</p>
</td></tr>
<tr><td style="padding:18px 26px;text-align:center;background:#f8fafc;border-top:1px solid #e2e8f0;color:#64748b;font-size:12px;line-height:1.6;">
<strong style="color:#334155;">University Library</strong><br>{UNIVERSITY_NAME}<br>Powered by LibraDesk<br><span style="color:#94a3b8;">This is an automated notification. Please do not reply to this email.</span>
</td></tr>
</table></body></html>"""
