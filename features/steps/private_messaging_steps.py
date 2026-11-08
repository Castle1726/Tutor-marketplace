import re
from decimal import Decimal
from uuid import uuid4

from behave import given, then, when
from django.test import Client
from django.urls import reverse

from core.models import Application, Message, TutoringRequest, User


def create_conversation(context, status=Application.ACCEPTED):
    suffix = uuid4().hex[:12]
    context.student = User.objects.create_user(
        username=f"student_{suffix}",
        password="TestPassword123!",
        student_id=f"S{suffix}",
    )
    context.tutor = User.objects.create_user(
        username=f"tutor_{suffix}",
        password="TestPassword123!",
        student_id=f"T{suffix}",
        is_tutor=True,
    )
    context.outsider = User.objects.create_user(
        username=f"outsider_{suffix}",
        password="TestPassword123!",
        student_id=f"O{suffix}",
    )
    context.tutoring_request = TutoringRequest.objects.create(
        student=context.student,
        subject="Private math help",
        availability="Weekdays",
        budget=Decimal("25.00"),
    )
    context.application = Application.objects.create(
        tutor=context.tutor,
        tutoring_request=context.tutoring_request,
        status=status,
    )
    context.client = Client()
    context.conversation_url = reverse(
        "application_messages",
        args=[context.application.pk],
    )


def post_message(context, body):
    data = {"body": body}
    if getattr(context, "csrf_enforced", False):
        data["csrfmiddlewaretoken"] = context.csrf_token
    context.response = context.client.post(context.conversation_url, data)


@given("a student has accepted a tutor's application for a tutoring request")
@given("a student and tutor have an accepted application")
@given("a student has an accepted tutoring application conversation")
def given_accepted_application(context):
    create_conversation(context)


@given("a tutor has a pending application for a student's tutoring request")
def given_pending_application(context):
    create_conversation(context, status=Application.PENDING)


@given("the student is signed in")
def student_signs_in(context):
    context.client.force_login(context.student)


@given("an unrelated user is signed in")
def outsider_signs_in(context):
    context.client.force_login(context.outsider)


@given("the student has signed in since the conversation form was last loaded")
def student_signs_in_with_csrf_enforced(context):
    context.client = Client(enforce_csrf_checks=True)
    context.client.force_login(context.student)
    context.csrf_enforced = True


@when('the student sends "{body}" in the conversation')
@when('the student sends "{body}"')
def student_sends_message(context, body):
    post_message(context, body)


@when("the tutor signs in and opens the same conversation")
def tutor_opens_conversation(context):
    context.client.force_login(context.tutor)
    context.response = context.client.get(context.conversation_url)


@when('the tutor replies "{body}"')
def tutor_replies(context, body):
    post_message(context, body)


@when("the student opens the conversation")
@when("the student reloads the conversation")
def student_opens_conversation(context):
    context.response = context.client.get(context.conversation_url)
    if getattr(context, "csrf_enforced", False):
        token_match = re.search(
            rb'name="csrfmiddlewaretoken" value="([^"]+)"',
            context.response.content,
        )
        assert token_match, "Conversation form did not render a CSRF token"
        context.csrf_token = token_match.group(1).decode()


@when("the tutor tries to open the conversation")
def tutor_tries_to_open_conversation(context):
    context.client.force_login(context.tutor)
    context.response = context.client.get(context.conversation_url)


@when("the unrelated user tries to open their conversation")
def outsider_tries_to_open_conversation(context):
    context.response = context.client.get(context.conversation_url)


@when("the unrelated user tries to send a message")
def outsider_tries_to_send_message(context):
    context.response = context.client.post(
        context.conversation_url,
        {"body": "Unauthorized message"},
    )


@then('the tutor sees "{body}"')
@then('the student sees "{body}"')
def participant_sees_message(context, body):
    assert context.response.status_code == 200
    assert body in context.response.content.decode()


@then("access to the conversation is denied")
def conversation_access_is_denied(context):
    assert context.response.status_code == 404


@then("no message is created")
@then("the message is not created")
def no_message_created(context):
    assert not Message.objects.filter(application=context.application).exists()


@then("the message is added to the conversation")
def message_is_added(context):
    assert context.response.status_code == 302
    assert Message.objects.filter(
        application=context.application,
        sender=context.student,
        body="I would like to discuss the schedule.",
    ).exists()


@then("the request is not rejected for an invalid CSRF token")
def request_passes_csrf(context):
    assert context.response.status_code != 403