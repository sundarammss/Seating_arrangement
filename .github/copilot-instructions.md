This file gives concise, actionable guidance for an AI coding agent working on the "seating" FastAPI backend.

Purpose
- Help an AI quickly understand the architecture, dev workflows, conventions, and important files.

Big picture
- App type: FastAPI web API. The main app is at `app/main.py` and routers are under `app/api/v1/`.
- Persistence: SQLAlchemy ORM with MySQL/SQLite DB (`app/core/db.py`). `Base.metadata.create_all(...)` runs at startup in `app/main.py` (no migrations).
- Layers:
  - API: `app/api/v1/*.py` (routers using `APIRouter`, `Depends(get_db)`).
  - Models: `app/models/*` (ORM classes like `Student`, `Room`, `Exam`, `Batch`, `SeatingArrangement`, `ExamDepartmentBatch`).
  - Schemas: `app/schemas/*` (Pydantic models used for request/response validation).
  - Services: `app/services/*` (domain logic; the seating algorithm lives in `app/services/seating_service.py`).

Project-specific conventions
- DB session: Use the `get_db()` dependency from `app/api/__init__.py` to obtain a SQLAlchemy `Session` and ensure it is closed.
- Bulk create pattern: Many endpoints accept arrays. Pattern: construct ORM objects, `db.add()` or `db.add_all()`, `db.commit()`, then `db.refresh()` each returned object. (See `app/api/v1/rooms.py`, `students.py`, `registrations.py`.)
- Pydantic ORM return: Response models use `class Config: from_attributes = True` so route handlers often return SQLAlchemy objects directly.
- Side-effect commits: Some helpers commit inside (e.g., `get_or_create_department` in `app/api/v1/students.py` commits). When refactoring, preserve or intentionally change this behavior and update callers.
- Error semantics: Routes raise `HTTPException` with `status_code` and `detail` for client errors. Keep new endpoints consistent.

Key implementation notes (must know before editing core logic)
- **NO REGISTRATION SYSTEM**: Students are automatically included based on exam's department-batch associations. The `ExamRegistration` model exists but is not used in the current workflow.
- **Department-Batch System**: 
  - Students belong to both a `Department` and a `Batch` (year group like 2023, 2024).
  - Exams specify which department-batch combinations should attend via `ExamDepartmentBatch` table.
  - Format: "CSE:2023" means CSE department, 2023 batch.
  - This allows separating year groups for the same exam or different exams.
- Seating allocation: `app/services/seating_service.py`:
  - Filters exams by `exam_date` and `session` (uses `SessionEnum` from `app/models/exam.py`).
  - Gets students directly from `ExamDepartmentBatch` - no registrations needed.
  - Queries students matching BOTH department AND batch for each exam.
  - Groups students by department-batch combination, then round-robins to interleave different groups.
  - Supports optional `room_codes` parameter to specify which rooms to use (or uses all rooms).
  - Orders rooms by `Room.code` and fills seats sequentially; if total capacity is insufficient raises `ValueError`.
  - Before allocation it deletes existing `SeatingArrangement` rows for the target exam ids.
  - Returns the number of allocations created.

Integration & runtime details
- DB configuration: Configured via environment variables (`.env` file). Supports both MySQL and SQLite. Uses `init_db.py` for initial database setup.
- No migration system: models are materialized with `Base.metadata.create_all(bind=engine)` at startup. Be cautious when changing models in production — manual migration will be needed.
- CSV Upload Support: All major entities (students, exams, rooms) support CSV bulk upload via multipart/form-data endpoints.
- CSV Download: Seating arrangements can be downloaded as CSV files (by room or all rooms).

Common workflows and examples
- Run the app (development):
  - `uvicorn app.main:app --reload --host 0.0.0.0 --port 8000`
- Populate data (examples):
  - Upload rooms CSV (POST `/api/v1/rooms/upload-csv`):
    - CSV columns: `code,capacity`
  - Upload students CSV (POST `/api/v1/students/upload-csv`):
    - CSV columns: `register_no,name,department_code,department_name,batch_year`
    - Example: `2021001,John Doe,CSE,Computer Science,2023`
  - Create exam with department-batch combinations (POST `/api/v1/exams/`):
    - Body: `{ "subject_code": "CS101", "subject_name": "Data Structures", "exam_date": "2025-12-01", "session": "FN", "department_batches": [{"department_code": "CSE", "batch_year": 2023}, {"department_code": "CSE", "batch_year": 2024}] }`
  - Upload exams CSV (POST `/api/v1/exams/upload-csv`):
    - CSV columns: `subject_code,subject_name,exam_date,session,department_batches`
    - department_batches format: `"CSE:2023,IT:2024,ECE:2023"`
  - Check available rooms (GET `/api/v1/seating/available-rooms?exam_date=2025-12-01&session=FN`):
    - Returns room availability status
  - Generate seating (POST `/api/v1/seating/generate`):
    - Body: `{ "exam_date": "2025-12-01", "session": "FN", "room_codes": ["A101", "B202"] }` (room_codes optional)
  - List students with filters (GET `/api/v1/students/`):
    - No filter: all students ordered by dept → batch → name
    - `?department_code=CSE`: CSE students ordered by batch → name
    - `?batch_year=2023`: 2023 batch ordered by dept → name
    - `?department_code=CSE&batch_year=2023`: CSE 2023 students ordered by name
  - Download seating CSV (GET `/api/v1/seating/download-csv/all?exam_date=2025-12-01&session=FN`):
    - Downloads CSV file with all seating arrangements

Important data relationships
- **Student** → Department (many-to-one), Batch (many-to-one)
- **Exam** → ExamDepartmentBatch (one-to-many) - stores dept:batch combinations
- **ExamDepartmentBatch** - junction table linking exams to specific department-batch pairs
- **SeatingArrangement** → Student, Exam, Room (many-to-one each) - stores final seat allocations
- **Batch** - Independent table with year and name (e.g., 2023, "2023 Batch")

CSV format notes
- Students CSV: `batch_year` is optional, auto-creates batches if needed
- Exams CSV: `department_batches` uses colon-separated format `"DEPT:YEAR,DEPT:YEAR"`
- All CSV uploads validate required columns and provide detailed error messages
- Helper functions `get_or_create_department()` and `get_or_create_batch()` handle automatic creation

Testing & debugging tips
- Inspect DB directly: use MySQL client or `sqlite3 exam_seating.db` depending on configuration.
- Check tables: `batches`, `exam_department_batches`, `students`, `exams`, `seating_arrangements`
- When changing seat allocation logic, use CSV upload for quick test data population.
- Verify department-batch filtering: query `ExamDepartmentBatch` to see exam associations.
- Watch for commits inside helper functions (they affect transaction boundaries). Use `db.begin()`/`db.rollback()` in tests if temporarily isolating commits.
- Check seating generation errors - common issues: no department-batch assigned to exam, no students matching criteria, insufficient room capacity.

If you modify core files
- Keep API routes thin: move complex logic into `app/services/` and add small unit-tests (not present currently) or manual verification steps.
- Preserve the `get_db()` pattern and `response_model` usage so existing clients keep working.

Questions for maintainers (when uncertain)
- Should the project adopt migrations (Alembic) for schema changes?
- Should `get_or_create_department` be refactored to avoid committing internally?

Feedback
- If any part of this guidance is unclear or you want more examples (tests, CI steps, or a small runbook), say which area and I will iterate.
