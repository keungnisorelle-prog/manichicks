"""Les espaces de l'application : une seule logique pour toutes les pages."""
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta
from django.forms import DateInput, modelform_factory
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render

from .models import (Article, Bande, Batiment, Boutique, Depense, Equipement, Livraison,
                     Mesure, Mouvement, Partenaire, Soin, Vente)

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


# sous-titre et rubrique affichés comme sur les maquettes
TEXTES = {
    "batiments": ("Exploitation", "Gérez vos bâtiments d’élevage."),
    "bandes": ("Exploitation", "Gérez les bandes et suivez leur évolution."),
    "articles": ("Gestion commerciale", "Gérez vos stocks et approvisionnements."),
    "mouvements": ("Gestion commerciale", "Enregistrez les entrées et les sorties."),
    "boutiques": ("Gestion commerciale", "Gérez vos points de vente."),
    "livraisons": ("Gestion commerciale", "Suivez les envois vers les boutiques."),
    "ventes": ("Gestion commerciale", "Suivez vos ventes et vos recettes."),
}


def etat(article):
    q = article.quantite
    if q <= article.seuil / 2:
        return ("Critique", "rouge")
    if q <= article.seuil:
        return ("Faible", "orange")
    return ("Suffisant", "vert")


def cartes(u, nom):
    """Les 3 ou 4 chiffres clés en haut de chaque page : (titre, valeur, icône, couleur)."""
    f = {"proprietaire": u}
    bandes = list(Bande.objects.filter(**f))
    articles = list(Article.objects.filter(**f))
    ventes = Vente.objects.filter(**f)
    if nom == "depenses":
        recettes, depenses = somme(ventes, "montant"), somme(Depense.objects.filter(**f), "montant")
        return [("Recettes (FCFA)", recettes, "panier", "vert"), ("Dépenses (FCFA)", depenses, "boite", "jaune"),
                ("Solde (FCFA)", recettes - depenses, "piles", "bleu" if recettes >= depenses else "rouge")]
    if nom == "soins":
        return [("Soins enregistrés", Soin.objects.filter(**f).count(), "piles", "vert")]
    if nom == "equipements":
        tous = Equipement.objects.filter(**f)
        return [("Équipements", tous.count(), "boite", "vert"),
                ("En panne ou maintenance", tous.exclude(etat="En marche").count(), "alerte", "jaune")]
    if nom == "partenaires":
        return [(r + "s", Partenaire.objects.filter(role=r, **f).count(), "maison", "vert")
                for r in ("Client", "Fournisseur", "Vétérinaire")]
    if nom in ("batiments", "bandes"):
        recus = sum(b.effectif for b in bandes)
        taux = round(100 * sum(b.morts for b in bandes) / recus, 1) if recus else 0
        return [("Bâtiments", Batiment.objects.filter(**f).count(), "maison", "vert"),
                ("Bandes", len(bandes), "piles", "jaune"),
                ("Effectif actuel", sum(b.vivants for b in bandes), "poule", "bleu"),
                ("Mortalité", f"{taux} %", "alerte", "rouge")]
    if nom in ("articles", "mouvements"):
        return [("Articles suivis", len(articles), "boite", "vert"),
                ("Stocks suffisants", sum(etat(a)[1] == "vert" for a in articles), "piles", "bleu"),
                ("À surveiller", sum(etat(a)[1] != "vert" for a in articles), "alerte", "jaune")]
    return [("Boutiques", Boutique.objects.filter(**f).count(), "maison", "vert"),
            ("Poulets livrés", somme(Livraison.objects.filter(**f), "nombre"), "boite", "bleu"),
            ("Poulets vendus", somme(ventes, "nombre"), "panier", "jaune"),
            ("Recettes (FCFA)", somme(ventes, "montant"), "piles", "vert")]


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
        lignes.append((o.pk, valeurs, etat(o) if nom == "articles" else None))
    entetes = [c.capitalize().replace("Capacite", "Capacité").replace("Quantite", "Quantité")
               .replace("Arrivee", "Arrivée").replace("Unite", "Unité").replace("Sens", "Type") for c in colonnes]
    entetes = [{"Libelle": "Libellé", "Telephone": "Téléphone", "Role": "Rôle", "Etat": "État"}.get(e, e) for e in entetes]
    return render(request, "core/espace.html", {
        "titre": titre, "nom": nom, "rubrique": TEXTES[nom][0], "sous_titre": TEXTES[nom][1],
        "cartes": cartes(request.user, nom), "ouvert": bool(pk or form.errors), "form": form, "entetes": entetes, "lignes": lignes, "edition": pk})


