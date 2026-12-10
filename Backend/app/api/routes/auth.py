"""Website login: phone OTP against the shared `users` table (same account as the mobile app).

The SMS goes through the provider the admin setting `otpProvider` selects, as in the app:
  firebase -> the browser runs Firebase phone auth, then POST /auth/firebase/verify
  msg91    -> POST /auth/otp/send, then POST /auth/otp/verify
Tester numbers always use the msg91 pair with the fixed test code (no SMS).

"Continue with Google" (same as the app): the browser signs in with Google through Firebase
and sends the ID token to POST /auth/google/verify; the account is found (or created) by email.
"""

from fastapi import APIRouter, Depends, HTTPException

from app import schemas
from app.core import security
from app.services import otp as otp_service
from app.services import users as user_service

router = APIRouter(tags=["Auth"])


async def _login(country_code: str, contact_no: str) -> dict:
    try:
        user = await user_service.get_or_create_customer(country_code, contact_no)
    except user_service.NotACustomerError:
        raise HTTPException(
            status_code=403,
            detail="This number is registered as a partner account. Please use a different number.",
        )
    return {
        "access_token": security.create_access_token(user.id),
        "token_type": "bearer",
        "user": user,
    }


@router.get("/auth/otp/config")
async def otp_config():
    """Which SMS provider the login screen should use."""
    return {"provider": await otp_service.provider()}


@router.post("/auth/otp/check")
async def otp_check(data: schemas.OtpSend):
    """Tells the login screen to use the server code (msg91 flow) for tester numbers."""
    return {"testNumber": otp_service.is_test_number(data.contactNo)}


@router.post("/auth/otp/send")
async def send_otp(data: schemas.OtpSend):
    await otp_service.send_otp(data.countryCode, data.contactNo)
    return {"status": "sent"}


@router.post("/auth/otp/verify", response_model=schemas.Token)
async def verify_otp(data: schemas.OtpVerify):
    await otp_service.verify_otp(data.countryCode, data.contactNo, data.otp)
    return await _login(data.countryCode, data.contactNo)


@router.post("/auth/firebase/verify", response_model=schemas.Token)
async def verify_firebase(data: schemas.FirebaseVerify):
    await otp_service.verify_firebase(data.countryCode, data.contactNo, data.idToken)
    return await _login(data.countryCode, data.contactNo)


@router.post("/auth/google/verify", response_model=schemas.Token)
async def verify_google(data: schemas.GoogleVerify):
    who = await otp_service.verify_google(data.idToken)
    try:
        user = await user_service.get_or_create_customer_by_email(who["email"], who["name"])
    except user_service.NotACustomerError:
        raise HTTPException(
            status_code=403,
            detail="This Google account is registered as a partner account. Please use a different account.",
        )
    return {"access_token": security.create_access_token(user.id), "token_type": "bearer", "user": user}


@router.get("/users/me", response_model=schemas.User)
async def read_users_me(current_user: schemas.User = Depends(security.get_current_user)):
    return current_user
