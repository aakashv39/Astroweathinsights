from typing import Any, Dict, Literal, Optional

from pydantic import BaseModel, EmailStr

Product = Literal["bnn_report", "varshphal_report", "consultation"]


class OrderCreate(BaseModel):
    """The price is looked up on the server from `product`; the browser never sends it."""
    product: Product
    # Validated per product: BnnBirthDetails for bnn_report, ReportRequest for varshphal_report.
    birth_details: Optional[Dict[str, Any]] = None
    # Where the finished report is emailed (required for report products).
    delivery_email: Optional[EmailStr] = None


class PaymentVerify(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
