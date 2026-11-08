from django import forms
from core.forms import TutoringRequestForm
from core.models import Application


class ApplicationForm(forms.ModelForm):
    # Choose which request fields appear on the form.
    class Meta:
        model = Application
        fields = ["comment"]

        # Add simple hints to help students fill out the form.
        widgets = {
            "comment": forms.TextInput(attrs={
                "placeholder": "example: I have experience tutoring for that class."
            }),
        }