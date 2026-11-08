from django.contrib import admin
from .models import TutorApplication


@admin.register(TutorApplication)
class TutorApplicationAdmin(admin.ModelAdmin):
	list_display = ("name", "user", "courses", "status", "submitted_at")
	list_filter = ("status",)
	search_fields = ("user__username", "user__student_id")
	readonly_fields = ("submitted_at",)
