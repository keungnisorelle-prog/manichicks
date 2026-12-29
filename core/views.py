from django.contrib.auth import login
from django.shortcuts import redirect, render

from .forms import ConnexionForm, InscriptionForm


def accueil(request):
    return render(request, "core/accueil.html")


def inscription(request):
    form = InscriptionForm(request.POST or None)
    if form.is_valid():
        login(request, form.creer())
        return redirect("tableau")
    return render(request, "core/compte.html", {"form": form, "creation": True})


def connexion(request):
    form = ConnexionForm(request.POST or None)
    if form.is_valid():
        login(request, form.utilisateur)
        return redirect("tableau")
    return render(request, "core/compte.html", {"form": form, "creation": False})


