import re
from typing import Optional

from pydantic import BaseModel, field_validator


class User(BaseModel):
    """A row of the shared `users` table, as the website sees it."""
    id: int
    name: Optional[str] = None
    email: Optional[str] = None
    contactNo: Optional[str] = None
    countryCode: str = "+91"


class Token(BaseModel):
    access_token: str
    token_type: str
    user: Optional[User] = None


def _digits(value: str) -> str:
    return re.sub(r"\D", "", value or "")


class OtpSend(BaseModel):
    countryCode: str = "+91"
    contactNo: str

    @field_validator("countryCode")
    @classmethod
    def _cc(cls, v: str) -> str:
        d = _digits(v)
        if not 1 <= len(d) <= 4:
            raise ValueError("Invalid country code")
        return "+" + d

    @field_validator("contactNo")
    @classmethod
    def _no(cls, v: str) -> str:
        d = _digits(v)
        # The app stores numbers without the country code (max 10 digits for India).
        if not 6 <= len(d) <= 12:
            raise ValueError("Invalid mobile number")
        return d


class OtpVerify(OtpSend):
    otp: str

    @field_validator("otp")
    @classmethod
    def _otp(cls, v: str) -> str:
        d = _digits(v)
        if len(d) != 6:
            raise ValueError("OTP must be 6 digits")
        return d


class FirebaseVerify(OtpSend):
    """Firebase phone auth: the ID token the browser got after confirming the SMS code."""
    idToken: str

    @field_validator("idToken")
    @classmethod
    def _token(cls, v: str) -> str:
        v = (v or "").strip()
        if not 20 <= len(v) <= 4096:
            raise ValueError("Invalid sign-in token")
        return v


class GoogleVerify(BaseModel):
    """"Continue with Google": the Firebase ID token the browser got from the Google popup."""
    idToken: str

    @field_validator("idToken")
    @classmethod
    def _token(cls, v: str) -> str:
        v = (v or "").strip()
        if not 20 <= len(v) <= 4096:
            raise ValueError("Invalid sign-in token")
        return v
