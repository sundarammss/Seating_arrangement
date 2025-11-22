from pydantic import BaseModel
from datetime import date
from typing import List, Dict

class DepartmentBatch(BaseModel):
    """Represents a department-batch combination"""
    department_code: str
    batch_year: int

class ExamBase(BaseModel):
    subject_code: str
    subject_name: str
    exam_date: date
    session: str

class ExamCreate(ExamBase):
    department_batches: List[DepartmentBatch] = []  # List of department-batch combinations

class Exam(ExamBase):
    id: int
    department_batches: List[DepartmentBatch] = []

    class Config:
        from_attributes = True
