# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Teacher-only student registration and unregistration
- Public activity rosters

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Add a teacher account. The password is prompted securely and stored as a
   salted hash in `src/teachers.json`, which is excluded from version control:

   ```
   python src/manage_teachers.py <username>
   ```

3. Run the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

   To store teacher hashes somewhere else, set `TEACHERS_FILE` to the JSON file
   path before starting the app and before running the account-management
   command.

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

Students can view the activity roster without signing in. Teachers must log in
to register or unregister students. Teacher sessions expire after one hour or
when the server restarts. Use HTTPS when exposing the application beyond local
development.

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/auth/login`                                                      | Sign in as a teacher and receive a short-lived session token         |
| POST   | `/auth/logout`                                                     | End the current teacher session                                     |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Teacher: register a student for an activity                         |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu` | Teacher: unregister a student from an activity                  |

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Students** - Uses email as identifier:
   - Name
   - Grade level

Activity data is stored in memory and resets when the server restarts. Teacher
account hashes are stored separately in `src/teachers.json`.

Run the focused access-control tests with:

```
pip install -r requirements-dev.txt
python -m unittest src.test_app
```
