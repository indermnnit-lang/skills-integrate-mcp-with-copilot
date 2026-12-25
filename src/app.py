"""
High School Management System API

A FastAPI application for viewing extracurricular activities and managing
student enrollment at Mergington High School.
"""

import json
import logging
import os
from pathlib import Path
import secrets
import time

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .teacher_auth import PASSWORD_HASH_ITERATIONS, verify_password

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Mergington High School API",
    description="API for viewing activities and managing student enrollment",
)

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount(
    "/static",
    StaticFiles(directory=os.path.join(current_dir, "static")),
    name="static",
)

TEACHERS_FILE = Path(
    os.environ.get("TEACHERS_FILE", current_dir / "teachers.json")
)
TEACHER_SESSION_SECONDS = 60 * 60
teacher_sessions: dict[str, tuple[str, float]] = {}
bearer_scheme = HTTPBearer(auto_error=False)


class TeacherLogin(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=1024)


def load_teacher_accounts() -> dict:
    try:
        data = json.loads(TEACHERS_FILE.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        logger.error("Teacher accounts file does not exist: %s", TEACHERS_FILE)
        raise HTTPException(
            status_code=503,
            detail="Teacher sign-in is not configured",
        ) from error
    except (OSError, json.JSONDecodeError) as error:
        logger.exception(
            "Unable to read teacher accounts file: %s",
            TEACHERS_FILE,
        )
        raise HTTPException(
            status_code=503,
            detail="Teacher sign-in is unavailable",
        ) from error

    teachers = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(teachers, dict):
        logger.error("Teacher accounts file has an invalid format: %s", TEACHERS_FILE)
        raise HTTPException(
            status_code=503,
            detail="Teacher sign-in is unavailable",
        )
    return teachers


def require_teacher(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Teacher sign-in required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    session = teacher_sessions.get(credentials.credentials)
    if session is None:
        raise HTTPException(
            status_code=401,
            detail="Teacher sign-in required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    username, expires_at = session
    if expires_at <= time.monotonic():
        del teacher_sessions[credentials.credentials]
        raise HTTPException(
            status_code=401,
            detail="Teacher session expired",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return username


# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.get("/activities")
def get_activities():
    return activities


@app.post("/auth/login")
def teacher_login(login: TeacherLogin):
    teachers = load_teacher_accounts()
    account = teachers.get(login.username)

    if account is None:
        # Do comparable work for unknown usernames to reduce timing differences.
        valid_password = verify_password(
            login.password,
            {
                "salt": "00000000000000000000000000000000",
                "password_hash": "0" * 64,
                "iterations": PASSWORD_HASH_ITERATIONS,
            },
        )
    else:
        try:
            valid_password = verify_password(login.password, account)
        except (KeyError, TypeError, ValueError) as error:
            logger.error("Invalid password record for teacher %r", login.username)
            raise HTTPException(
                status_code=503,
                detail="Teacher sign-in is unavailable",
            ) from error

    if not valid_password or account is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    now = time.monotonic()
    expired_sessions = [
        token for token, (_, expires_at) in teacher_sessions.items()
        if expires_at <= now
    ]
    for token in expired_sessions:
        del teacher_sessions[token]

    token = secrets.token_urlsafe(32)
    teacher_sessions[token] = (login.username, now + TEACHER_SESSION_SECONDS)
    return {"token": token, "username": login.username}


@app.post("/auth/logout")
def teacher_logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    _teacher: str = Depends(require_teacher),
):
    if credentials is not None:
        teacher_sessions.pop(credentials.credentials, None)
    return {"message": "Logged out"}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    _teacher: str = Depends(require_teacher),
):
    """Sign up a student for an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is not already signed up
    if email in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is already signed up"
        )

    # Add student
    activity["participants"].append(email)
    return {"message": f"Signed up {email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    _teacher: str = Depends(require_teacher),
):
    """Unregister a student from an activity"""
    # Validate activity exists
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")

    # Get the specific activity
    activity = activities[activity_name]

    # Validate student is signed up
    if email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    # Remove student
    activity["participants"].remove(email)
    return {"message": f"Unregistered {email} from {activity_name}"}
