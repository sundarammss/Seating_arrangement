from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse, Response
from sqlalchemy.orm import Session
from datetime import date
import csv
import io

from app.api import get_db
from app.services.seating_service import generate_seating_for_session
from app.services.svg_generator import generate_exam_hall_svg
from app.models.room import Room
from app.models.seating import SeatingArrangement
from app.models.exam import Exam
from app.models.student import Student
from app.models.department import Department
from app.schemas.common import DateSession, SeatingGenerateRequest
from app.schemas.seating import SeatingByRoomResponse, SeatingEntry

router = APIRouter()

@router.post("/generate")
def generate_seating(req: SeatingGenerateRequest, db: Session = Depends(get_db)):
    """
    Generate seating arrangements for exams on a specific date and session.
    Students are automatically included based on exam's department associations.
    No registration required - all students from exam's departments will attend.
    
    Request body:
    - exam_date: Date of exam (YYYY-MM-DD)
    - session: FN or AN
    - room_codes: Optional list of room codes to use (e.g., ["A101", "B202"])
                 If not provided, all available rooms will be used.
    """
    try:
        count = generate_seating_for_session(
            db, 
            exam_date=req.exam_date, 
            session=req.session,
            room_codes=req.room_codes
        )
        return {"status": "ok", "allocated": count}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/available-rooms")
def get_available_rooms(
    exam_date: date,
    session: str,
    db: Session = Depends(get_db),
):
    """
    Get list of rooms that are available (not yet allocated) for a specific date and session.
    Returns both available and occupied rooms with their status.
    """
    from app.models.exam import SessionEnum
    
    try:
        session_enum = SessionEnum(session)
    except ValueError:
        raise HTTPException(status_code=400, detail="Session must be 'FN' or 'AN'")
    
    # Get all exams for this date and session
    exams = (
        db.query(Exam)
        .filter(Exam.exam_date == exam_date, Exam.session == session_enum)
        .all()
    )
    
    if not exams:
        # No exams scheduled, all rooms available
        all_rooms = db.query(Room).order_by(Room.code).all()
        return {
            "exam_date": str(exam_date),
            "session": session,
            "available_rooms": [
                {
                    "code": r.code,
                    "capacity": r.capacity,
                    "occupied_seats": 0,
                    "available_seats": r.capacity,
                    "status": "available"
                }
                for r in all_rooms
            ]
        }
    
    exam_ids = [e.id for e in exams]
    
    # Get all rooms with their occupancy for this session
    all_rooms = db.query(Room).order_by(Room.code).all()
    room_info = []
    
    for room in all_rooms:
        # Count occupied seats
        occupied = (
            db.query(SeatingArrangement)
            .filter(
                SeatingArrangement.room_id == room.id,
                SeatingArrangement.exam_id.in_(exam_ids)
            )
            .count()
        )
        
        available_seats = room.capacity - occupied
        status = "available" if occupied == 0 else ("full" if available_seats == 0 else "partial")
        
        room_info.append({
            "code": room.code,
            "capacity": room.capacity,
            "occupied_seats": occupied,
            "available_seats": available_seats,
            "status": status
        })
    
    return {
        "exam_date": str(exam_date),
        "session": session,
        "available_rooms": room_info
    }

@router.get("/by-room", response_model=SeatingByRoomResponse)
def get_seating_by_room(
    exam_date: date,
    session: str,
    room_code: str,
    db: Session = Depends(get_db),
):
    room = db.query(Room).filter(Room.code == room_code).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    exams = db.query(Exam).filter(
        Exam.exam_date == exam_date
    ).all()
    exam_ids = [e.id for e in exams]
    if not exam_ids:
        raise HTTPException(status_code=404, detail="No exams on that date")

    seat_rows = (
        db.query(SeatingArrangement)
        .join(Exam, SeatingArrangement.exam_id == Exam.id)
        .join(Student, SeatingArrangement.student_id == Student.id)
        .filter(
            SeatingArrangement.room_id == room.id,
            Exam.exam_date == exam_date,
            Exam.session == session,
        )
        .all()
    )

    seats: list[SeatingEntry] = []
    for s in seat_rows:
        st: Student = s.student
        ex: Exam = s.exam
        dept: Department | None = st.department
        seats.append(
            SeatingEntry(
                seat_no=s.seat_no,
                student_register_no=st.register_no,
                student_name=st.name,
                department_code=dept.code if dept else None,
                subject_code=ex.subject_code,
                subject_name=ex.subject_name,
            )
        )

    return SeatingByRoomResponse(
        room=room.code,
        exam_date=str(exam_date),
        session=session,
        seats=sorted(seats, key=lambda x: x.seat_no),
    )

