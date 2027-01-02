from django.contrib import admin
from django.contrib.auth.views import LogoutView
from django.urls import path

from core import espaces, iot, stats, views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.accueil, name="accueil"),
    path("inscription/", views.inscription, name="inscription"),
    path("connexion/", views.connexion, name="connexion"),
    path("deconnexion/", LogoutView.as_view(next_page="accueil"), name="deconnexion"),
    path("supervision/", iot.supervision, name="supervision"),
    path("api/mesures/<int:batiment_id>/", iot.recevoir),
    path("alertes/", espaces.alertes, name="alertes"),
    path("historique/", espaces.historique, name="historique"),
    path("statistiques/", stats.statistiques, name="statistiques"),
    path("export/mesures/", stats.export, {"quoi": "mesures"}),
    path("export/<str:quoi>/", stats.export, name="export"),
    path("tableau-de-bord/", espaces.tableau, name="tableau"),
    path("espace/<str:nom>/", espaces.espace, name="espace"),
    path("espace/<str:nom>/<int:pk>/", espaces.espace, name="modifier"),
    path("espace/<str:nom>/<int:pk>/supprimer/", espaces.supprimer, name="supprimer"),
]
