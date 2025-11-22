# Exam Seating Backend

A FastAPI backend service for managing exam seating arrangements, including students, exams, rooms, and registrations.

## Features

- Student management with department associations
- Exam scheduling with date and session (FN/AN) support
- Department-based exam allocation (students automatically included based on department)
- Room management with capacity tracking
- Room availability checking
- Automated seating arrangement generation with room selection
- CSV bulk upload for exams, students, and rooms

## Tech Stack

- **Framework:** FastAPI
- **Database:** SQLAlchemy ORM (SQLite/MySQL)
- **Python:** 3.13+
- **Dependencies:** See `pyproject.toml`

## Setup

1. Install dependencies:
```bash
uv sync
```

2. Initialize the database:
```bash
python init_db.py
```

3. Run the server:
```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

## API Documentation

Interactive API documentation is available at:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

---

## Workflow

### Typical Usage Flow

1. **Setup Phase** (One-time or periodic):
   ```
   → Upload/Create Departments
   → Upload/Create Students (with department associations)
   → Upload/Create Rooms
   ```

2. **Exam Creation**:
   ```
   → Create Exam with department_codes
   → Example: CS101 exam for CSE, IT, ECE departments
   ```

3. **Seating Generation**:
   ```
   → Check available rooms (optional)
   → Generate seating arrangement
   → Specify rooms to use (optional) or use all rooms
   → All students from exam's departments are automatically included
   ```

4. **View/Download Seating**:
   ```
   → View seating by room
   → Download seating as CSV
   ```

### Example: Complete Workflow

```bash
# 1. Upload students from CSV
curl -X POST "http://localhost:8000/api/v1/students/upload-csv" \
  -F "file=@students.csv"

# 2. Upload rooms from CSV
curl -X POST "http://localhost:8000/api/v1/rooms/upload-csv" \
  -F "file=@rooms.csv"

# 3. Create exam with department-batch combinations
curl -X POST "http://localhost:8000/api/v1/exams/" \
  -H "Content-Type: application/json" \
  -d '{
    "subject_code": "CS101",
    "subject_name": "Data Structures",
    "exam_date": "2025-12-01",
    "session": "FN",
    "department_batches": [
      {"department_code": "CSE", "batch_year": 2023},
      {"department_code": "CSE", "batch_year": 2024},
      {"department_code": "IT", "batch_year": 2023}
    ]
  }'

# 4. Check available rooms
curl "http://localhost:8000/api/v1/seating/available-rooms?exam_date=2025-12-01&session=FN"

# 5. Generate seating (using specific rooms)
curl -X POST "http://localhost:8000/api/v1/seating/generate" \
  -H "Content-Type: application/json" \
  -d '{
    "exam_date": "2025-12-01",
    "session": "FN",
    "room_codes": ["A101", "B202", "C303"]
  }'

# 6. Download seating as CSV
curl "http://localhost:8000/api/v1/seating/download-csv/all?exam_date=2025-12-01&session=FN" \
  -o seating.csv
