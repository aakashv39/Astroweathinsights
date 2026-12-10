from fastapi import APIRouter, Depends, HTTPException

from app import schemas
from app.core import security
from app.db import mysql

router = APIRouter(tags=["Consultations"])


@router.post("/consultation")
async def request_consultation(data: schemas.ConsultationCreate,
                               current_user: schemas.User = Depends(security.get_current_user)):
    try:
        async with mysql.begin() as conn:
            result = await conn.execute(mysql.web_consultations.insert().values(
                user_id=current_user.id, details=data.model_dump()))
        return {"status": "success", "id": str(result.inserted_primary_key[0])}
    except Exception as e:
        print(f"Consultation request error: {e}")
        raise HTTPException(status_code=500, detail="Failed to save consultation request")