@router.get("/download-csv/by-room")
def download_seating_csv_by_room(
    exam_date: date,
    session: str,
    room_code: str,
    db: Session = Depends(get_db),
):
    """
    Download seating arrangement for a specific room as CSV.
    Query params: exam_date (YYYY-MM-DD), session (FN/AN), room_code
    """
    room = db.query(Room).filter(Room.code == room_code).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")

    seat_rows = (
        db.query(SeatingArrangement)
        .join(Exam, SeatingArrangement.exam_id == Exam.id)
        .join(Student, SeatingArrangement.student_id == Student.id)
        .filter(
            SeatingArrangement.room_id == room.id,
            Exam.exam_date == exam_date,
            Exam.session == session,
        )
        .all()
    )

    if not seat_rows:
        raise HTTPException(
            status_code=404, 
            detail="No seating arrangements found for this room, date, and session"
        )

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Seat No',
        'Register No',
        'Student Name',
        'Department',
        'Subject Code',
        'Subject Name',
        'Room',
        'Exam Date',
        'Session'
    ])
    
    # Write data rows (sorted by seat number)
    sorted_rows = sorted(seat_rows, key=lambda x: x.seat_no)
    for s in sorted_rows:
        st: Student = s.student
        ex: Exam = s.exam
        dept: Department | None = st.department
        writer.writerow([
            s.seat_no,
            st.register_no,
            st.name,
            dept.code if dept else '',
            ex.subject_code,
            ex.subject_name,
            room.code,
            str(exam_date),
            session
        ])
    
    # Prepare response
    output.seek(0)
    filename = f"seating_{room.code}_{exam_date}_{session}.csv"
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/download-csv/all")
def download_all_seating_csv(
    exam_date: date,
    session: str,
    db: Session = Depends(get_db),
):
    """
    Download seating arrangement for all rooms as CSV.
    Query params: exam_date (YYYY-MM-DD), session (FN/AN)
    """
    seat_rows = (
        db.query(SeatingArrangement)
        .join(Exam, SeatingArrangement.exam_id == Exam.id)
        .join(Student, SeatingArrangement.student_id == Student.id)
        .join(Room, SeatingArrangement.room_id == Room.id)
        .filter(
            Exam.exam_date == exam_date,
            Exam.session == session,
        )
        .all()
    )

    if not seat_rows:
        raise HTTPException(
            status_code=404, 
            detail="No seating arrangements found for this date and session"
        )

    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'Room',
        'Seat No',
        'Register No',
        'Student Name',
        'Department',
        'Subject Code',
        'Subject Name',
        'Exam Date',
        'Session'
    ])
    
    # Write data rows (sorted by room and seat number)
    sorted_rows = sorted(seat_rows, key=lambda x: (x.room.code, x.seat_no))
    for s in sorted_rows:
        st: Student = s.student
        ex: Exam = s.exam
        dept: Department | None = st.department
        room: Room = s.room
        writer.writerow([
            room.code,
            s.seat_no,
            st.register_no,
            st.name,
            dept.code if dept else '',
            ex.subject_code,
            ex.subject_name,
            str(exam_date),
            session
        ])
    
    # Prepare response
    output.seek(0)
    filename = f"seating_all_rooms_{exam_date}_{session}.csv"
    
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/svg/by-room")
def get_seating_svg_by_room(
    exam_date: date,
    session: str,
    room_code: str,
    db: Session = Depends(get_db),
):
    """
    Generate and return an SVG visualization of the seating arrangement for a specific room.
    Query params: exam_date (YYYY-MM-DD), session (FN/AN), room_code
    
    The SVG shows:
    - Grid layout if room has rows/columns defined
    - Simple list layout otherwise
    - Student names and register numbers
    - Seat numbers
    - Room capacity and layout
    """
    # First verify room exists
    room = db.query(Room).filter(Room.code == room_code).first()
    if not room:
        raise HTTPException(status_code=404, detail="Room not found")
    
    # Get the exam for this date and session
    exam = db.query(Exam).filter(
        Exam.exam_date == exam_date,
        Exam.session == session
    ).first()
    
    if not exam:
        raise HTTPException(
            status_code=404,
            detail="No exam found for this date and session"
        )
    
    # Check if there are seating arrangements
    seating_count = (
        db.query(SeatingArrangement)
        .filter(
            SeatingArrangement.exam_id == exam.id,
            SeatingArrangement.room_id == room.id
        )
        .count()
    )
    
    if seating_count == 0:
        raise HTTPException(
            status_code=404,
            detail="No seating arrangements found for this room, date, and session"
        )
    
    try:
        # Generate SVG
        svg_content = generate_exam_hall_svg(
            db=db,
            room_code=room_code,
            exam_id=exam.id
        )
        
        # Return SVG with appropriate headers
        return Response(
            content=svg_content,
            media_type="image/svg+xml",
            headers={
                "Content-Disposition": f"inline; filename=seating_{room_code}_{exam_date}_{session}.svg"
            }
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating SVG: {str(e)}")
