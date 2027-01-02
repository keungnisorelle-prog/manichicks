"""Statistiques et rapports."""
import csv

from django.contrib.auth.decorators import login_required
from django.db.models import Avg
from django.http import HttpResponse
from django.shortcuts import render

from .models import Boutique, Depense, Mesure, Vente
from .espaces import somme


def barres(paires):
    """Ajoute à chaque valeur la longueur de sa barre, en pourcentage."""
    maxi = max([v for _, v in paires], default=0) or 1
    return [(nom, v, round(100 * v / maxi)) for nom, v in paires]


@login_required(login_url="connexion")
def statistiques(request):
    u = {"proprietaire": request.user}
    moyennes = Mesure.objects.filter(batiment__proprietaire=request.user).aggregate(
        t=Avg("temperature"), h=Avg("humidite"), g=Avg("gaz"))
    ventes = Vente.objects.filter(**u)
    graphiques = [
        ("Poulets vendus par boutique",
         barres([(b.nom, somme(ventes.filter(boutique=b), "nombre")) for b in Boutique.objects.filter(**u)])),
        ("Recettes et dépenses (FCFA)",
         barres([("Recettes", somme(ventes, "montant")),
                 ("Dépenses", somme(Depense.objects.filter(**u), "montant"))])),
    ]
    return render(request, "core/statistiques.html", {"graphiques": graphiques, "moyennes": moyennes})


@login_required(login_url="connexion")
def export(request, quoi):
    """Télécharge les ventes ou les mesures au format CSV (ouvrable avec un tableur)."""
    reponse = HttpResponse(content_type="text/csv; charset=utf-8")
    reponse["Content-Disposition"] = f'attachment; filename="{quoi}.csv"'
    reponse.write("\ufeff")
    ecrire = csv.writer(reponse, delimiter=";").writerow
    # un texte commençant par = + - @ serait exécuté comme une formule par le tableur
    sur = lambda t: "'" + t if str(t).startswith(("=", "+", "-", "@")) else t
    if quoi == "ventes":
        ecrire(["Date", "Boutique", "Client", "Poulets", "Montant FCFA"])
        for v in Vente.objects.filter(proprietaire=request.user):
            ecrire([v.date, sur(v.boutique.nom), sur(v.client), v.nombre, v.montant])
    else:
        ecrire(["Date", "Bâtiment", "Température", "Humidité", "Gaz"])
        for m in Mesure.objects.filter(batiment__proprietaire=request.user):
            ecrire([m.date.isoformat(), sur(m.batiment.nom), m.temperature, m.humidite, m.gaz])
    return reponse
