# UTRGV Peer Tutoring

PeerTutor connects UTRGV students looking for tutoring with peers who can help.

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

For AWS RDS, configure the MySQL connection in your environment. Local development
defaults to SQLite; keep database credentials out of source control:

```bash
export DB_ENGINE=django.db.backends.mysql
export DB_NAME=your_database
export DB_USER=your_user
export DB_PASSWORD=your_password
export DB_HOST=your_rds_endpoint
export DB_PORT=3306
```

Apply migrations to the configured AWS database:

```bash
python manage.py migrate
```

Create an admin account if you need to review tutor applications, then start the server:

```bash
python manage.py createsuperuser
python manage.py runserver
```

## Tests and local SQLite

To run tests against a temporary local SQLite database instead of AWS:

```bash
DB_ENGINE=django.db.backends.sqlite3 ./venv/bin/python manage.py test
```
