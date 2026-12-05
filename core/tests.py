from decimal import Decimal
import re

from django.test import Client, TestCase
from django.urls import reverse

from marketplace.models import Tutor
from .models import Application, Message, TutorApplication, TutoringRequest, User


class TutoringRequestModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="bob",
            password="StrongPass!6384",
            student_id="S123",
        )
        self.tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )

    def test_request_stores_its_details_and_defaults_to_open(self):
        self.assertEqual(self.tutoring_request.student, self.user)
        self.assertEqual(self.tutoring_request.subject, "Math")
        self.assertEqual(self.tutoring_request.availability, "Weekdays")
        self.assertEqual(self.tutoring_request.budget, Decimal("25.00"))
        self.assertTrue(self.tutoring_request.is_open)


class TutorApplicationModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="applicant",
            password="StrongPass!6384",
            student_id="S789",
        )

    def test_new_application_is_pending_and_does_not_approve_user(self):
        application = TutorApplication.objects.create(
            user=self.user,
            courses="CS 3340",
            additional_info="Available after class",
        )

        self.user.refresh_from_db()
        self.assertEqual(application.status, TutorApplication.PENDING)
        self.assertFalse(self.user.is_tutor)

    def test_application_status_controls_tutor_approval(self):
        application = TutorApplication.objects.create(
            user=self.user,
            courses="CS 3340",
            name="Applicant Tutor",
            bio="I enjoy tutoring computer science.",
            hourly_rate=Decimal("25.00"),
            experience_years=2,
            languages="English, Spanish",
            availability="Weekday evenings",
        )

        application.status = TutorApplication.APPROVED
        application.save()
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_tutor)
        tutor = Tutor.objects.get(user=self.user)
        self.assertEqual(tutor.name, "Applicant Tutor")
        self.assertEqual(tutor.subject, "CS 3340")
        self.assertEqual(tutor.hourly_rate, Decimal("25.00"))

        application.status = TutorApplication.REJECTED
        application.save()
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_tutor)
        tutor.refresh_from_db()
        self.assertFalse(tutor.is_active)

    def test_approved_application_updates_existing_tutor_profile(self):
        application = TutorApplication.objects.create(
            user=self.user,
            courses="CS 3340",
            name="Original Tutor",
            bio="Original bio",
            hourly_rate=Decimal("25.00"),
            experience_years=2,
            languages="English",
            availability="Weekday evenings",
        )
        application.status = TutorApplication.APPROVED
        application.save()

        tutor = Tutor.objects.get(user=self.user)
        tutor.profile_image = "https://example.com/profile.png"
        tutor.background_checked = True
        tutor.save(update_fields=["profile_image", "background_checked"])

        application.courses = "CS 3340, MATH 1401"
        application.name = "Updated Tutor"
        application.bio = "Updated bio"
        application.hourly_rate = Decimal("30.00")
        application.experience_years = 4
        application.languages = "English, Spanish"
        application.availability = "Weekend mornings"
        application.save()

        tutor.refresh_from_db()
        self.assertEqual(tutor.subject, "CS 3340, MATH 1401")
        self.assertEqual(tutor.name, "Updated Tutor")
        self.assertEqual(tutor.bio, "Updated bio")
        self.assertEqual(tutor.hourly_rate, Decimal("30.00"))
        self.assertEqual(tutor.experience_years, 4)
        self.assertEqual(tutor.languages, "English, Spanish")
        self.assertEqual(tutor.availability, "Weekend mornings")
        self.assertTrue(tutor.is_active)
        self.assertEqual(tutor.profile_image, "https://example.com/profile.png")
        self.assertTrue(tutor.background_checked)


