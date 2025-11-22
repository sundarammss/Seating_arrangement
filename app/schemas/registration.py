from pydantic import BaseModel

class RegistrationCreate(BaseModel):
    exam_id: int
    register_no: str  # student register no

class Registration(BaseModel):
    id: int
    exam_id: int
    student_id: int

    class Config:
        from_attributes = True
