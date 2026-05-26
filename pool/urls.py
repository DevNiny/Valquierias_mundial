from django.urls import path

from . import views

urlpatterns = [
    path("", views.landing, name="landing"),
    path("registro/", views.register, name="register"),
    path("panel/", views.dashboard, name="dashboard"),
    path("ranking/", views.ranking, name="ranking"),
    path("ranking/en-vivo/", views.ranking_live_data, name="ranking_live_data"),
    path(
        "ranking/participante/<int:user_id>/",
        views.participant_predictions,
        name="participant_predictions",
    ),
    path("partidos/", views.match_list, name="matches"),
    path("partidos/<int:match_id>/pronostico/", views.predict_match, name="predict_match"),
    path("reglas/", views.rules, name="rules"),
    path("premios/", views.prizes, name="prizes"),
]