@login_required(login_url="connexion")
def supprimer(request, nom, pk):
    if request.method == "POST" and nom in ESPACES:
        get_object_or_404(ESPACES[nom][1], pk=pk, proprietaire=request.user).delete()
    return redirect("espace", nom=nom)


@login_required(login_url="connexion")
def tableau(request):
    u = {"proprietaire": request.user}
    ventes = Vente.objects.filter(**u)
    articles = list(Article.objects.filter(**u))
    bandes = list(Bande.objects.filter(**u))
    alertes = [a for a in articles if etat(a)[1] != "vert"]
    niveau = f"{round(100 * (len(articles) - len(alertes)) / len(articles))} %" if articles else "0 %"
    jours = [timezone.localdate() - timedelta(days=n) for n in range(6, -1, -1)]
    totaux = [somme(ventes.filter(date=j), "nombre") for j in jours]
    maxi = max(totaux) or 1
    barres = [(["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"][j.weekday()], t, 100 * t // maxi)
              for j, t in zip(jours, totaux)]
    return render(request, "core/tableau.html", {
        "cartes": [("Effectif actuel", sum(b.vivants for b in bandes), "poule", "vert"),
                   ("Bandes actives", sum(b.vivants > 0 for b in bandes), "piles", "jaune"),
                   ("Stocks disponibles", niveau, "boite", "bleu")],
        "barres": barres, "total": sum(totaux), "alertes": alertes, "nb_alertes": len(alertes)})


ESPACES.update({
    "soins": ("Suivi sanitaire", Soin, ["date", "bande", "type", "produit"]),
    "equipements": ("Équipements", Equipement, ["nom", "batiment", "etat"]),
    "partenaires": ("Clients et fournisseurs", Partenaire, ["nom", "role", "telephone"]),
    "depenses": ("Finances et bilans", Depense, ["date", "libelle", "montant"]),
})
TEXTES.update({
    "soins": ("Exploitation", "Vaccinations, traitements et visites."),
    "equipements": ("Surveillance connectée", "Vos équipements et leur état."),
    "partenaires": ("Gestion commerciale", "Vos clients, fournisseurs et vétérinaires."),
    "depenses": ("Pilotage", "Vos dépenses, comparées à vos recettes."),
})


@login_required(login_url="connexion")
def alertes(request):
    u = {"proprietaire": request.user}
    liste = [("Stock", f"{a.nom} : {a.quantite} {a.unite} (seuil {a.seuil})", etat(a)[1])
             for a in Article.objects.filter(**u) if etat(a)[1] != "vert"]
    for b in Batiment.objects.filter(**u):
        derniers = list(b.mesure_set.order_by("-date", "-pk")[:3])
        if len(derniers) == 3 and all(m.temperature > 35 for m in derniers):
            liste.append(("Température", f"{b.nom} : {derniers[0].temperature} °C", "rouge"))
    liste += [("Équipement", f"{e.nom} ({e.batiment}) : {e.etat}", "orange")
              for e in Equipement.objects.filter(**u).exclude(etat="En marche")]
    return render(request, "core/alertes.html", {"alertes": liste})


@login_required(login_url="connexion")
def historique(request):
    mesures = Mesure.objects.filter(batiment__proprietaire=request.user).select_related("batiment")
    return render(request, "core/historique.html", {"mesures": mesures.order_by("-date", "-pk")[:200]})
