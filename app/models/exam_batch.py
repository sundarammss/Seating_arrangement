from sqlalchemy import Column, Integer, String, ForeignKey, Table
from app.core.db import Base

# Association table for many-to-many relationship between Exam and Batch
exam_batches = Table(
    'exam_batches',
    Base.metadata,
    Column('exam_id', Integer, ForeignKey('exams.id'), primary_key=True),
    Column('batch_id', Integer, ForeignKey('batches.id'), primary_key=True)
)

# Combined constraint model for exam department-batch combinations
class ExamDepartmentBatch(Base):
    __tablename__ = "exam_department_batches"
    
    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id"), nullable=False)
    department_code = Column(String(50), nullable=False)  # Store code directly for simplicity
    batch_year = Column(Integer, nullable=False)  # e.g., 2023, 2024
