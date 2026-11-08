from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Message, TutorApplication, TutoringRequest, User


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 3}),
        }


class TutoringRequestForm(forms.ModelForm):
    AVAILABILITY_DAYS = [
        ("Monday", "Monday"),
        ("Tuesday", "Tuesday"),
        ("Wednesday", "Wednesday"),
        ("Thursday", "Thursday"),
        ("Friday", "Friday"),
        ("Saturday", "Saturday"),
        ("Sunday", "Sunday"),
    ]

    availability_day = forms.ChoiceField(
        choices=AVAILABILITY_DAYS,
        label="Available day",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    availability_start = forms.TimeField(
        widget=forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
        label="Start time",
    )
    availability_end = forms.TimeField(
        widget=forms.TimeInput(attrs={"type": "time", "class": "form-control"}),
        label="End time",
    )

    class Meta:
        model = TutoringRequest
        fields = ["subject", "description", "budget"]
        widgets = {
            "subject": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., CS 3340"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3}),
            "budget": forms.NumberInput(attrs={"class": "form-control", "min": "0", "step": "0.01"}),
        }

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get("availability_start")
        end = cleaned_data.get("availability_end")

        if start and end and end <= start:
            self.add_error(
                "availability_end",
                "End time must be later than start time.",
            )

        return cleaned_data

    def save(self, commit=True):
        request = super().save(commit=False)
        day = self.cleaned_data["availability_day"]
        start = self.cleaned_data["availability_start"]
        end = self.cleaned_data["availability_end"]
        start_text = start.strftime("%I:%M %p").lstrip("0")
        end_text = end.strftime("%I:%M %p").lstrip("0")
        request.availability = f"{day}, {start_text} - {end_text}"

        if commit:
            request.save()

        return request


class SignupForm(UserCreationForm):
    student_id = forms.CharField(max_length=20)
    apply_for_tutor = forms.BooleanField(required=False)

    class Meta:
        model = User
        fields = ["username", "student_id", "password1", "password2"]


class TutorApplicationForm(forms.ModelForm):
    courses = forms.CharField(max_length=100)
    hourly_rate = forms.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={"min": "0", "step": "0.01"}),
    )
    experience_years = forms.IntegerField(
        min_value=0,
        widget=forms.NumberInput(attrs={"min": "0"}),
    )

    class Meta:
        model = TutorApplication
        fields = [
            "name",
            "courses",
            "bio",
            "hourly_rate",
            "experience_years",
            "languages",
            "availability",
            "additional_info",
        ]
        labels = {
            "tutor_id": "Tutor ID",
            "name": "Name to display on your tutor profile",
            "courses": "Courses or subjects you plan to teach",
            "bio": "Tutor bio",
            "hourly_rate": "Hourly rate ($)",
            "experience_years": "Years of tutoring experience",
            "languages": "Languages you can tutor in",
            "availability": "Availability",
            "additional_info": "Anything else?",
        }