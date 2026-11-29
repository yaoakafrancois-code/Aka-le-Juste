from django.urls import path

from . import views

app_name = "messagerie"

urlpatterns = [
    path("", views.MessageListe.as_view(), name="liste"),
    path("envoyer/", views.envoyer_maintenant, name="envoyer"),
    path("annonce/", views.annonce, name="annonce"),
    path("<int:pk>/renvoyer/", views.renvoyer, name="renvoyer"),
]
