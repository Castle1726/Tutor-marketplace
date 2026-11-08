import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
	help = "Create the admin superuser if it does not exist."

	def handle(self, *args, **options):
		password = os.environ.get("BOOTSTRAP_ADMIN_PASSWORD")
		if not password:
			self.stdout.write("Set BOOTSTRAP_ADMIN_PASSWORD to create the admin account.")
			return

		user_model = get_user_model()
		username_field = user_model.USERNAME_FIELD
		admin = user_model.objects.filter(**{username_field: "admin"}).first()

		if admin:
			if not admin.is_superuser:
				raise CommandError("The username 'admin' already belongs to a non-superuser.")
			self.stdout.write("Admin superuser already exists.")
			return

		user_model.objects.create_superuser(
			**{
				username_field: "admin",
				"email": "admin@example.com",
				"password": password,
				"student_id": "ADMIN3340",
			}
		)
		self.stdout.write("Admin superuser created.")
