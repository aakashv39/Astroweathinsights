from pydantic import BaseModel


class ConsultationCreate(BaseModel):
    first_name: str
    last_name: str
    birth_month: str
    birth_day: str
    birth_year: str
    birth_hour: str
    birth_minutes: str
    birth_period: str  # AM/PM
    gender: str
    current_residence: str
    place_of_birth: str

