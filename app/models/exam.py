from sqlalchemy import Column, Integer, String, Date, Enum
from sqlalchemy.orm import relationship
import enum
from app.core.db import Base

class SessionEnum(str, enum.Enum):
    FN = "FN"
    AN = "AN"

class Exam(Base):
    __tablename__ = "exams"

    id = Column(Integer, primary_key=True, index=True)
    subject_code = Column(String(50), index=True)
    subject_name = Column(String(255))
    exam_date = Column(Date)
    session = Column(Enum(SessionEnum))
    
    # Many-to-many relationship with departments
    departments = relationship(
        "Department",
        secondary="exam_departments",
        backref="exams"
    )
