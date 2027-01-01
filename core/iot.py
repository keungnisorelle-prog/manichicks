"""Surveillance connectée : réception et affichage des mesures."""
import json

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render
from django.utils.crypto import constant_time_compare, salted_hmac
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import Batiment, Mesure


def cle_capteur(batiment_id):
    # Clé secrète propre à chaque bâtiment, calculée à partir de SECRET_KEY
    return salted_hmac("capteur", str(batiment_id)).hexdigest()[:32]


@csrf_exempt        # appelée par un capteur, pas par un formulaire
@require_POST
def recevoir(request, batiment_id):
    if not constant_time_compare(request.headers.get("X-Cle", ""), cle_capteur(batiment_id)):
        return JsonResponse({"erreur": "clé refusée"}, status=403)
    batiment = Batiment.objects.filter(pk=batiment_id).first()
    try:
        d = json.loads(request.body)
        t, h, g = float(d["temperature"]), float(d["humidite"]), int(d["gaz"])
        assert batiment and -40 <= t <= 80 and 0 <= h <= 100 and 0 <= g <= 4095
    except (ValueError, KeyError, TypeError, OverflowError, AssertionError):
        return JsonResponse({"erreur": "mesure invalide"}, status=400)
    Mesure.objects.create(batiment=batiment, temperature=t, humidite=h, gaz=g)
    return JsonResponse({"ok": True}, status=201)


@login_required(login_url="connexion")
def supervision(request):
    blocs = []
    for b in Batiment.objects.filter(proprietaire=request.user):
        mesures = list(b.mesure_set.order_by("-date", "-pk")[:10])
        alerte = len(mesures) >= 3 and all(m.temperature > 35 for m in mesures[:3])
        derniere = mesures[0] if mesures else None
        ventiler = derniere and (derniere.temperature > 30 or derniere.gaz > 2000)
        blocs.append({"batiment": b, "cle": cle_capteur(b.pk), "mesures": mesures,
                      "derniere": derniere, "alerte": alerte, "ventiler": ventiler})
    return render(request, "core/supervision.html", {"blocs": blocs})
