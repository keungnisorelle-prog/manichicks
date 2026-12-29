"""Les espaces de l'application : une seule logique pour toutes les pages."""
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.forms import DateInput, modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .models import Article, Bande, Batiment, Boutique, Livraison, Mouvement, Vente

# adresse : (titre, modèle, colonnes affichées)
ESPACES = {
    "batiments": ("Bâtiments", Batiment, ["nom", "capacite"]),
    "bandes": ("Bandes", Bande, ["nom", "batiment", "arrivee", "effectif", "morts", "vivants"]),
    "articles": ("Stocks", Article, ["nom", "quantite", "unite", "seuil"]),
    "mouvements": ("Mouvements de stock", Mouvement, ["date", "article", "sens", "nombre"]),
    "boutiques": ("Boutiques", Boutique, ["nom", "ville"]),
    "livraisons": ("Livraisons", Livraison, ["date", "boutique", "nombre"]),
    "ventes": ("Ventes", Vente, ["date", "boutique", "client", "nombre", "montant"]),
}


def somme(requete, champ):
    return requete.aggregate(s=Sum(champ))["s"] or 0


def verifier(form, objet):
    """Règles métier : on ne sort ou ne vend jamais plus que ce qu'on a."""
    d = form.cleaned_data
    if isinstance(objet, Mouvement) and d["sens"] == "S":
        dispo = d["article"].quantite
        if objet.pk:
            ancien = Mouvement.objects.get(pk=objet.pk)
            if ancien.article == d["article"]:
                dispo += ancien.nombre if ancien.sens == "S" else -ancien.nombre
        if d["nombre"] > dispo:
            form.add_error("nombre", f"Stock insuffisant : {dispo} disponible(s).")
    if isinstance(objet, Vente):
        b = d["boutique"]
        dispo = somme(b.livraison_set, "nombre") - somme(b.vente_set.exclude(pk=objet.pk), "nombre")
        if d["nombre"] > dispo:
            form.add_error("nombre", f"Cette boutique n’a que {dispo} poulet(s).")
    if isinstance(objet, Bande) and d["morts"] > d["effectif"]:
        form.add_error("morts", "Plus de morts que de poussins reçus.")


@login_required(login_url="connexion")
def espace(request, nom, pk=None):
    if nom not in ESPACES:
        raise Http404
    titre, modele, colonnes = ESPACES[nom]
    miens = modele.objects.filter(proprietaire=request.user)
    objet = get_object_or_404(miens, pk=pk) if pk else modele(proprietaire=request.user)

    widgets = {c: DateInput(attrs={"type": "date"}, format="%Y-%m-%d") for c in ("date", "arrivee")}
    Formulaire = modelform_factory(modele, exclude=[], widgets=widgets)
    form = Formulaire(request.POST or None, instance=objet)
    for champ in form.fields.values():      # listes déroulantes : seulement mes données
        if hasattr(champ, "queryset"):
            champ.queryset = champ.queryset.filter(proprietaire=request.user)

    if form.is_valid():
        verifier(form, objet)
        if not form.errors:
            form.save()
            return redirect("espace", nom=nom)

    lignes = []
    for o in miens.order_by("-pk"):
        valeurs = [o.get_sens_display() if c == "sens" else getattr(o, c) for c in colonnes]
        lignes.append((o.pk, valeurs))
    entetes = [c.capitalize().replace("Capacite", "Capacité").replace("Quantite", "Quantité")
               .replace("Arrivee", "Arrivée").replace("Unite", "Unité").replace("Sens", "Type") for c in colonnes]
    return render(request, "core/espace.html", {
        "titre": titre, "nom": nom, "form": form, "entetes": entetes, "lignes": lignes, "edition": pk})


@login_required(login_url="connexion")
def supprimer(request, nom, pk):
    if request.method == "POST" and nom in ESPACES:
        get_object_or_404(ESPACES[nom][1], pk=pk, proprietaire=request.user).delete()
    return redirect("espace", nom=nom)


@login_required(login_url="connexion")
def tableau(request):
    u = {"proprietaire": request.user}
    ventes = Vente.objects.filter(**u)
    alertes = [a for a in Article.objects.filter(**u) if a.quantite <= a.seuil]
    chiffres = [
        ("Bâtiments", Batiment.objects.filter(**u).count()),
        ("Poulets vivants", sum(b.vivants for b in Bande.objects.filter(**u))),
        ("Poulets vendus", somme(ventes, "nombre")),
        ("Recettes (FCFA)", somme(ventes, "montant")),
    ]
    return render(request, "core/tableau.html", {
        "chiffres": chiffres, "alertes": alertes, "ventes": ventes.order_by("-pk")[:5]})
