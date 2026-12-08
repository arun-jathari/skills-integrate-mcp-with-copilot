# Mergington High School Activities API

A simple FastAPI application for viewing extracurricular activities and managing student registrations.

## Features

- View all available extracurricular activities
- Publicly view participant lists
- Teacher login to register or unregister students

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Create a teacher account. The command securely prompts for the password and
   stores only a salted PBKDF2 hash in `src/admin_users.json`:

   ```
   python src/create_admin.py teacher
   ```

   Passwords must be at least 12 characters. The local account file is excluded
   from Git. Run the command again with the same username to change its password.

3. Run the application from the repository root:

   ```
   uvicorn src.app:app --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                               | Description                                         |
| ------ | ---------------------------------------------------------------------- | --------------------------------------------------- |
| POST   | `/auth/login`                                                          | Verify teacher credentials using HTTP Basic auth   |
| GET    | `/activities`                                                          | Publicly list activities and participants          |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu`      | Register a student (teacher authentication required) |
| DELETE | `/activities/{activity_name}/unregister?email=student@mergington.edu`  | Unregister a student (teacher authentication required) |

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

All data is stored in memory, which means data will be reset when the server restarts.

Use `src/admin_users.example.json` as the empty configuration template if
needed. Administrator credentials are required for changes; browsing activities
and participant lists remains public. Use HTTPS when exposing the application
outside local development because HTTP Basic credentials are sent with requests.