```

---

## API Endpoints

### Health Check

#### `GET /health`
Check if the API is running.

**Response:**
```json
{
  "status": "ok"
}
```

---

### Rooms

#### `POST /api/v1/rooms/bulk`
Create multiple rooms at once.

**Request Body:**
```json
[
  {
    "code": "A101",
    "capacity": 30,
    "rows": 5,
    "columns": 6
  },
  {
    "code": "B202",
    "capacity": 40,
    "rows": 8,
    "columns": 5
  }
]
```

**Fields:**
- `code`: Room code (required)
- `capacity`: Room capacity (required)
- `rows`: Number of rows (optional, for SVG visualization)
- `columns`: Number of columns (optional, for SVG visualization)

#### `GET /api/v1/rooms/`
List all rooms.

**Response:**
```json
[
  {
    "id": 1,
    "code": "A101",
    "capacity": 30,
    "rows": 5,
    "columns": 6
  }
]
```

#### `POST /api/v1/rooms/upload-csv`
Upload a CSV file to bulk create rooms.

**Form Data:**
- `file`: CSV file

**CSV Format:**
```csv
code,capacity,rows,columns
A101,30,5,6
B202,40,8,5
C303,25,5,5
```

**Required Columns:**
- `code`: Room code/identifier
- `capacity`: Room capacity (integer)

**Optional Columns:**
- `rows`: Number of rows in the room (for SVG visualization)
- `columns`: Number of columns in the room (for SVG visualization)

---

### Students

#### `POST /api/v1/students/bulk`
Create multiple students at once.

**Request Body:**
```json
[
  {
    "register_no": "2021001",
    "name": "John Doe",
    "department_code": "CSE",
    "department_name": "Computer Science"
  }
]
```

#### `GET /api/v1/students/`
List students with optional filtering by department and/or batch.

**Query Parameters:**
- `department_code`: Filter by department (optional)
- `batch_year`: Filter by batch year (optional)

**Filtering & Ordering Behavior:**
- **No filters**: Returns all students, ordered by department → batch → name
- **Department only**: Returns students from that department, ordered by batch → name
- **Batch only**: Returns students from that batch, ordered by department → name
- **Both**: Returns students from specific department-batch combination, ordered by name

**Examples:**
```bash
# All students (ordered by dept, batch, name)
GET /api/v1/students/

# CSE department students (ordered by batch, name)
GET /api/v1/students/?department_code=CSE

# 2023 batch students (ordered by department, name)
GET /api/v1/students/?batch_year=2023

