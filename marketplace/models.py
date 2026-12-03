from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Tutor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tutor_profile",
        null=True,
        blank=True,
    )
    name = models.CharField(max_length=100)
    subject = models.CharField(max_length=100)
    bio = models.TextField()
    hourly_rate = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    experience_years = models.PositiveIntegerField(default=1)
    languages = models.CharField(max_length=200, default="English")
    availability = models.CharField(
        max_length=200,
        default="Contact for availability",
    )
    is_active = models.BooleanField(default=True)
    background_checked = models.BooleanField(default=False)
    profile_image = models.URLField(blank=True)


class TutorBooking(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tutor_bookings",
    )
    tutor = models.ForeignKey(
        Tutor,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    session_date = models.DateField()
    session_time = models.TimeField()
    duration_hours = models.PositiveSmallIntegerField(default=1)
    status = models.CharField(
        max_length=20,
        choices=[
            ("pending", "Pending"),
            ("confirmed", "Confirmed"),
            ("cancelled", "Cancelled"),
        ],
        default="pending",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    active_slot = models.GeneratedField(
        expression=models.Case(
            models.When(status="cancelled", then=models.Value(None)),
            default=models.Value(1),
            output_field=models.IntegerField(),
        ),
        output_field=models.IntegerField(null=True),
        db_persist=True,
    )

    class Meta:
        ordering = ["session_date", "session_time"]
        constraints = [
            models.UniqueConstraint(
                fields=["tutor", "session_date", "session_time", "active_slot"],
                name="unique_active_tutor_time_slot",
            )
        ]


class TutorContactMessage(models.Model):
    tutor = models.ForeignKey(
        Tutor,
        on_delete=models.CASCADE,
        related_name="contact_messages",
    )
    sender_name = models.CharField(max_length=100)
    sender_email = models.EmailField()
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class TutorReview(models.Model):
    tutor = models.ForeignKey(
        Tutor,
        on_delete=models.CASCADE,
        related_name="reviews",
    )
    reviewer_name = models.CharField(max_length=100)
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )
    comment = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
