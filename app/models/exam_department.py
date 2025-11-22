from sqlalchemy import Column, Integer, ForeignKey, Table
from app.core.db import Base

# Association table for many-to-many relationship between Exam and Department
exam_departments = Table(
    'exam_departments',
    Base.metadata,
    Column('exam_id', Integer, ForeignKey('exams.id'), primary_key=True),
    Column('department_id', Integer, ForeignKey('departments.id'), primary_key=True)
)
