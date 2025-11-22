from collections import defaultdict
from datetime import date
from sqlalchemy.orm import Session
from typing import List, Optional

from app.models.exam import Exam, SessionEnum
from app.models.room import Room
from app.models.seating import SeatingArrangement
from app.models.student import Student
from app.models.department import Department
from app.models.batch import Batch
from app.models.exam_batch import ExamDepartmentBatch

def generate_seating_for_session(
    db: Session, 
    exam_date: date, 
    session: str, 
    room_codes: Optional[List[str]] = None
) -> int:
    """
    Generate seating arrangements for all exams on a specific date and session.
    Students are automatically included based on exam's department associations.
    No registration required - all students from specified departments attend.
    
    Args:
        db: Database session
        exam_date: Date of the exam
        session: Session (FN/AN)
        room_codes: Optional list of room codes to use. If None, uses all rooms.
    
    Returns:
        Number of students allocated
    """
    # Normalize session
    try:
        session_enum = SessionEnum(session)
    except ValueError:
        raise ValueError("Session must be 'FN' or 'AN'")

    # 1) Get exams for that date+session
    exams = (
        db.query(Exam)
        .filter(Exam.exam_date == exam_date, Exam.session == session_enum)
        .all()
    )
    if not exams:
        raise ValueError("No exams found for that date and session")

    exam_ids = [e.id for e in exams]

    # 2) Get all students from department-batch combinations associated with exams
    student_exam_pairs = []
    for exam in exams:
        # Get department-batch combinations for this exam
        dept_batches = db.query(ExamDepartmentBatch).filter(
            ExamDepartmentBatch.exam_id == exam.id
        ).all()
        
        if not dept_batches:
            raise ValueError(f"Exam '{exam.subject_code}' has no department-batch combinations assigned.")
        
        # For each department-batch combination, get matching students
        for dept_batch in dept_batches:
            # Get department
            dept = db.query(Department).filter(
                Department.code == dept_batch.department_code
            ).first()
            
            if not dept:
                continue
            
            # Get batch
            batch = db.query(Batch).filter(
                Batch.year == dept_batch.batch_year
            ).first()
            
            if not batch:
                continue
            
            # Get students from this specific department AND batch
            students = (
                db.query(Student)
                .filter(
                    Student.department_id == dept.id,
                    Student.batch_id == batch.id
                )
                .all()
            )
            
            # Create student-exam pairs
            for student in students:
                student_exam_pairs.append((student, exam))
    
    if not student_exam_pairs:
        raise ValueError("No students found for the specified exams, departments, and batches")

    # 3) Group students by department-batch for distribution
    dept_batch_groups = defaultdict(list)
    for student, exam in student_exam_pairs:
        dept = student.department
        batch = student.batch
        dept_key = dept.code if dept else "NODEPT"
        batch_key = batch.year if batch else "NOBATCH"
        group_key = f"{dept_key}_{batch_key}"
        # store tuple (student, exam, group_key)
        dept_batch_groups[group_key].append((student, exam, group_key))

    # 4) Round-robin merge of department-batch groups to mix students
    ordered = []
    while any(dept_batch_groups.values()):
        for group_key, arr in list(dept_batch_groups.items()):
            if arr:
                ordered.append(arr.pop(0))

    # 5) Get rooms (either specified rooms or all rooms)
    if room_codes:
        rooms = (
            db.query(Room)
            .filter(Room.code.in_(room_codes))
            .order_by(Room.code)
            .all()
        )
        if len(rooms) != len(room_codes):
            found_codes = {r.code for r in rooms}
            missing = set(room_codes) - found_codes
            raise ValueError(f"Rooms not found: {', '.join(missing)}")
    else:
        rooms = db.query(Room).order_by(Room.code).all()
    
    if not rooms:
        raise ValueError("No rooms available")

    # 6) Clear old seating for this date+session
    db.query(SeatingArrangement).filter(
        SeatingArrangement.exam_id.in_(exam_ids)
    ).delete(synchronize_session=False)

    # 7) Allocate seats
    allocations: list[SeatingArrangement] = []
    room_index = 0
    seat_no = 1

    for student, exam, _dept_code in ordered:
        if room_index >= len(rooms):
            raise ValueError("Not enough room capacity for all students")

        room = rooms[room_index]

        allocations.append(
            SeatingArrangement(
                exam_id=exam.id,
                room_id=room.id,
                student_id=student.id,
                seat_no=seat_no,
            )
        )

        seat_no += 1
        if seat_no > room.capacity:
            room_index += 1
            seat_no = 1

    db.add_all(allocations)
    db.commit()
    return len(allocations)