class TutorApplicationAdminTests(TestCase):
    def test_staff_can_see_submitted_applications_in_admin(self):
        admin_user = User.objects.create_user(
            username="siteadmin",
            password="StrongPass!6384",
            student_id="S001",
        )
        admin_user.is_staff = True
        admin_user.is_superuser = True
        admin_user.save(update_fields=["is_staff", "is_superuser"])
        applicant = User.objects.create_user(
            username="applicant",
            password="StrongPass!6384",
            student_id="S002",
        )
        TutorApplication.objects.create(
            user=applicant,
            name="Applicant Tutor",
            courses="CS 3340",
        )
        self.client.force_login(admin_user)

        response = self.client.get(reverse("admin:core_tutorapplication_changelist"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Applicant Tutor")
        self.assertContains(response, "CS 3340")


class AuthenticationViewTests(TestCase):
    def test_createsuperuser_prompts_for_student_id(self):
        self.assertIn("student_id", User.REQUIRED_FIELDS)

    def test_signup_creates_user_and_logs_them_in(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "newstudent",
                "student_id": "S456",
                "password1": "StrongPass!6384",
                "password2": "StrongPass!6384",
            },
        )

        self.assertRedirects(response, reverse("student_home"))
        self.assertTrue(User.objects.filter(username="newstudent").exists())
        user = User.objects.get(username="newstudent")
        self.assertEqual(self.client.session.get("_auth_user_id"), str(user.pk))

    def test_signup_with_tutor_request_redirects_to_application_without_approval(self):
        response = self.client.post(
            reverse("signup"),
            {
                "username": "tutorapplicant",
                "student_id": "S457",
                "password1": "StrongPass!6384",
                "password2": "StrongPass!6384",
                "apply_for_tutor": "on",
            },
        )

        self.assertRedirects(response, reverse("tutor_application_create"))
        user = User.objects.get(username="tutorapplicant")
        self.assertFalse(user.is_tutor)

    def test_login_redirects_to_student_home(self):
        User.objects.create_user(
            username="bob",
            password="StrongPass!6384",
            student_id="S123",
        )

        response = self.client.post(
            reverse("login"),
            {"username": "bob", "password": "StrongPass!6384"},
        )

        self.assertRedirects(response, reverse("student_home"))

    def test_login_rejects_external_next_url(self):
        User.objects.create_user(
            username="bob",
            password="StrongPass!6384",
            student_id="S123",
        )

        response = self.client.post(
            f"{reverse('login')}?next=https://example.com/",
            {"username": "bob", "password": "StrongPass!6384"},
        )

        self.assertRedirects(response, reverse("student_home"))

    def test_login_with_invalid_credentials_shows_form_error(self):
        response = self.client.post(
            reverse("login"),
            {"username": "unknown", "password": "incorrect"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Please enter a correct username and password")

    def test_logout_requires_post_and_clears_the_session(self):
        user = User.objects.create_user(
            username="logoutuser",
            password="StrongPass!6384",
            student_id="S458",
        )
        self.client.force_login(user)

        get_response = self.client.get(reverse("logout"))

        self.assertEqual(get_response.status_code, 405)
        self.assertEqual(self.client.session.get("_auth_user_id"), str(user.pk))

        post_response = self.client.post(reverse("logout"))

        self.assertRedirects(post_response, reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)


class TutorApplicationViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="applicant",
            password="StrongPass!6384",
            student_id="S890",
        )
        self.client.force_login(self.user)

    def test_application_submission_redirects_to_status_with_answers(self):
        response = self.client.post(
            reverse("tutor_application_create"),
            {
                "name": "Applicant Tutor",
                "courses": "CS 3340",
                "bio": "I enjoy helping students learn computer science.",
                "hourly_rate": "25.00",
                "experience_years": "2",
                "languages": "English, Spanish",
                "availability": "Weekday evenings",
                "additional_info": "Available after class",
            },
        )

        self.assertRedirects(response, reverse("tutor_application_status"))
        status_response = self.client.get(reverse("tutor_application_status"))
        self.assertContains(status_response, "Pending")
        self.assertContains(status_response, "CS 3340")

    def test_student_dashboard_links_back_to_application(self):
        TutorApplication.objects.create(
            user=self.user,
            courses="CS 3340",
        )

        response = self.client.get(reverse("student_home"))

        self.assertContains(response, reverse("tutor_application_status"))
        self.assertNotContains(response, "Apply to become a tutor")

    def test_approved_applicant_can_view_generated_tutor_profile(self):
        application = TutorApplication.objects.create(
            user=self.user,
            courses="CS 3340",
            name="Applicant Tutor",
            bio="I enjoy tutoring computer science.",
            hourly_rate=Decimal("25.00"),
            experience_years=2,
            languages="English, Spanish",
            availability="Weekday evenings",
        )
        application.status = TutorApplication.APPROVED
        application.save()

        response = self.client.get(reverse("tutor_profile"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Applicant Tutor")
        self.assertContains(response, "CS 3340")
        self.assertContains(response, "$25.00")

        status_response = self.client.get(reverse("tutor_application_status"))
        self.assertContains(status_response, reverse("tutor_profile"))


class StudentHomeViewTests(TestCase):
    def test_dashboard_redirects_anonymous_users_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("student_home"))

        self.assertRedirects(response, f"{reverse('login')}?next={reverse('student_home')}")

    def setUp(self):
        self.user = User.objects.create_user(
            username="bob",
            password="StrongPass!6384",
            student_id="S123",
        )
        self.client.force_login(self.user)

    def test_dashboard_makes_request_form_easy_to_find(self):
        response = self.client.get(reverse("student_home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="#new-request"')
        self.assertContains(response, "Post a tutoring request")
        self.assertContains(response, 'id="new-request"')
        self.assertContains(response, "Submit tutoring request")

    def test_dashboard_lists_the_current_users_requests(self):
        TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )

        response = self.client.get(reverse("student_home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context["tutoring_requests"]), 1)
        self.assertContains(response, "Math")
        tutoring_request = response.context["tutoring_requests"][0]
        self.assertContains(
            response,
            reverse("tutoring_request_detail", args=[tutoring_request.pk]),
        )
        self.assertNotContains(
            response,
            reverse("delete_tutoring_request", args=[tutoring_request.pk]),
        )

    def test_student_without_tutor_application_sees_apply_link(self):
        response = self.client.get(reverse("student_home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("tutor_application_create"))
        self.assertContains(response, "Apply to become a tutor")
        self.assertNotRegex(
            response.content.decode(),
            r"(?s)<!--.*?Apply to become a tutor.*?-->",
        )

    def test_tutor_dashboard_shows_application_status_separately_from_request_status(self):
        self.user.is_tutor = True
        self.user.save(update_fields=["is_tutor"])
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Accepted request",
            availability="Weekdays",
            budget=Decimal("25.00"),
            is_open=False,
        )
        Application.objects.create(
            tutor=self.user,
            tutoring_request=tutoring_request,
            status=Application.ACCEPTED,
        )

        response = self.client.get(reverse("student_home"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Application status: Accepted")
        self.assertContains(response, "Closed")

    def test_student_can_view_their_request_details(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            description="Help with algebra",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )

        response = self.client.get(
            reverse("tutoring_request_detail", args=[tutoring_request.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Help with algebra")
        self.assertContains(response, "Weekdays")
        self.assertContains(response, "$25.00")
        self.assertContains(response, "No tutors have applied yet.")
        self.assertContains(
            response,
            reverse("delete_tutoring_request", args=[tutoring_request.pk]),
        )

    def test_student_can_delete_their_request_and_related_applications(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )
        tutor = User.objects.create_user(
            username="deleteapplicant",
            password="StrongPass!6384",
            student_id="S131",
        )
        application = Application.objects.create(
            tutor=tutor,
            tutoring_request=tutoring_request,
        )

        response = self.client.post(
            reverse("delete_tutoring_request", args=[tutoring_request.pk])
        )

        self.assertRedirects(response, reverse("student_home"))
        self.assertFalse(TutoringRequest.objects.filter(pk=tutoring_request.pk).exists())
        self.assertFalse(Application.objects.filter(pk=application.pk).exists())

    def test_student_cannot_delete_another_students_request(self):
        other_user = User.objects.create_user(
            username="deleteowner",
            password="StrongPass!6384",
            student_id="S132",
        )
        tutoring_request = TutoringRequest.objects.create(
            student=other_user,
            subject="Private request",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )

        response = self.client.post(
            reverse("delete_tutoring_request", args=[tutoring_request.pk])
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(TutoringRequest.objects.filter(pk=tutoring_request.pk).exists())

    def test_delete_request_route_rejects_get(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )

        response = self.client.get(
            reverse("delete_tutoring_request", args=[tutoring_request.pk])
        )

        self.assertEqual(response.status_code, 405)
        self.assertTrue(TutoringRequest.objects.filter(pk=tutoring_request.pk).exists())

    def test_student_can_see_tutor_applications_and_comments(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            description="Help with algebra",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )
        tutor_user = User.objects.create_user(
            username="tutorapplicant",
            password="StrongPass!6384",
            student_id="S125",
            is_tutor=True,
        )
        Tutor.objects.create(
            user=tutor_user,
            name="Taylor Tutor",
            subject="Algebra",
            bio="Patient math tutor",
            hourly_rate=Decimal("30.00"),
        )
        Application.objects.create(
            tutor=tutor_user,
            tutoring_request=tutoring_request,
            comment="I can help with linear equations.",
        )

        response = self.client.get(
            reverse("tutoring_request_detail", args=[tutoring_request.pk])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Taylor Tutor")
        self.assertContains(response, "Algebra")
        self.assertContains(response, "Patient math tutor")
        self.assertContains(response, "$30.00")
        self.assertContains(
            response,
            reverse("tutor_public_profile", args=[tutor_user.tutor_profile.pk]),
        )
        self.assertContains(response, "I can help with linear equations.")

    def test_student_cannot_view_another_students_request(self):
        other_user = User.objects.create_user(
            username="otherstudent",
            password="StrongPass!6384",
            student_id="S124",
        )
        tutoring_request = TutoringRequest.objects.create(
            student=other_user,
            subject="Private request",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )

        response = self.client.get(
            reverse("tutoring_request_detail", args=[tutoring_request.pk])
        )

        self.assertEqual(response.status_code, 404)

    def test_owner_accepting_application_closes_request_and_rejects_others(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )
        accepted_tutor = User.objects.create_user(
            username="acceptedtutor",
            password="StrongPass!6384",
            student_id="S126",
        )
        other_tutor = User.objects.create_user(
            username="othertutor",
            password="StrongPass!6384",
            student_id="S127",
        )
        accepted_application = Application.objects.create(
            tutor=accepted_tutor,
            tutoring_request=tutoring_request,
            comment="I can help.",
        )
        other_application = Application.objects.create(
            tutor=other_tutor,
            tutoring_request=tutoring_request,
            comment="I can help too.",
        )

        response = self.client.post(
            reverse(
                "accept_tutor_application",
                args=[tutoring_request.pk, accepted_application.pk],
            )
        )

        self.assertRedirects(
            response,
            reverse("tutoring_request_detail", args=[tutoring_request.pk]),
        )
        tutoring_request.refresh_from_db()
        accepted_application.refresh_from_db()
        other_application.refresh_from_db()
        self.assertFalse(tutoring_request.is_open)
        self.assertEqual(accepted_application.status, Application.ACCEPTED)
        self.assertEqual(other_application.status, Application.REJECTED)

    def test_non_owner_cannot_accept_an_application(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )
        tutor = User.objects.create_user(
            username="applicant",
            password="StrongPass!6384",
            student_id="S128",
        )
        application = Application.objects.create(
            tutor=tutor,
            tutoring_request=tutoring_request,
        )
        other_student = User.objects.create_user(
            username="otherowner",
            password="StrongPass!6384",
            student_id="S129",
        )
        self.client.force_login(other_student)

        response = self.client.post(
            reverse(
                "accept_tutor_application",
                args=[tutoring_request.pk, application.pk],
            )
        )

        self.assertEqual(response.status_code, 404)
        tutoring_request.refresh_from_db()
        application.refresh_from_db()
        self.assertTrue(tutoring_request.is_open)
        self.assertEqual(application.status, Application.PENDING)

    def test_accept_application_route_rejects_get(self):
        tutoring_request = TutoringRequest.objects.create(
            student=self.user,
            subject="Math",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )
        tutor = User.objects.create_user(
            username="getapplicant",
            password="StrongPass!6384",
            student_id="S130",
        )
        application = Application.objects.create(
            tutor=tutor,
            tutoring_request=tutoring_request,
        )

        response = self.client.get(
            reverse(
                "accept_tutor_application",
                args=[tutoring_request.pk, application.pk],
            )
        )

        self.assertEqual(response.status_code, 405)

    def test_dashboard_submission_creates_request_for_current_user(self):
        response = self.client.post(
            reverse("student_home"),
            {
                "subject": "Physics",
                "description": "Help with mechanics",
                "availability_day": "Tuesday",
                "availability_start": "13:00",
                "availability_end": "14:00",
                "budget": "30.00",
            },
        )

        self.assertRedirects(response, reverse("student_home"))
        tutoring_request = TutoringRequest.objects.get(subject="Physics")
        self.assertEqual(tutoring_request.student, self.user)
        self.assertEqual(tutoring_request.availability, "Tuesday, 1:00 PM - 2:00 PM")


class ApplicationMessagesViewTests(TestCase):
    def setUp(self):
        self.student = User.objects.create_user(
            username="message_student",
            password="StrongPass!6384",
            student_id="S201",
        )
        self.tutor = User.objects.create_user(
            username="message_tutor",
            password="StrongPass!6384",
            student_id="S202",
        )
        self.outsider = User.objects.create_user(
            username="message_outsider",
            password="StrongPass!6384",
            student_id="S203",
        )
        self.tutoring_request = TutoringRequest.objects.create(
            student=self.student,
            subject="Private math help",
            availability="Weekdays",
            budget=Decimal("25.00"),
        )
        self.application = Application.objects.create(
            tutor=self.tutor,
            tutoring_request=self.tutoring_request,
            status=Application.ACCEPTED,
        )

    def test_student_and_accepted_tutor_can_exchange_messages(self):
        self.client.force_login(self.student)
        response = self.client.post(
            reverse("application_messages", args=[self.application.pk]),
            {"body": "Can we meet after class?"},
        )

        self.assertRedirects(
            response,
            reverse("application_messages", args=[self.application.pk]),
        )
        student_message = Message.objects.get()
        self.assertEqual(student_message.sender, self.student)
        self.assertEqual(student_message.application, self.application)

        self.client.force_login(self.tutor)
        response = self.client.post(
            reverse("application_messages", args=[self.application.pk]),
            {"body": "Yes, that works for me."},
        )
        self.assertRedirects(
            response,
            reverse("application_messages", args=[self.application.pk]),
        )
        response = self.client.get(
            reverse("application_messages", args=[self.application.pk])
        )
        self.assertContains(response, "Can we meet after class?")
        self.assertContains(response, "Yes, that works for me.")
        self.assertEqual(Message.objects.count(), 2)

    def test_student_message_post_passes_csrf_checks(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.student)
        conversation_url = reverse(
            "application_messages",
            args=[self.application.pk],
        )
        form_response = client.get(conversation_url)
        self.assertEqual(form_response.status_code, 200)
        self.assertIn("no-store", form_response.headers["Cache-Control"])

        csrf_token = re.search(
            rb'name="csrfmiddlewaretoken" value="([^"]+)"',
            form_response.content,
        ).group(1).decode()
        response = client.post(
            conversation_url,
            {
                "body": "I would like to discuss the schedule.",
                "csrfmiddlewaretoken": csrf_token,
            },
        )

        self.assertRedirects(response, conversation_url)
        message = Message.objects.get()
        self.assertEqual(message.sender, self.student)
        self.assertEqual(message.body, "I would like to discuss the schedule.")

    def test_unrelated_user_cannot_view_or_post_to_conversation(self):
        Message.objects.create(
            application=self.application,
            sender=self.student,
            body="Only the participants should see this.",
        )
        self.client.force_login(self.outsider)

        response = self.client.get(
            reverse("application_messages", args=[self.application.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertNotContains(response, "Only the participants should see this.", status_code=404)

        response = self.client.post(
            reverse("application_messages", args=[self.application.pk]),
            {"body": "Unauthorized message"},
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(Message.objects.count(), 1)

    def test_pending_application_cannot_be_used_for_messaging(self):
        self.application.status = Application.PENDING
        self.application.save(update_fields=["status"])
        self.client.force_login(self.student)

        response = self.client.get(
            reverse("application_messages", args=[self.application.pk])
        )
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            reverse("application_messages", args=[self.application.pk]),
            {"body": "This should not be sent."},
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(Message.objects.exists())
