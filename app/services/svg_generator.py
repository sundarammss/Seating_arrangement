"""
SVG Generator Service for Exam Hall Seating Arrangements
"""
from typing import List, Dict, Optional
from app.models.seating import SeatingArrangement
from app.models.room import Room
from app.models.student import Student
from sqlalchemy.orm import Session


def generate_exam_hall_svg(
    db: Session,
    room_code: str,
    exam_id: int
) -> str:
    """
    Generate an SVG representation of an exam hall seating arrangement.
    
    Args:
        db: Database session
        room_code: Room code identifier
        exam_id: Exam ID
        
    Returns:
        SVG string representation of the seating arrangement
    """
    # Fetch room details
    room = db.query(Room).filter(Room.code == room_code).first()
    if not room:
        raise ValueError(f"Room {room_code} not found")
    
    # Fetch seating arrangements for this room and exam
    seating_records = (
        db.query(SeatingArrangement, Student)
        .join(Student, SeatingArrangement.student_id == Student.id)
        .filter(
            SeatingArrangement.exam_id == exam_id,
            SeatingArrangement.room_id == room.id
        )
        .order_by(SeatingArrangement.seat_no)
        .all()
    )
    
    # If no rows/columns defined, create a simple list layout
    if not room.rows or not room.columns:
        return _generate_simple_list_svg(room, seating_records)
    
    # Create grid layout with rows and columns
    return _generate_grid_svg(room, seating_records)


def _generate_simple_list_svg(room: Room, seating_records: List) -> str:
    """
    Generate a simple list-based SVG when room doesn't have grid dimensions.
    """
    seat_height = 80
    seat_width = 400
    margin = 20
    header_height = 100
    
    total_seats = len(seating_records)
    svg_height = header_height + (total_seats * seat_height) + margin
    svg_width = seat_width + (2 * margin)
    
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}">',
        '<style>',
        '  .room-title { font: bold 24px sans-serif; fill: #333; }',
        '  .seat-rect { fill: #e3f2fd; stroke: #1976d2; stroke-width: 2; }',
        '  .seat-text { font: 14px sans-serif; fill: #333; }',
        '  .seat-number { font: bold 16px sans-serif; fill: #1976d2; }',
        '</style>',
        
        # Room title
        f'<text x="{svg_width/2}" y="40" text-anchor="middle" class="room-title">',
        f'Room {room.code} - Capacity: {room.capacity}',
        '</text>',
        f'<line x1="{margin}" y1="60" x2="{svg_width - margin}" y2="60" stroke="#ccc" stroke-width="2"/>',
    ]
    
    # Draw seats in list format
    y_pos = header_height
    for seating, student in seating_records:
        # Seat rectangle
        svg_parts.append(
            f'<rect x="{margin}" y="{y_pos}" width="{seat_width}" height="{seat_height - 10}" '
            f'class="seat-rect" rx="5"/>'
        )
        
        # Seat number
        svg_parts.append(
            f'<text x="{margin + 15}" y="{y_pos + 30}" class="seat-number">#{seating.seat_no}</text>'
        )
        
        # Student info
        svg_parts.append(
            f'<text x="{margin + 80}" y="{y_pos + 25}" class="seat-text">{student.register_no}</text>'
        )
        svg_parts.append(
            f'<text x="{margin + 80}" y="{y_pos + 45}" class="seat-text">{student.name[:30]}</text>'
        )
        
        y_pos += seat_height
    
    svg_parts.append('</svg>')
    return '\n'.join(svg_parts)


