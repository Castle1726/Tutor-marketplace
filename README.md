# UTRGV CampusTutor

CampusTutor connects UTRGV students looking for tutoring with peers who can help.

## Setup

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install the requirements:

```bash
pip install -r requirements.txt
```

For Railway, configure the `PG*` variables supplied by Railway in the Django service:

```bash
export PGDATABASE=railway
export PGUSER=postgres
export PGPASSWORD=your_password
export PGHOST=postgres.railway.internal
export PGPORT=5432
```

Keep the PostgreSQL credentials out of source control.

Apply migrations to the configured Railway database:

```bash
python manage.py migrate
```

Create an admin account if you need to review tutor applications, then start the server:

```bash
python manage.py createsuperuser
python manage.py runserver
```

## Tests

Run the test suite against the configured PostgreSQL database:

```bash
python manage.py test
```
