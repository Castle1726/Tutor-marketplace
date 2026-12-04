# Handles displaying and creating tutoring requests.
from decimal import Decimal, InvalidOperation

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache

from core.models import Application, TutorApplication, TutoringRequest
from .forms import ApplicationForm, TutorProfileForm, TutoringRequestForm
from .models import Tutor


@login_required
def marketplace_list(request):
    if not request.user.is_tutor:
        return redirect("student_home")

    tutoring_requests = TutoringRequest.objects.filter(is_open=True).exclude(
        student=request.user
    )

    subject = request.GET.get("subject", "").strip()
    if subject:
        tutoring_requests = tutoring_requests.filter(subject__icontains=subject)

    availability = request.GET.get("availability", "").strip()
    availability_days = TutoringRequestForm.AVAILABILITY_DAYS
    valid_days = {day for day, _ in availability_days}
    if availability not in valid_days:
        availability = ""
    if availability:
        tutoring_requests = tutoring_requests.filter(
            availability__icontains=availability
        )

    max_budget = request.GET.get("max_budget", "").strip()
    if max_budget:
        try:
            budget_limit = Decimal(max_budget)
        except InvalidOperation:
            max_budget = ""
        else:
            if budget_limit.is_finite() and budget_limit >= 0:
                tutoring_requests = tutoring_requests.filter(
                    budget__lte=budget_limit
                )
            else:
                max_budget = ""

    sort = request.GET.get("sort", "newest")
    if sort == "budget_low":
        tutoring_requests = tutoring_requests.order_by("budget")
    elif sort == "budget_high":
        tutoring_requests = tutoring_requests.order_by("-budget")
    else:
        sort = "newest"
        tutoring_requests = tutoring_requests.order_by("-created_at")

    return render(request, "marketplace/marketplace_list.html", {
        "requests": tutoring_requests,
        "subject": subject,
        "availability": availability,
        "availability_days": availability_days,
        "max_budget": max_budget,
        "sort": sort,
    })

# Save a request submitted by a logged-in student.
@login_required
def create_request(request):
    if request.method == "POST":
        form = TutoringRequestForm(request.POST)

        if form.is_valid():
            new_request = form.save(commit=False)

            # Link the request to the student who submitted it.
            new_request.student = request.user
            new_request.save()

            return redirect("student_home")
    else:
        form = TutoringRequestForm()

    return render(request, "create_request.html", {"form": form})


@login_required
def tutor_profile(request):
    if not request.user.is_tutor:
        return redirect("student_home")

    tutor = get_object_or_404(Tutor, user=request.user, is_active=True)
    return render(request, "marketplace/tutor_profile.html", {"tutor": tutor})


@login_required
def edit_tutor_profile(request):
    if not request.user.is_tutor:
        return redirect("student_home")

    tutor = get_object_or_404(Tutor, user=request.user, is_active=True)
    if request.method == "POST":
        form = TutorProfileForm(request.POST, instance=tutor)
        if form.is_valid():
            with transaction.atomic():
                tutor = form.save()
                try:
                    application = request.user.tutor_application
                except TutorApplication.DoesNotExist:
                    application = None

                if application and application.status == TutorApplication.APPROVED:
                    application.name = tutor.name
                    application.courses = tutor.subject
                    application.bio = tutor.bio
                    application.hourly_rate = tutor.hourly_rate
                    application.experience_years = tutor.experience_years
                    application.languages = tutor.languages
                    application.availability = tutor.availability
                    application.save(
                        update_fields=[
                            "name",
                            "courses",
                            "bio",
                            "hourly_rate",
                            "experience_years",
                            "languages",
                            "availability",
                        ]
                    )
            return redirect("tutor_profile")
    else:
        form = TutorProfileForm(instance=tutor)

    return render(
        request,
        "marketplace/tutor_profile_edit.html",
        {"form": form},
    )


@login_required
def tutor_public_profile(request, pk):
    tutor = get_object_or_404(Tutor, pk=pk, is_active=True)
    return render(request, "marketplace/tutor_profile.html", {"tutor": tutor})



@login_required
@never_cache
def create_application(request, pk):
    if not request.user.is_tutor:
        return redirect("student_home")

    tutoring_request = get_object_or_404(TutoringRequest, pk=pk)
    if not tutoring_request.is_open:
        return redirect("marketplace_list")

    tutor = get_object_or_404(Tutor, user=request.user, is_active=True)

    if tutoring_request.student == tutor.user:
        return redirect("marketplace_list")

    tutor_user = tutor.user
    if Application.objects.filter(
        tutor=tutor_user,
        tutoring_request=tutoring_request,
    ).exists():
        return redirect('marketplace_list')

    if request.method == "POST":
        form = ApplicationForm(request.POST)

        if form.is_valid():
            new_application = form.save(commit=False)

            # Link the application to its tutor and tutoring request.
            new_application.tutor = tutor_user
            new_application.tutoring_request = tutoring_request
            new_application.save()

            return redirect("marketplace_list")
    else:
        form = ApplicationForm()

    return render(
        request,
        "create_application.html",
        {"form": form, "tutoring_request": tutoring_request},
    )
