from django.db import models
from django.core.validators import RegexValidator

from django.contrib.auth.models import User
class Personnel(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)


class PanneAdmin(models.Model):
    list_display = ('materiel', 'signalé_par', 'statut', 'date_signalement')
    search_fields = ('materiel__nom', 'signalé_par__user__username', 'description')
    list_filter = ('statut', 'date_signalement')

class Materiel(models.Model):
    numero_serie = models.CharField(max_length=100, unique=True)
    type = models.CharField(max_length=50)
    modele = models.CharField(max_length=100)
    etat = models.CharField(max_length=50)
    date_acquisition = models.DateField()
    site = models.ForeignKey('Site', on_delete=models.SET_NULL, null=True, blank=True)
    # Pièces jointes
    facture_achat = models.FileField(upload_to='factures/', null=True, blank=True, help_text="Facture d'achat (PDF ou image)")
    fiche_technique = models.FileField(upload_to='fiches_techniques/', null=True, blank=True, help_text="Fiche technique (PDF)")
    manuel_utilisation = models.FileField(upload_to='manuels/', null=True, blank=True, help_text="Manuel d'utilisation (PDF, optionnel)")
    photo = models.ImageField(upload_to='photos_materiel/', null=True, blank=True, help_text="Photo du matériel (JPG, PNG)")
    garantie = models.FileField(upload_to='garanties/', null=True, blank=True, help_text="Garantie ou contrat de maintenance (PDF)")

    # prédiction
    risque_panne = models.FloatField(null=True, blank=True)
    date_prochaine_maintenance = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.type} - {self.numero_serie}"


class Site(models.Model):
    nom = models.CharField(max_length=100)
    adresse = models.TextField()

    def __str__(self):
        return self.nom

class Personnel(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    matricule = models.CharField(max_length=20, unique=True)


    ROLE_CHOICES = [
        ('admin', 'Administrateur'),
        ('technicien', 'Technicien'),
        ('employe', 'Employé'),
    ]
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    poste = models.CharField(max_length=100)
    site = models.ForeignKey(Site, on_delete=models.SET_NULL, null=True)

    cin = models.CharField(max_length=20, null=True, blank=True)
    direction = models.CharField(max_length=100, null=True, blank=True)
    service = models.CharField(max_length=100, null=True, blank=True)
    responsabilite = models.CharField(max_length=100, null=True, blank=True)
    telephone = models.CharField(
        max_length=15,
        validators=[RegexValidator(r'^\+?\d{9,15}$')],
        null=True,
        blank=True
    )
    photo = models.ImageField(upload_to='photos/', null=True, blank=True)

    def __str__(self):
        return f"{self.user.last_name} {self.user.first_name} ({self.role})"
    
class Affectation(models.Model): 
    materiel = models.ForeignKey(Materiel, on_delete=models.CASCADE)
    personnel = models.ForeignKey(Personnel, on_delete=models.CASCADE)
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)
    statut = models.CharField(max_length=20, default="active")

    def __str__(self):
        return f"{self.materiel} → {self.personnel}"

class Panne(models.Model):
    materiel = models.ForeignKey(Materiel, on_delete=models.CASCADE)
    signalé_par = models.ForeignKey(Personnel, on_delete=models.CASCADE)
    date_signalement = models.DateField(auto_now_add=True)
    description = models.TextField()
    statut = models.CharField(
    max_length=20,
    choices=[('en_attente', 'En attente'), ('resolue', 'Résolue')],
    default='en_attente'
)
    resolu_par = models.ForeignKey('Personnel', on_delete=models.SET_NULL, null=True, blank=True, related_name='pannes_resolues')
    def __str__(self):
        return f"Panne {self.materiel} - {self.statut}"


class Alerte(models.Model):
    TYPE_CHOICES = [
        ('garantie', 'Fin de garantie'),
        ('inactivité', 'Inactivité'),
        ('panne', 'Panne signalée')
    ]

    materiel = models.ForeignKey(Materiel, on_delete=models.CASCADE)
    type_alerte = models.CharField(max_length=50, choices=TYPE_CHOICES)
    message = models.TextField()
    date_creation = models.DateField(auto_now_add=True)
    priorité = models.CharField(max_length=10, choices=[('haute', 'Haute'), ('moyenne', 'Moyenne'), ('basse', 'Basse')], default='moyenne')
    statut = models.BooleanField(default=True)  # active ou non
    générée_par = models.ForeignKey(Personnel, on_delete=models.SET_NULL, null=True, blank=True)

    def __str__(self):
        return f"Alerte {self.type_alerte} - {self.materiel}"
    

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    lu = models.BooleanField(default=False)

    def __str__(self):
        return f"Notification for {self.user.username} - {'Lu' if self.lu else 'Non lu'}"
    
    

class DemandeMateriel(models.Model):
    demande_par = models.ForeignKey(Personnel, on_delete=models.SET_NULL, null=True)
    type_materiel = models.CharField(max_length=100)
    justification = models.TextField()
    statut = models.CharField(
        max_length=20,
        choices=[
            ('en_attente', 'En attente'),
            ('acceptee', 'Acceptée'),
            ('refusee', 'Refusée')
        ],
        default='en_attente'
    )
    date_demande = models.DateTimeField(auto_now_add=True)
