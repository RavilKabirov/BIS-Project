# Basis — Online Testing System

- **Lecture time** — Thursday, 16:00–17:00
- **Group number and name** — Pending confirmation
- **Team number** — 4
- **Project name** — Basis

| Student ID | GitHub username | My contribution |
| --- | --- | --- |
| 24B031823 | @RavilKabirov | Django serializers and views, test data, frontend–backend integration, achievements, and multilingual interface work. |
| 24B031797 | @FaradeiKBTU | Database setup, test-taking flow, placement quiz, study-material uploads, open questions, and backend testing. |
| 24B031717 | @Konst-spec | System analysis, home and account screens, authentication and password reset, test search, and filters. |
| 24B032023 | @Serzhan-web | Application architecture, authorization and CORS, timers and attempt persistence, result review, retries, and frontend testing. |
| 24B031892 | @orkenbekm | Database work, testing, teacher test management and editing, and AI-assisted teacher advice. |

## What Basis does

Basis is a browser-based testing system for students and teachers. Teachers create, edit and publish timed tests with multiple-choice or open questions. Students find published tests, submit answers, review attempts, take a placement quiz and earn achievements. Teachers review results, grade open answers and share study files. Staff use Django admin to manage users and assessment records.

## Run locally

Use Python 3.11 or 3.12 and Node.js 22 with npm. Run the commands from the repository root unless a step changes directories.

### Django backend

Create and activate the Python environment.

~~~powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r src/requirements.txt
Copy-Item .env.example .env
~~~

On macOS/Linux, use `source .venv/bin/activate` and `cp .env.example .env` for activation and copying.

Generate a local secret and paste it into the `DJANGO_SECRET_KEY` field of `.env`.

~~~console
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
~~~

Set up the demo, then start Django.

~~~console
python src/manage.py migrate
python src/manage.py seed_demo
python src/manage.py createsuperuser
python src/manage.py runserver
~~~

The seed command prompts you to choose passwords for `basis-demo-teacher` and `basis-demo-student`. It adds sample tests, a teacher-only draft and a study handout. For scripted local setup, the optional environment variables are `BASIS_DEMO_TEACHER_PASSWORD` and `BASIS_DEMO_STUDENT_PASSWORD`.

The API runs at `http://127.0.0.1:8000/api/`. Open `http://127.0.0.1:8000/admin/` and sign in with the superuser account you created. During local password reset, the email appears in the Django terminal. Set `GROQ_API_KEY` in `.env` to demonstrate AI-generated questions or advice.

### Angular frontend

Open a second terminal.

~~~console
cd src/frontend
npm ci
npm start
~~~

Open `http://localhost:4200/` and sign in with either demo account. Angular forwards API calls to Django on port 8000.

### Verification

~~~console
python src/manage.py test online_testing_sys
cd src/frontend
npm run build
~~~

## Demo status

| Component | Status | What to show |
| --- | --- | --- |
| Five or more functions | Implemented | Create or edit a test, publish it, take a timed attempt, review a result, grade an open response, take the placement quiz, or download a study material. |
| Multilingual interface | Implemented | Switch between English, Russian and Kazakh in the header. Reload the page to check that the preference persists. |
| Search and filters | Implemented | Find a test by part of its title, choose a difficulty and clear the filters. In the teacher catalog, also filter by publication status. |
| Admin panel | Implemented | Sign in to Django admin as staff and open the Users, Tests, Questions or Test Attempts sections. |

## Repository layout

- [Source code](src/) contains the Django API and Angular frontend.
- [Demo data](seed/) contains synthetic test content and a study handout.
- [Project documentation](docs/) contains the aim, objectives, competitor analysis, SWOT and diagrams.
- [Development timeline](docs/development-history.md) records the team's reported work before the shared repository.
- [AI usage](AI_USAGE.md) describes the tools used and how their output was checked.
