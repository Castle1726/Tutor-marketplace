from django.contrib import admin
from core.models import TutoringRequest


# Show tutoring requests in the Django admin site.
@admin.register(TutoringRequest)
class TutoringRequestAdmin(admin.ModelAdmin):
    list_display = ("subject", "student", "budget", "created_at")
    list_filter = ("subject",)
