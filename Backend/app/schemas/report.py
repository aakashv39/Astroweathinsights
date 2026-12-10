from typing import Optional

from pydantic import BaseModel, Field


class ReportRequest(BaseModel):
    """Birth details for the Tajik Varshphal report."""
    birth_date: str  # "YYYY-MM-DD"
    birth_time: str  # "HH:MM"
    lat: float
    lon: float
    timezone: str
    target_year: int
    client_name: str


class BnnBirthDetails(BaseModel):
    """Birth details for the Bhrigu Nandi Nadi report."""
    client_name: str = Field(..., min_length=1, max_length=100)
    year: int = Field(..., ge=1800, le=2100)
    month: int = Field(..., ge=1, le=12)
    day: int = Field(..., ge=1, le=31)
    hour: int = Field(..., ge=0, le=23)
    minute: int = Field(0, ge=0, le=59)
    timezone_offset: float = Field(5.5, ge=-14, le=14)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    place_name: Optional[str] = Field(None, max_length=200)


class ReportStatusResponse(BaseModel):
    order_id: str
    product: str
    payment_status: str
    # not_applicable | pending | generating | ready | emailed | failed
    report_status: str
    delivery_email: Optional[str] = None
    error: Optional[str] = None


class MyReport(BaseModel):
    """A paid report of the signed-in customer, bought on the website or in the app."""
    order_id: str
    product: str
    title: str
    source: str  # "website" | "app"
    client_name: Optional[str] = None
    created_at: str
    # pending | generating | ready | emailed | failed
    report_status: str
    downloadable: bool
