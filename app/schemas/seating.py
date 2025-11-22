from pydantic import BaseModel

class SeatingByRoomRequest(BaseModel):
    exam_date: str  # or date, but keep string for query fallback
    session: str
    room_code: str

class SeatingEntry(BaseModel):
    seat_no: int
    student_register_no: str
    student_name: str
    department_code: str | None
    subject_code: str
    subject_name: str

class SeatingByRoomResponse(BaseModel):
    room: str
    exam_date: str
    session: str
    seats: list[SeatingEntry]
