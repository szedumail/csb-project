from django.urls import path

from . import views

urlpatterns = [
    path("", views.index, name="index"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("note/new/", views.create_note, name="create_note"),
    path("note/<int:note_id>/", views.note_detail, name="note_detail"),
    path("search/", views.search, name="search"),
    path("security-log/", views.security_log_view, name="security_log"),
]
