# utrgv-3340-fall2026-group-project-1-group-9

# UTRGV Peer Tutoring
Before anything
Create a vitual enviroment
```bash
python -m venv venv
```
Then Activate it
```bash
source venv/bin/activate
```
install requirments.txt
```bash
pip install -r requirements.txt
```

Before starting the Django development server, apply the database migrations:

```bash
python manage.py migrate
```

create superuser to accept applications
```bash
python manage.py createsuperuser
```

Then start the server:

```bash
python manage.py runserver
```