# CSE 2023 students (ordered by name)
GET /api/v1/students/?department_code=CSE&batch_year=2023
```

**Response:**
```json
[
  {
    "id": 1,
    "register_no": "2021001",
    "name": "John Doe",
    "department_code": "CSE",
    "department_name": "Computer Science",
    "batch_year": 2023
  }
]
```

#### `POST /api/v1/students/upload-csv`
Upload a CSV file to bulk create students.

**Form Data:**
- `file`: CSV file

**CSV Format:**
```csv
register_no,name,department_code,department_name,batch_year
2021001,John Doe,CSE,Computer Science,2023
2021002,Jane Smith,ECE,Electronics,2023
2021003,Bob Johnson,MECH,Mechanical,2024
2022001,Alice Williams,CSE,Computer Science,2024
```

**Required Columns:**
- `register_no`: Student register number
- `name`: Student name

**Optional Columns:**
- `department_code`: Department code
- `department_name`: Department full name
- `batch_year`: Batch year (e.g., 2023, 2024)

---

### Exams

#### `POST /api/v1/exams/`
Create a single exam.

**Request Body:**
```json
{
  "subject_code": "CS101",
  "subject_name": "Data Structures",
  "exam_date": "2025-12-01",
  "session": "FN",
  "department_batches": [
    {"department_code": "CSE", "batch_year": 2023},
    {"department_code": "CSE", "batch_year": 2024},
    {"department_code": "IT", "batch_year": 2023}
  ]
}
```

**Fields:**
- `subject_code`: Subject/course code (required)
- `subject_name`: Subject/course name (required)
- `exam_date`: Exam date in YYYY-MM-DD format (required)
- `session`: Session - FN (Forenoon) or AN (Afternoon) (required)
- `department_batches`: List of department-batch combinations (required)
  - Each entry specifies which department and which batch should attend
  - Example: CSE 2023 batch, CSE 2024 batch, IT 2023 batch

**Session Values:**
- `FN`: Forenoon session
- `AN`: Afternoon session

**Important:** Only students from the specified department-batch combinations will be included in seating arrangements. This allows fine-grained control over which year groups attend each exam.

#### `GET /api/v1/exams/`
List all exams.

**Response:**
```json
[
  {
    "id": 1,
    "subject_code": "CS101",
    "subject_name": "Data Structures",
    "exam_date": "2025-12-01",
    "session": "FN",
    "department_batches": [
      {"department_code": "CSE", "batch_year": 2023},
      {"department_code": "CSE", "batch_year": 2024},
      {"department_code": "IT", "batch_year": 2023}
    ]
  }
]
```

#### `POST /api/v1/exams/upload-csv`
Upload a CSV file to bulk create exams.

**Form Data:**
- `file`: CSV file

**CSV Format:**
```csv
subject_code,subject_name,exam_date,session,department_batches
CS101,Data Structures,2025-12-01,FN,"CSE:2023,CSE:2024,IT:2023"
CS102,Algorithms,2025-12-01,AN,"CSE:2023,IT:2024"
CS201,Operating Systems,2025-12-02,FN,"CSE:2024"
MA101,Mathematics,2025-12-03,FN,"CSE:2023,ECE:2023,MECH:2023"
```

**Required Columns:**
- `subject_code`: Subject/course code
- `subject_name`: Subject/course name
- `exam_date`: Exam date in YYYY-MM-DD format
- `session`: Session (FN or AN)

**Optional Columns:**
- `department_batches`: Comma-separated department:batch pairs (e.g., "CSE:2023,IT:2024,ECE:2023")
  - Format: `DEPT_CODE:BATCH_YEAR`
  - Example: `CSE:2023` means CSE department 2023 batch
  - Multiple combinations: `CSE:2023,CSE:2024,IT:2023`

---

### Seating Arrangements

#### `POST /api/v1/seating/generate`
Generate seating arrangements for a specific exam date and session.

**Request Body:**
```json
{
  "exam_date": "2025-12-01",
  "session": "FN",
  "room_codes": ["A101", "B202", "C303"]
}
```

**Fields:**
- `exam_date`: Date of exam (YYYY-MM-DD) - required
- `session`: Session (FN or AN) - required
- `room_codes`: List of room codes to use for seating - optional (if not provided, all rooms are used)

**Response:**
```json
{
  "status": "ok",
  "allocated": 45
}
```

**How it works:**
1. **No Registration Required**: All students from department-batch combinations are automatically included
2. **Department-Batch Filtering**: Only students matching BOTH department AND batch criteria are seated
   - Example: If exam specifies "CSE:2023", only CSE department students from 2023 batch attend
   - This allows separating different year groups (e.g., 2023 batch vs 2024 batch)
3. **Room Selection**: You can specify which rooms to use, or leave empty to use all available rooms
4. **Smart Distribution**: Students from the same department-batch are distributed across rooms to prevent clustering

**Important:** 
- Exams MUST have department-batch combinations assigned before generating seating
- All students from assigned department-batch combinations will automatically attend
- No manual registration needed
- Batch separation ensures different year groups can have separate exams

#### `GET /api/v1/seating/available-rooms`
Check room availability for a specific date and session.

**Query Parameters:**
- `exam_date`: Date (YYYY-MM-DD)
- `session`: Session (FN/AN)

**Example:**
```
GET /api/v1/seating/available-rooms?exam_date=2025-12-01&session=FN
```

**Response:**
```json
{
  "exam_date": "2025-12-01",
  "session": "FN",
  "available_rooms": [
    {
      "code": "A101",
      "capacity": 30,
      "occupied_seats": 0,
      "available_seats": 30,
      "status": "available"
    },
    {
      "code": "B202",
      "capacity": 40,
      "occupied_seats": 25,
      "available_seats": 15,
      "status": "partial"
    },
    {
      "code": "C303",
      "capacity": 25,
      "occupied_seats": 25,
      "available_seats": 0,
      "status": "full"
    }
  ]
}
```

**Status Values:**
- `available`: Room has no seats occupied
- `partial`: Room has some seats occupied
- `full`: Room is at full capacity

#### `GET /api/v1/seating/by-room`
Get seating arrangement for a specific room, date, and session.

**Query Parameters:**
- `exam_date`: Date (YYYY-MM-DD)
- `session`: Session (FN/AN)
- `room_code`: Room code

**Example:**
```
GET /api/v1/seating/by-room?exam_date=2025-12-01&session=FN&room_code=A101
```

**Response:**
```json
{
  "room": "A101",
  "exam_date": "2025-12-01",
  "session": "FN",
  "seats": [
    {
      "seat_no": 1,
      "student_register_no": "2021001",
      "student_name": "John Doe",
      "department_code": "CSE",
      "subject_code": "CS101",
      "subject_name": "Data Structures"
    }
  ]
}
```

#### `GET /api/v1/seating/download-csv/by-room`
Download seating arrangement for a specific room as CSV file.

**Query Parameters:**
- `exam_date`: Date (YYYY-MM-DD)
- `session`: Session (FN/AN)
- `room_code`: Room code

**Example:**
```
GET /api/v1/seating/download-csv/by-room?exam_date=2025-12-01&session=FN&room_code=A101
```

**Response:**
- Content-Type: `text/csv`
- File download: `seating_A101_2025-12-01_FN.csv`

**CSV Format:**
```csv
Seat No,Register No,Student Name,Department,Subject Code,Subject Name,Room,Exam Date,Session
1,2021001,John Doe,CSE,CS101,Data Structures,A101,2025-12-01,FN
2,2021002,Jane Smith,ECE,CS101,Data Structures,A101,2025-12-01,FN
```

#### `GET /api/v1/seating/download-csv/all`
Download seating arrangement for all rooms as a single CSV file.

**Query Parameters:**
- `exam_date`: Date (YYYY-MM-DD)
- `session`: Session (FN/AN)

**Example:**
```
GET /api/v1/seating/download-csv/all?exam_date=2025-12-01&session=FN
```

**Response:**
- Content-Type: `text/csv`
- File download: `seating_all_rooms_2025-12-01_FN.csv`

**CSV Format:**
```csv
Room,Seat No,Register No,Student Name,Department,Subject Code,Subject Name,Exam Date,Session
A101,1,2021001,John Doe,CSE,CS101,Data Structures,2025-12-01,FN
A101,2,2021002,Jane Smith,ECE,CS101,Data Structures,2025-12-01,FN
B202,1,2021003,Bob Johnson,MECH,CS102,Algorithms,2025-12-01,FN
```

**Notes:**
- Results are sorted by room code and seat number
- Useful for printing hall tickets or seating charts
- Can be opened in Excel or Google Sheets

#### `GET /api/v1/seating/svg/by-room`
Generate and display an SVG visualization of the seating arrangement for a specific room.

**Query Parameters:**
- `exam_date`: Date (YYYY-MM-DD)
- `session`: Session (FN/AN)
- `room_code`: Room code

**Example:**
```
GET /api/v1/seating/svg/by-room?exam_date=2025-12-01&session=FN&room_code=A101
```

**Response:**
- Content-Type: `image/svg+xml`
- SVG image that can be displayed in browser or saved as file

**Features:**
- **Grid Layout**: If room has rows/columns defined, shows seats in a grid
- **List Layout**: If no grid dimensions, shows seats in a simple list
- **Visual Elements**:
  - Room title with capacity
  - Front/stage indicator
  - Seat numbers
  - Student register numbers and names
  - Occupied vs empty seats (different colors)
  - Row and column labels (A, B, C... and 1, 2, 3...)
  - Legend showing seat status

**Layout Types:**

1. **Grid Layout** (when room has rows and columns):
   - Shows exam hall as a grid with labeled rows and columns
   - Front/stage area at the top
   - Occupied seats in blue, empty seats in gray
   - Each seat shows: seat number, register number, student name

2. **List Layout** (when room has no rows/columns):
   - Shows seats in a vertical list
   - Each seat displays full student information
   - Useful for rooms without defined grid structure

**Usage:**
- Can be embedded in web pages: `<img src="http://localhost:8000/api/v1/seating/svg/by-room?exam_date=2025-12-01&session=FN&room_code=A101" />`
- Can be saved: Right-click → Save As in browser
- Can be printed directly from browser
- Can be converted to PDF using browser print functionality

---

## CSV Upload Examples

### Example: Uploading Exams CSV using curl

```bash
curl -X POST "http://localhost:8000/api/v1/exams/upload-csv" \
  -H "accept: application/json" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@exams.csv"
