"""Module containing the languages app's URL configuration."""

from django.urls import path

from languages import views

app_name = "languages"

urlpatterns = [
    path("", views.choose, name="choose"),
    path("report/", views.report, name="report"),
]
