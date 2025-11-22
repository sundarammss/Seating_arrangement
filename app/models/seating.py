from sqlalchemy import Column, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from datetime import datetime
from app.core.db import Base

class SeatingArrangement(Base):
    __tablename__ = "seating_arrangements"

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("exams.id"))
    room_id = Column(Integer, ForeignKey("rooms.id"))
    student_id = Column(Integer, ForeignKey("students.id"))
    seat_no = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)

    exam = relationship("Exam")
    room = relationship("Room")
    student = relationship("Student")