```

### Example: Uploading Students CSV using Python

```python
import requests

with open('students.csv', 'rb') as f:
    files = {'file': f}
    response = requests.post(
        'http://localhost:8000/api/v1/students/upload-csv',
        files=files
    )
    print(response.json())
```

---

## CSV Download Examples

### Example: Downloading Seating CSV using curl

```bash
# Download seating for a specific room
curl -X GET "http://localhost:8000/api/v1/seating/download-csv/by-room?exam_date=2025-12-01&session=FN&room_code=A101" \
  -o seating_A101.csv

# Download seating for all rooms
curl -X GET "http://localhost:8000/api/v1/seating/download-csv/all?exam_date=2025-12-01&session=FN" \
  -o seating_all_rooms.csv
```

### Example: Downloading Seating CSV using Python

```python
import requests

# Download seating for a specific room
params = {
    'exam_date': '2025-12-01',
    'session': 'FN',
    'room_code': 'A101'
}
response = requests.get(
    'http://localhost:8000/api/v1/seating/download-csv/by-room',
    params=params
)

with open('seating_A101.csv', 'wb') as f:
    f.write(response.content)

# Download seating for all rooms
params = {
    'exam_date': '2025-12-01',
    'session': 'FN'
}
response = requests.get(
    'http://localhost:8000/api/v1/seating/download-csv/all',
    params=params
)

