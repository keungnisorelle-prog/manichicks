from django.contrib.auth.models import User
from django.db import models
from django.db.models import Sum
from django.utils import timezone


class Base(models.Model):
    # Chaque ligne appartient à un compte : personne ne voit les données des autres
    proprietaire = models.ForeignKey(User, on_delete=models.CASCADE, editable=False)

    class Meta:
        abstract = True

    def __str__(self):
        return self.nom


class Batiment(Base):
    nom = models.CharField(max_length=60)
    capacite = models.PositiveIntegerField("Capacité (poulets)")


class Bande(Base):
    nom = models.CharField(max_length=60)
    batiment = models.ForeignKey(Batiment, on_delete=models.CASCADE, verbose_name="Bâtiment")
    arrivee = models.DateField("Date d’arrivée", default=timezone.localdate)
    effectif = models.PositiveIntegerField("Poussins reçus")
    morts = models.PositiveIntegerField("Morts", default=0)

    @property
    def vivants(self):
        return max(self.effectif - self.morts, 0)


class Article(Base):
    nom = models.CharField("Article", max_length=60)
    unite = models.CharField("Unité (kg, doses, sacs)", max_length=20)
    seuil = models.PositiveIntegerField("Seuil d’alerte")

    @property
    def quantite(self):   # calculée à partir des mouvements
        def total(sens):
            return self.mouvement_set.filter(sens=sens).aggregate(s=Sum("nombre"))["s"] or 0
        return total("E") - total("S")


class Mouvement(Base):
    article = models.ForeignKey(Article, on_delete=models.CASCADE)
    sens = models.CharField("Type", max_length=1, choices=[("E", "Entrée (achat)"), ("S", "Sortie")])
    nombre = models.PositiveIntegerField("Quantité")
    date = models.DateField(default=timezone.localdate)


class Boutique(Base):
    nom = models.CharField(max_length=60)
    ville = models.CharField(max_length=60)


class Livraison(Base):
    boutique = models.ForeignKey(Boutique, on_delete=models.CASCADE)
    nombre = models.PositiveIntegerField("Poulets envoyés")
    date = models.DateField(default=timezone.localdate)


class Vente(Base):
    boutique = models.ForeignKey(Boutique, on_delete=models.CASCADE)
    client = models.CharField(max_length=60)
    nombre = models.PositiveIntegerField("Poulets vendus")
    montant = models.PositiveIntegerField("Montant (FCFA)")
    date = models.DateField(default=timezone.localdate)


class Mesure(models.Model):
    batiment = models.ForeignKey(Batiment, on_delete=models.CASCADE)
    temperature = models.FloatField()
    humidite = models.FloatField()
    gaz = models.PositiveIntegerField()
    date = models.DateTimeField(default=timezone.now)


class Soin(Base):
    bande = models.ForeignKey(Bande, on_delete=models.CASCADE)
    type = models.CharField(max_length=20, choices=[(x, x) for x in ("Vaccination", "Traitement", "Visite")])
    produit = models.CharField("Produit ou observation", max_length=100)
    date = models.DateField(default=timezone.localdate)


class Equipement(Base):
    nom = models.CharField(max_length=60)
    batiment = models.ForeignKey(Batiment, on_delete=models.CASCADE, verbose_name="Bâtiment")
    etat = models.CharField("État", max_length=20, choices=[(x, x) for x in ("En marche", "En maintenance", "Hors ligne")])


class Partenaire(Base):
    nom = models.CharField(max_length=60)
    role = models.CharField("Rôle", max_length=20, choices=[(x, x) for x in ("Client", "Fournisseur", "Vétérinaire")])
    telephone = models.CharField("Téléphone", max_length=30)


class Depense(Base):
    libelle = models.CharField("Libellé", max_length=100)
    montant = models.PositiveIntegerField("Montant (FCFA)")
    date = models.DateField(default=timezone.localdate)

    def __str__(self):
        return self.libelle
