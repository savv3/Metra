from django.urls import path

from . import views

app_name = "metra_noticeboard"

urlpatterns = [
    path("", views.post_list, name="post_list"),
    path("new/", views.post_create, name="post_create"),
    path("email/", views.subscription, name="subscription"),
    path("<int:pk>/", views.post_detail, name="post_detail"),
    path("<int:pk>/edit/", views.post_edit, name="post_edit"),
    path("<int:pk>/delete/", views.post_delete, name="post_delete"),
    path("<int:pk>/pin/", views.post_pin, name="post_pin"),
    path("<int:pk>/replies/<int:reply_pk>/edit/", views.reply_edit, name="reply_edit"),
    path("<int:pk>/replies/<int:reply_pk>/delete/", views.reply_delete, name="reply_delete"),
]
