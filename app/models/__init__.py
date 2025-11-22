# Import all models to ensure they are registered with SQLAlchemy
from app.models.department import Department
from app.models.batch import Batch
from app.models.student import Student
from app.models.exam import Exam
from app.models.room import Room
from app.models.registration import ExamRegistration
from app.models.seating import SeatingArrangement
from app.models.exam_department import exam_departments
from app.models.exam_batch import exam_batches, ExamDepartmentBatch

__all__ = [
    "Department",
    "Batch",
    "Student", 
    "Exam",
    "Room",
    "ExamRegistration",
    "SeatingArrangement",
    "exam_departments",
    "exam_batches",
    "ExamDepartmentBatch"
]
