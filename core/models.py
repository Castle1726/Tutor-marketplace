from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    REQUIRED_FIELDS = ["email", "student_id"]

    is_tutor = models.BooleanField(default=False)
    student_id = models.CharField(max_length=20, unique=True)


class TutorApplication(models.Model):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (APPROVED, "Approved"),
        (REJECTED, "Rejected"),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name="tutor_application",
    )
    courses = models.TextField()
    name = models.CharField(max_length=100, default="")
    bio = models.TextField(default="")
    hourly_rate = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        default=0,
        validators=[MinValueValidator(0)],
    )
    experience_years = models.PositiveIntegerField(default=0)
    languages = models.CharField(max_length=200, default="English")
    availability = models.CharField(max_length=200, default="")
    additional_info = models.TextField(blank=True)
    status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=PENDING,
    )
    submitted_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        is_approved_tutor = self.status == self.APPROVED
        if self.user.is_tutor != is_approved_tutor:
            self.user.is_tutor = is_approved_tutor
            self.user.save(update_fields=["is_tutor"])

        from marketplace.models import Tutor

        if is_approved_tutor:
            profile, created = Tutor.objects.get_or_create(
                user=self.user,
                defaults={
                    "name": self.name,
                    "subject": self.courses,
                    "bio": self.bio,
                    "hourly_rate": self.hourly_rate,
                    "experience_years": self.experience_years,
                    "languages": self.languages,
                    "availability": self.availability,
                },
            )
            if not created:
                profile.name = self.name
                profile.subject = self.courses
                profile.bio = self.bio
                profile.hourly_rate = self.hourly_rate
                profile.experience_years = self.experience_years
                profile.languages = self.languages
                profile.availability = self.availability
                profile.is_active = True
                profile.save(
                    update_fields=[
                        "name",
                        "subject",
                        "bio",
                        "hourly_rate",
                        "experience_years",
                        "languages",
                        "availability",
                        "is_active",
                    ]
                )
        else:
            Tutor.objects.filter(user=self.user, is_active=True).update(is_active=False)


class TutoringRequest(models.Model):
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name='requests')
    subject = models.CharField(max_length=100)
    description = models.TextField(blank=True, default="")
    availability = models.CharField(max_length=200)
    budget = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    is_open = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

class Application(models.Model):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    STATUS_CHOICES = [
        (PENDING, "Pending"),
        (ACCEPTED, "Accepted"),
        (REJECTED, "Rejected"),
    ]

    tutor = models.ForeignKey(User, on_delete=models.CASCADE, related_name='applications')
    tutoring_request = models.ForeignKey(TutoringRequest, on_delete=models.CASCADE, related_name='applications')
    comment = models.TextField(blank=True, default="")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=PENDING)


class Message(models.Model):
    application = models.ForeignKey(
        Application,
        on_delete=models.CASCADE,
        related_name="messages",
    )
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="sent_messages",
    )
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("created_at", "pk")
