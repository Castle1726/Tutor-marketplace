from decimal import Decimal
import re

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from core.models import Application, TutorApplication, TutoringRequest
from .forms import TutoringRequestForm
from .models import Tutor, TutorBooking


class TutorBookingConstraintTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="bookingstudent",
            password="testpass123",
            student_id="S050",
        )
        self.tutor = Tutor.objects.create(
            name="Booking tutor",
            subject="Math",
            bio="Tutor bio",
            hourly_rate=Decimal("20.00"),
        )

    def create_booking(self, status):
        return TutorBooking.objects.create(
            student=self.student,
            tutor=self.tutor,
            session_date="2026-12-10",
            session_time="14:00",
            status=status,
        )

    def test_active_slot_is_unique_and_cancelled_slot_can_be_rebooked(self):
        self.create_booking("cancelled")
        self.create_booking("cancelled")
        booking = self.create_booking("pending")

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.create_booking("confirmed")

        booking.status = "cancelled"
        booking.save(update_fields=["status"])
        replacement = self.create_booking("pending")

        self.assertEqual(replacement.status, "pending")


class MarketplaceFilterTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="filterstudent",
            password="testpass123",
            student_id="S100",
        )
        tutor = user_model.objects.create_user(
            username="filtertutor",
            password="testpass123",
            student_id="S101",
            is_tutor=True,
        )
        self.client.force_login(tutor)

        TutoringRequest.objects.create(
            student=self.student,
            subject="Chemistry",
            description="Help with chemistry",
            availability="Monday evening",
            budget=Decimal("20.00"),
        )
        TutoringRequest.objects.create(
            student=self.student,
            subject="Math",
            description="Help with math",
            availability="Tuesday morning",
            budget=Decimal("30.00"),
        )

    def test_filter_by_subject(self):
        response = self.client.get(
            reverse("marketplace_list"),
            {"subject": "Chemistry"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["requests"]), 1)
        self.assertEqual(response.context["requests"][0].subject, "Chemistry")

    def test_filter_by_availability(self):
        response = self.client.get(
            reverse("marketplace_list"),
            {"availability": "Tuesday"},
        )

        self.assertEqual(len(response.context["requests"]), 1)
        self.assertEqual(response.context["requests"][0].subject, "Math")
        self.assertEqual(response.context["availability"], "Tuesday")

    def test_invalid_availability_filter_is_ignored(self):
        response = self.client.get(
            reverse("marketplace_list"),
            {"availability": "weekday afternoons"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["requests"]), 2)
        self.assertEqual(response.context["availability"], "")

    def test_filter_by_max_budget(self):
        response = self.client.get(
            reverse("marketplace_list"),
            {"max_budget": "25"},
        )

        self.assertEqual(len(response.context["requests"]), 1)
        self.assertEqual(response.context["requests"][0].subject, "Chemistry")

    def test_invalid_budget_filter_is_ignored(self):
        response = self.client.get(
            reverse("marketplace_list"),
            {"max_budget": "not-a-number"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["requests"]), 2)

    def test_sort_by_lowest_budget(self):
        response = self.client.get(
            reverse("marketplace_list"),
            {"sort": "budget_low"},
        )

        requests = list(response.context["requests"])
        self.assertEqual([item.subject for item in requests], ["Chemistry", "Math"])


class AvailabilityFormTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="availabilitystudent",
            password="testpass123",
            student_id="S102",
        )

    def test_save_structured_availability(self):
        form = TutoringRequestForm(data={
            "subject": "Calculus II",
            "description": "Help with calculus",
            "budget": "20.00",
            "availability_day": "Monday",
            "availability_start": "16:00",
            "availability_end": "18:00",
        })

        self.assertTrue(form.is_valid(), form.errors)
        request = form.save(commit=False)
        request.student = self.student
        request.save()

        self.assertEqual(request.availability, "Monday, 4:00 PM - 6:00 PM")

    def test_end_time_before_start_time_is_rejected(self):
        form = TutoringRequestForm(data={
            "subject": "Calculus II",
            "description": "Help with calculus",
            "budget": "20.00",
            "availability_day": "Monday",
            "availability_start": "18:00",
            "availability_end": "16:00",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("availability_end", form.errors)

    def test_start_and_end_time_cannot_be_equal(self):
        form = TutoringRequestForm(data={
            "subject": "Calculus II",
            "description": "Help with calculus",
            "budget": "20.00",
            "availability_day": "Monday",
            "availability_start": "16:00",
            "availability_end": "16:00",
        })

        self.assertFalse(form.is_valid())
        self.assertIn("availability_end", form.errors)


class MarketplaceRequestFlowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="requeststudent",
            password="testpass123",
            student_id="S200",
        )
        self.client.force_login(self.student)

    def test_marketplace_lists_only_open_requests_for_tutors(self):
        self.student.is_tutor = True
        self.student.save(update_fields=["is_tutor"])
        request_owner = get_user_model().objects.create_user(
            username="openrequeststudent",
            password="testpass123",
            student_id="S104",
        )
        TutoringRequest.objects.create(
            student=request_owner,
            subject="Chemistry",
            description="Help with stoichiometry",
            availability="Friday afternoon",
            budget=Decimal("20.00"),
        )
        TutoringRequest.objects.create(
            student=request_owner,
            subject="Closed request",
            availability="Monday morning",
            budget=Decimal("15.00"),
            is_open=False,
        )

        response = self.client.get(reverse("marketplace_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Chemistry")
        self.assertContains(response, "Help with stoichiometry")
        self.assertNotContains(response, "Closed request")

    def test_marketplace_hides_the_current_tutors_own_requests(self):
        self.student.is_tutor = True
        self.student.save(update_fields=["is_tutor"])
        TutoringRequest.objects.create(
            student=self.student,
            subject="My own request",
            availability="Wednesday afternoon",
            budget=Decimal("20.00"),
        )
        other_student = get_user_model().objects.create_user(
            username="otherrequeststudent",
            password="testpass123",
            student_id="S103",
        )
        TutoringRequest.objects.create(
            student=other_student,
            subject="Another student's request",
            availability="Thursday afternoon",
            budget=Decimal("20.00"),
        )

        response = self.client.get(reverse("marketplace_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Another student&#x27;s request")
        self.assertNotContains(response, "My own request")

    def test_non_tutor_cannot_browse_marketplace(self):
        response = self.client.get(reverse("marketplace_list"))

        self.assertRedirects(response, reverse("student_home"))

    def test_marketplace_post_creates_a_core_request(self):
        response = self.client.post(
            reverse("create_request"),
            {
                "subject": "Physics",
                "description": "Help with mechanics",
                "availability_day": "Monday",
                "availability_start": "18:00",
                "availability_end": "19:00",
                "budget": "25.00",
            },
        )

        self.assertRedirects(response, reverse("student_home"))
        tutoring_request = TutoringRequest.objects.get(subject="Physics")
        self.assertEqual(tutoring_request.student, self.student)
        self.assertEqual(tutoring_request.description, "Help with mechanics")
        self.assertEqual(tutoring_request.availability, "Monday, 6:00 PM - 7:00 PM")


class MarketplaceApplicationFlowTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.student = user_model.objects.create_user(
            username="applicationstudent",
            password="testpass123",
            student_id="S300",
        )
        self.tutor_user = user_model.objects.create_user(
            username="applicationtutor",
            password="testpass123",
            student_id="S301",
            is_tutor=True,
        )
        self.tutor = Tutor.objects.create(
            user=self.tutor_user,
            name="Charlie",
            subject="All subjects",
            bio="Experienced tutor",
            hourly_rate=Decimal("15.00"),
            experience_years=5,
        )
        self.tutoring_request = TutoringRequest.objects.create(
            student=self.student,
            subject="Open request",
            availability="Monday morning",
            budget=Decimal("15.00"),
        )
        self.client.force_login(self.tutor_user)

    def test_application_post_creates_a_core_application(self):
        response = self.client.post(
            reverse("create_application", args=[self.tutoring_request.pk]),
            {"comment": "I have experience tutoring for that class."},
        )

        self.assertRedirects(response, reverse("marketplace_list"))
        application = Application.objects.get(
            tutoring_request=self.tutoring_request,
            tutor=self.tutor_user,
        )
        self.assertEqual(application.comment, "I have experience tutoring for that class.")

    def test_application_form_identifies_the_request_and_action(self):
        response = self.client.get(
            reverse("create_application", args=[self.tutoring_request.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Apply to help with Open request")
        self.assertContains(response, "Submit application")

    def test_application_comment_post_passes_csrf_checks(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.tutor_user)
        application_url = reverse(
            "create_application",
            args=[self.tutoring_request.pk],
        )
        form_response = client.get(application_url)
        self.assertEqual(form_response.status_code, 200)
        self.assertIn("no-store", form_response.headers["Cache-Control"])

        csrf_token = re.search(
            rb'name="csrfmiddlewaretoken" value="([^"]+)"',
            form_response.content,
        ).group(1).decode()
        response = client.post(
            application_url,
            {
                "comment": "I can help with this course.",
                "csrfmiddlewaretoken": csrf_token,
            },
        )

        self.assertRedirects(response, reverse("marketplace_list"))
        self.assertTrue(
            Application.objects.filter(
                tutor=self.tutor_user,
                tutoring_request=self.tutoring_request,
                comment="I can help with this course.",
            ).exists()
        )

    def test_student_can_view_active_applicant_tutor_profile(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("tutor_public_profile", args=[self.tutor.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Charlie")
        self.assertContains(response, "Experienced tutor")
        self.assertNotContains(response, reverse("edit_tutor_profile"))

    def test_tutor_can_edit_own_profile_and_approved_application(self):
        application = TutorApplication.objects.create(
            user=self.tutor_user,
            courses=self.tutor.subject,
            name=self.tutor.name,
            bio=self.tutor.bio,
            hourly_rate=self.tutor.hourly_rate,
            experience_years=self.tutor.experience_years,
            status=TutorApplication.APPROVED,
        )

        response = self.client.get(reverse("tutor_profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("edit_tutor_profile"))

        response = self.client.post(
            reverse("edit_tutor_profile"),
            {
                "name": "Updated Charlie",
                "subject": "Math, Physics",
                "bio": "Updated tutor bio",
                "hourly_rate": "22.50",
                "experience_years": "7",
                "languages": "English, Spanish",
                "availability": "Weekends",
                "profile_image": "https://example.com/charlie.png",
            },
        )

        self.assertRedirects(response, reverse("tutor_profile"))
        self.tutor.refresh_from_db()
        application.refresh_from_db()
        self.assertEqual(self.tutor.name, "Updated Charlie")
        self.assertEqual(self.tutor.subject, "Math, Physics")
        self.assertEqual(self.tutor.bio, "Updated tutor bio")
        self.assertEqual(self.tutor.hourly_rate, Decimal("22.50"))
        self.assertEqual(self.tutor.experience_years, 7)
        self.assertEqual(self.tutor.languages, "English, Spanish")
        self.assertEqual(self.tutor.availability, "Weekends")
        self.assertEqual(
            self.tutor.profile_image,
            "https://example.com/charlie.png",
        )
        self.assertEqual(application.name, self.tutor.name)
        self.assertEqual(application.courses, self.tutor.subject)

    def test_non_tutor_cannot_edit_tutor_profile(self):
        self.client.force_login(self.student)

        response = self.client.get(reverse("edit_tutor_profile"))

        self.assertRedirects(response, reverse("student_home"))

    def test_student_cannot_view_inactive_tutor_profile(self):
        self.tutor.is_active = False
        self.tutor.save(update_fields=["is_active"])
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("tutor_public_profile", args=[self.tutor.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_non_tutor_cannot_create_application(self):
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("create_application", args=[self.tutoring_request.pk])
        )

        self.assertRedirects(response, reverse("student_home"))

    def test_tutor_cannot_apply_twice_to_one_request(self):
        url = reverse("create_application", args=[self.tutoring_request.pk])
        self.client.post(url, {"comment": "First application"})
        response = self.client.post(url, {"comment": "Second application"})

        self.assertRedirects(response, reverse("marketplace_list"))
        self.assertEqual(self.tutoring_request.applications.count(), 1)

    def test_tutor_cannot_apply_to_a_closed_request(self):
        self.tutoring_request.is_open = False
        self.tutoring_request.save(update_fields=["is_open"])

        response = self.client.post(
            reverse("create_application", args=[self.tutoring_request.pk]),
            {"comment": "Application for a closed request"},
        )

        self.assertRedirects(response, reverse("marketplace_list"))
        self.assertEqual(self.tutoring_request.applications.count(), 0)
