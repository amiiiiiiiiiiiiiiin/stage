from django import forms
from .models import Site, Materiel,Personnel,Affectation
from django.contrib.auth.models import User
from django.db.models import Q
from django.utils import timezone

from django import forms
from .models import DemandeMateriel

class DemandeMaterielForm(forms.ModelForm):
    class Meta:
        model = DemandeMateriel
        fields = ['type_materiel', 'justification']
        widgets = {
            'justification': forms.Textarea(attrs={'rows': 4}),
        }



class SiteForm(forms.ModelForm):
    class Meta:
        model = Site
        fields = ['nom', 'adresse']
        widgets = {
            'nom': forms.TextInput(attrs={'class': 'form-control'}),
            'adresse': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class UserPersonnelForm(forms.ModelForm):
    first_name = forms.CharField(label="Prénom")
    last_name = forms.CharField(label="Nom")
    matricule = forms.CharField(label="Matricule", max_length=20, required=True)
    email = forms.EmailField(label="Adresse email")
    role = forms.ChoiceField(choices=Personnel.ROLE_CHOICES)
    poste = forms.CharField()
    site = forms.ModelChoiceField(queryset=Site.objects.all())
    cin = forms.CharField(required=False)
    direction = forms.CharField(required=False)
    service = forms.CharField(required=False)
    responsabilite = forms.CharField(required=False)
    telephone = forms.CharField(required=False)
    photo = forms.ImageField(required=False)

    class Meta:
        model = User
        fields = ['email']  # ✅ On retire 'username' ici

    def clean_matricule(self):
        matricule = self.cleaned_data.get('matricule')
        if not matricule:
            raise forms.ValidationError("Le matricule est obligatoire.")
        if Personnel.objects.filter(matricule=matricule).exists():
            raise forms.ValidationError("Ce matricule existe déjà.")
        return matricule

    def save(self, commit=True):
        from django.utils.crypto import get_random_string
        password = get_random_string(10)  # 🔐 Génère un mot de passe sécurisé

        user = User(
            username=self.cleaned_data['matricule'],
            email=self.cleaned_data['email'],
            first_name=self.cleaned_data['first_name'],
            last_name=self.cleaned_data['last_name']
        )
        user.set_password(password)

        if commit:
            user.save()
            Personnel.objects.create(
                user=user,
                matricule=self.cleaned_data['matricule'],
                role=self.cleaned_data['role'],
                poste=self.cleaned_data['poste'],
                site=self.cleaned_data['site'],
                cin=self.cleaned_data['cin'],
                direction=self.cleaned_data['direction'],
                service=self.cleaned_data['service'],
                responsabilite=self.cleaned_data['responsabilite'],
                telephone=self.cleaned_data['telephone'],
                photo=self.cleaned_data.get('photo')
            )
        return user, password  # 👈 On retourne aussi le mot de passe



class MaterielForm(forms.ModelForm):
    class Meta:
        model = Materiel
        fields = [
            'numero_serie', 'type', 'modele', 'etat', 'date_acquisition', 'site',
            'facture_achat', 'fiche_technique', 'manuel_utilisation', 'photo', 'garantie'
        ]
        widgets = {
            'date_acquisition': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }


class AffectationForm(forms.ModelForm):
    class Meta:
        model = Affectation
        fields = ['materiel', 'personnel', 'date_debut', 'date_fin', 'statut']

    def clean_materiel(self):
        materiel = self.cleaned_data.get('materiel')
        if materiel:
            from .models import Affectation
            affectation_active = Affectation.objects.filter(
                materiel=materiel
            ).filter(
                Q(date_fin__isnull=True) | Q(date_fin__gt=timezone.now().date())
            )
            if self.instance.pk:
                affectation_active = affectation_active.exclude(pk=self.instance.pk)
            if affectation_active.exists():
                raise forms.ValidationError("Ce matériel est déjà affecté. Veuillez d'abord clôturer l'affectation existante avant d'en créer une nouvelle.")
        return materiel
class PersonnelForm(forms.ModelForm):
    class Meta:
        model = Personnel
        fields = ['role', 'poste', 'site', 'cin', 'direction', 'service', 'responsabilite']
