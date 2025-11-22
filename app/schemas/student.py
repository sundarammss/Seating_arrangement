from pydantic import BaseModel
from typing import Optional

class StudentBase(BaseModel):
    register_no: str
    name: str
    department_code: str | None = None
    department_name: str | None = None
    batch_year: Optional[int] = None  # e.g., 2023, 2024

class StudentCreate(StudentBase):
    pass

class Student(StudentBase):
    id: int

    class Config:
        from_attributes = True
