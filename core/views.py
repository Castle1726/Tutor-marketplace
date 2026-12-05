from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import MessageForm, SignupForm, TutorApplicationForm, TutoringRequestForm
from .models import Application, Message, TutorApplication, TutoringRequest


@never_cache
def login_view(request):
    if request.user.is_authenticated:
        return redirect("student_home")

    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            next_url = request.GET.get("next", "student_home")
            if not url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                next_url = "student_home"
            return redirect(next_url)
    else:
        form = AuthenticationForm(request)

    return render(request, "core/login.html", {"form": form})


def signup_view(request):
    if request.user.is_authenticated:
        return redirect("student_home")

    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            apply_for_tutor = form.cleaned_data["apply_for_tutor"]
            user = form.save()
            login(request, user)
            if apply_for_tutor:
                return redirect("tutor_application_create")
            return redirect("student_home")
    else:
        form = SignupForm()

    return render(request, "core/signup.html", {"form": form})


@require_POST
def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def tutor_application_create(request):
    if hasattr(request.user, "tutor_application"):
        return redirect("tutor_application_status")

    if request.method == "POST":
        form = TutorApplicationForm(request.POST)
        if form.is_valid():
            application = form.save(commit=False)
            application.user = request.user
            application.save()
            return redirect("tutor_application_status")
    else:
        form = TutorApplicationForm()

    return render(request, "core/tutor_application_form.html", {"form": form})


@login_required
def tutor_application_status(request):
    application = get_object_or_404(TutorApplication, user=request.user)
    return render(
        request,
        "core/tutor_application_status.html",
        {"application": application},
    )


@login_required
@never_cache
def student_home(request):
    if request.method == "POST":
        form = TutoringRequestForm(request.POST)
        if form.is_valid():
            if request.user.is_authenticated:
                tutoring_request = form.save(commit=False)
                tutoring_request.student = request.user
                tutoring_request.save()
                return redirect("student_home")
            form.add_error(None, "Log in before posting a tutoring request.")
    else:
        form = TutoringRequestForm()

    tutoring_requests = (
        TutoringRequest.objects.filter(student=request.user)
        .annotate(application_count=Count("applications"))
        .order_by("-id")
    )
    context = {
        "applications": request.user.applications.all(),
        "student_name": request.user.first_name or request.user.username,
        "form": form,
        "tutoring_requests": tutoring_requests,
        "tutor_application": getattr(request.user, "tutor_application", None),
    }
    
    return render(request, "core/student_home.html", context)


@login_required
@never_cache
def tutoring_request_detail(request, pk):
    tutoring_request = get_object_or_404(
        TutoringRequest,
        pk=pk,
        student=request.user,
    )
    applications = tutoring_request.applications.select_related(
        "tutor",
        "tutor__tutor_profile",
    )
    return render(
        request,
        "core/tutoring_request_detail.html",
        {
            "tutoring_request": tutoring_request,
            "applications": applications,
        },
    )


@login_required
@require_POST
def delete_tutoring_request(request, pk):
    tutoring_request = get_object_or_404(
        TutoringRequest,
        pk=pk,
        student=request.user,
    )
    tutoring_request.delete()
    return redirect("student_home")


@login_required
@require_POST
def accept_tutor_application(request, pk, application_pk):
    with transaction.atomic():
        tutoring_request = get_object_or_404(
            TutoringRequest.objects.select_for_update(),
            pk=pk,
            student=request.user,
        )
        if not tutoring_request.is_open:
            return redirect("tutoring_request_detail", pk=tutoring_request.pk)

        application = get_object_or_404(
            Application,
            pk=application_pk,
            tutoring_request=tutoring_request,
        )
        application.status = Application.ACCEPTED
        application.save(update_fields=["status"])
        tutoring_request.applications.exclude(pk=application.pk).update(
            status=Application.REJECTED,
        )
        tutoring_request.is_open = False
        tutoring_request.save(update_fields=["is_open"])

    return redirect("tutoring_request_detail", pk=tutoring_request.pk)


@login_required
@never_cache
def application_messages(request, pk):
    application = get_object_or_404(
        Application.objects.filter(status=Application.ACCEPTED)
        .filter(
            Q(tutoring_request__student=request.user) | Q(tutor=request.user)
        )
        .select_related("tutor", "tutoring_request__student"),
        pk=pk,
    )

    if request.method == "POST":
        form = MessageForm(request.POST)
        if form.is_valid():
            message = form.save(commit=False)
            message.application = application
            message.sender = request.user
            message.save()
            return redirect("application_messages", pk=application.pk)
    else:
        form = MessageForm()

    return render(
        request,
        "core/application_messages.html",
        {
            "application": application,
            "messages": application.messages.select_related("sender"),
            "form": form,
        },
    )