with open('seating_all_rooms.csv', 'wb') as f:
    f.write(response.content)
```

### Example: Download in Browser

Simply navigate to:
```
http://localhost:8000/api/v1/seating/download-csv/all?exam_date=2025-12-01&session=FN
```

The browser will automatically download the CSV file.

---

## Error Handling

All endpoints return appropriate HTTP status codes:

- `200 OK`: Successful request
- `400 Bad Request`: Invalid input data or missing required fields
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

Error responses include a detail message:
```json
{
  "detail": "Missing required column: exam_date"
}
```

---

## Database Models

### Student
- `id`: Primary key
- `register_no`: Unique student identifier
- `name`: Student name
- `department_id`: Foreign key to Department
- `batch_id`: Foreign key to Batch (year group)

### Exam
- `id`: Primary key
- `subject_code`: Subject code
- `subject_name`: Subject name
- `exam_date`: Date of exam
- `session`: FN (Forenoon) or AN (Afternoon)

### Batch
- `id`: Primary key
- `year`: Batch year (e.g., 2023, 2024)
- `name`: Batch name (e.g., "2023 Batch")

### ExamDepartmentBatch
- Links exams with specific department-batch combinations
- `exam_id`: Foreign key to Exam
- `department_code`: Department code
- `batch_year`: Batch year

### Room
- `id`: Primary key
- `code`: Unique room identifier
- `capacity`: Maximum number of students

### SeatingArrangement
- `exam_id`: Foreign key to Exam
- `student_id`: Foreign key to Student
- `room_id`: Foreign key to Room
- `seat_no`: Seat number assigned

---

## Development

### Project Structure

```
seating/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── exams.py          # Exam endpoints
│   │       ├── students.py       # Student endpoints
│   │       ├── rooms.py          # Room endpoints
│   │       ├── registrations.py  # Registration endpoints
│   │       └── seating.py        # Seating generation endpoints
│   ├── core/
│   │   └── db.py                 # Database configuration
│   ├── models/                   # SQLAlchemy models
│   ├── schemas/                  # Pydantic schemas
│   └── services/
│       └── seating_service.py    # Seating allocation logic
├── main.py                       # Application entry point
├── init_db.py                    # Database initialization
└── pyproject.toml                # Project dependencies
```

### Running Tests

```bash
# Add test commands here when tests are implemented
pytest
```

---

## License

[Add your license here]

## Contributing

[Add contributing guidelines here]
