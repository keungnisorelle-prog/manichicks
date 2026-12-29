from django import forms
from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.models import User


class InscriptionForm(forms.Form):
    nom = forms.CharField(label="Nom", max_length=150)
    email = forms.EmailField(label="Adresse e-mail", max_length=150)
    mot_de_passe = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].lower()
        if User.objects.filter(username=email).exists():
            raise forms.ValidationError("Un compte existe déjà avec cette adresse.")
        return email

    def clean_mot_de_passe(self):
        mot = self.cleaned_data["mot_de_passe"]
        password_validation.validate_password(mot)   # refuse les mots trop faibles
        return mot

    def creer(self):
        d = self.cleaned_data
        # create_user enregistre le mot de passe haché, jamais en clair
        return User.objects.create_user(username=d["email"], email=d["email"],
                                        password=d["mot_de_passe"], first_name=d["nom"])


class ConnexionForm(forms.Form):
    nom = forms.CharField(label="Nom", max_length=150)
    email = forms.EmailField(label="Adresse e-mail")
    mot_de_passe = forms.CharField(label="Mot de passe", widget=forms.PasswordInput)

    def clean(self):
        d = super().clean()
        self.utilisateur = authenticate(username=d.get("email", "").lower(),
                                        password=d.get("mot_de_passe"))
        nom = d.get("nom", "").strip().lower()
        if not self.utilisateur or self.utilisateur.first_name.lower() != nom:
            raise forms.ValidationError("Nom, e-mail ou mot de passe incorrect.")
        return d
