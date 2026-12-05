from django.urls import path, include
from django.views.generic import RedirectView
from .views import (
    login_view,
    logout_view,
    signup_view,
    accept_tutor_application,
    application_messages,
    delete_tutoring_request,
    student_home,
    tutoring_request_detail,
    tutor_application_create,
    tutor_application_status,
)

urlpatterns = [
    path('', RedirectView.as_view(pattern_name='login', permanent=False), name='home'),
    path('login/', login_view, name='login'),
    path('signup/', signup_view, name='signup'),
    path('logout/', logout_view, name='logout'),
    path('student/', student_home, name='student_home'),
    path('student/requests/<int:pk>/', tutoring_request_detail, name='tutoring_request_detail'),
    path('student/requests/<int:pk>/delete/', delete_tutoring_request, name='delete_tutoring_request'),
    path('student/requests/<int:pk>/applications/<int:application_pk>/accept/', accept_tutor_application, name='accept_tutor_application'),
    path('applications/<int:pk>/messages/', application_messages, name='application_messages'),
    path('tutor/application/', tutor_application_create, name='tutor_application_create'),
    path('tutor/application/status/', tutor_application_status, name='tutor_application_status'),
]