def _generate_grid_svg(room: Room, seating_records: List) -> str:
    """
    Generate a grid-based SVG layout using room's rows and columns.
    """
    seat_size = 120  # Size of each seat cell
    margin = 40
    header_height = 100
    row_label_width = 50
    col_label_height = 30
    
    svg_width = (room.columns * seat_size) + (2 * margin) + row_label_width
    svg_height = (room.rows * seat_size) + header_height + margin + col_label_height
    
    # Create a mapping of seat numbers to student info
    seat_map: Dict[int, tuple] = {}
    for seating, student in seating_records:
        seat_map[seating.seat_no] = (student.register_no, student.name)
    
    svg_parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{svg_width}" height="{svg_height}" viewBox="0 0 {svg_width} {svg_height}">',
        '<style>',
        '  .room-title { font: bold 24px sans-serif; fill: #333; }',
        '  .seat-filled { fill: #e3f2fd; stroke: #1976d2; stroke-width: 2; }',
        '  .seat-empty { fill: #fafafa; stroke: #ccc; stroke-width: 2; stroke-dasharray: 5,5; }',
        '  .seat-number { font: bold 14px sans-serif; fill: #1976d2; }',
        '  .student-regno { font: 11px sans-serif; fill: #333; }',
        '  .student-name { font: 10px sans-serif; fill: #666; }',
        '  .label { font: bold 12px sans-serif; fill: #666; }',
        '  .stage { fill: #fff3e0; stroke: #ff9800; stroke-width: 3; }',
        '  .stage-text { font: bold 18px sans-serif; fill: #e65100; }',
        '</style>',
        
        # Room title
        f'<text x="{svg_width/2}" y="40" text-anchor="middle" class="room-title">',
        f'Room {room.code} (Capacity: {room.capacity})',
        '</text>',
        
        # Stage/Front of the room
        f'<rect x="{margin + row_label_width}" y="70" width="{room.columns * seat_size}" height="40" class="stage" rx="5"/>',
        f'<text x="{svg_width/2}" y="95" text-anchor="middle" class="stage-text">FRONT / STAGE</text>',
    ]
    
    # Column labels (A, B, C, ...)
    start_y = header_height + col_label_height
    for col in range(room.columns):
        x = margin + row_label_width + (col * seat_size) + (seat_size / 2)
        svg_parts.append(
            f'<text x="{x}" y="{start_y - 10}" text-anchor="middle" class="label">'
            f'{chr(65 + col)}</text>'  # A, B, C, ...
        )
    
    # Generate grid
    seat_counter = 1
    for row in range(room.rows):
        y = start_y + (row * seat_size)
        
        # Row label (1, 2, 3, ...)
        svg_parts.append(
            f'<text x="{margin + 25}" y="{y + (seat_size / 2) + 5}" text-anchor="middle" class="label">'
            f'{row + 1}</text>'
        )
        
        for col in range(room.columns):
            x = margin + row_label_width + (col * seat_size)
            
            # Check if seat is occupied
            if seat_counter in seat_map:
                register_no, name = seat_map[seat_counter]
                seat_class = "seat-filled"
                
                # Seat rectangle
                svg_parts.append(
                    f'<rect x="{x + 5}" y="{y + 5}" width="{seat_size - 10}" height="{seat_size - 10}" '
                    f'class="{seat_class}" rx="8"/>'
                )
                
                # Seat number
                svg_parts.append(
                    f'<text x="{x + seat_size/2}" y="{y + 25}" text-anchor="middle" class="seat-number">'
                    f'#{seat_counter}</text>'
                )
                
                # Student register number
                svg_parts.append(
                    f'<text x="{x + seat_size/2}" y="{y + 50}" text-anchor="middle" class="student-regno">'
                    f'{register_no}</text>'
                )
                
                # Student name (truncated to fit)
                name_truncated = name[:12] if len(name) > 12 else name
                svg_parts.append(
                    f'<text x="{x + seat_size/2}" y="{y + 70}" text-anchor="middle" class="student-name">'
                    f'{name_truncated}</text>'
                )
            else:
                # Empty seat
                svg_parts.append(
                    f'<rect x="{x + 5}" y="{y + 5}" width="{seat_size - 10}" height="{seat_size - 10}" '
                    f'class="seat-empty" rx="8"/>'
                )
                svg_parts.append(
                    f'<text x="{x + seat_size/2}" y="{y + seat_size/2 + 5}" text-anchor="middle" class="seat-number">'
                    f'#{seat_counter}</text>'
                )
            
            seat_counter += 1
    
    # Legend
    legend_y = svg_height - 20
    svg_parts.extend([
        f'<rect x="{margin}" y="{legend_y - 15}" width="20" height="20" class="seat-filled" rx="3"/>',
        f'<text x="{margin + 30}" y="{legend_y}" class="student-regno">Occupied</text>',
        f'<rect x="{margin + 120}" y="{legend_y - 15}" width="20" height="20" class="seat-empty" rx="3"/>',
        f'<text x="{margin + 150}" y="{legend_y}" class="student-regno">Empty</text>',
    ])
    
    svg_parts.append('</svg>')
    return '\n'.join(svg_parts)
