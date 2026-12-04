"""
URL configuration for marketplace project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import include, path
from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("marketplace/", views.marketplace_list, name="marketplace_list"),
    path("marketplace/new/", views.create_request, name="create_request"),
    path("tutor/profile/", views.tutor_profile, name="tutor_profile"),
    path("tutor/profile/edit/", views.edit_tutor_profile, name="edit_tutor_profile",),
    path("tutors/<int:pk>/", views.tutor_public_profile, name="tutor_public_profile"),
    path("marketplace/<int:pk>/application/", views.create_application, name="create_application",),
    path("", include("core.urls")),
]
