from datetime import date
from pydantic import BaseModel
from typing import List, Optional

class DateSession(BaseModel):
    exam_date: date
    session: str  # "FN" or "AN"

class SeatingGenerateRequest(BaseModel):
    exam_date: date
    session: str  # "FN" or "AN"
    room_codes: Optional[List[str]] = None  # Optional list of room codes to use
