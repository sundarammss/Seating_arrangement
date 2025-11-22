from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List

from app.api import get_db
from app.models.registration import ExamRegistration
from app.models.exam import Exam
from app.models.student import Student
from app.schemas.registration import RegistrationCreate, Registration as RegistrationSchema

router = APIRouter()

@router.post("/bulk", response_model=List[RegistrationSchema])
def create_registrations_bulk(
    regs: List[RegistrationCreate], db: Session = Depends(get_db)
):
    created = []
    for r in regs:
        exam = db.query(Exam).filter(Exam.id == r.exam_id).first()
        if not exam:
            raise HTTPException(status_code=400, detail=f"Exam {r.exam_id} not found")

        student = (
            db.query(Student)
            .filter(Student.register_no == r.register_no)
            .first()
        )
        if not student:
            raise HTTPException(
                status_code=400,
                detail=f"Student with register_no {r.register_no} not found",
            )

        existing = (
            db.query(ExamRegistration)
            .filter(
                ExamRegistration.exam_id == exam.id,
                ExamRegistration.student_id == student.id,
            )
            .first()
        )
        if existing:
            created.append(existing)
            continue

        reg = ExamRegistration(exam_id=exam.id, student_id=student.id)
        db.add(reg)
        created.append(reg)

    db.commit()
    for c in created:
        db.refresh(c)

    return created
