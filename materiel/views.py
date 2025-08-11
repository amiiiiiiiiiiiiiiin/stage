from .forms import SiteForm, UserPersonnelForm , MaterielForm, AffectationForm, DemandeMaterielForm
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from .models import Materiel, Site, Personnel, Affectation, Panne, Alerte, Notification, DemandeMateriel
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.models import User
import random
import string
from django.core.mail import send_mail
from django.contrib.auth.hashers import make_password
from django.utils.crypto import get_random_string
from django.db import models
from django.http import JsonResponse
from django.db.models import Q
from django.utils import timezone
from django.views.decorators.http import require_POST
from django.contrib.auth import logout
from django.db.models import Count
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from io import BytesIO
import base64


@login_required
def redirect_apres_login(request):
    personnel = Personnel.objects.get(user=request.user)
    if personnel.role == 'admin':
        return redirect('admin_dashboard')
    else:
        return redirect('employe_dashboard')



def logout_view(request):
    logout(request)
    return redirect('login')  # Redirige vers la page de connexion


@login_required
def ajouter_site(request):
    try:
        if request.user.personnel.role != 'admin':
            return HttpResponseForbidden("Accès réservé à l'administrateur.")
    except Personnel.DoesNotExist:
        return HttpResponseForbidden("Profil personnel manquant.")

    if request.method == 'POST':
        form = SiteForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Site ajouté avec succès.")
            return redirect('admin_dashboard')
    else:
        form = SiteForm()

    return render(request, 'dashboard/dashboard_ad/site/ajouter_site.html', {'form': form})
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import authenticate, login

def custom_login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)

            try:
                personnel = user.personnel
                if personnel.role == 'admin':
                    return redirect('admin_dashboard')
                elif personnel.role == 'technicien':
                    return redirect('technicien_dashboard')
                elif personnel.role == 'employe':
                    return redirect('employe_dashboard')
            except Personnel.DoesNotExist:
                return HttpResponseForbidden("Profil personnel manquant.")
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})


@login_required
def admin_dashboard(request):
    try:
        personnel = Personnel.objects.get(user=request.user)
        if personnel.role != 'admin':
            return HttpResponseForbidden("Accès refusé.")
    except Personnel.DoesNotExist:
        return HttpResponseForbidden("Profil personnel manquant.")

    notifications = Notification.objects.all().order_by('-created_at')[:10]

    context = {
        'personnel': personnel,  # ✅ pour affichage dans navbar ou autre
        'nb_sites': Site.objects.count(),
        'nb_personnels': Personnel.objects.count(),
        'nb_materiels': Materiel.objects.count(),
        'nb_affectations': Affectation.objects.count(),
        'nb_alertes': Alerte.objects.count(),
        'nb_pannes': Panne.objects.count(),
        'alertes': Alerte.objects.order_by('-date_creation')[:5],
        'nb_demandes_en_attente': DemandeMateriel.objects.filter(statut='en_attente').count(),
        'notifications': notifications,
    }

    return render(request, 'dashboard/dashboard_ad/admin_dashboard.html', context)

@login_required
def technicien_dashboard(request):
    try:
        personnel = Personnel.objects.get(user=request.user)
    except Personnel.DoesNotExist:
        return HttpResponseForbidden("Profil technicien manquant.")

    if personnel.role != 'technicien':
        return HttpResponseForbidden("Accès réservé aux techniciens.")

    # Pannes en attente pour le site du technicien
    pannes = Panne.objects.filter(
        materiel__site=personnel.site,
        statut='en_attente'
    ).order_by('-date_signalement')

    # Historique des pannes résolues par ce technicien
    historique = Panne.objects.filter(
        resolu_par=personnel,
        statut='résolue'
    ).order_by('-date_signalement')

    return render(request, 'dashboard/dashboard_tech/technicien_dashboard.html', {
        'personnel': personnel,
        'pannes': pannes,
        'historique': historique,  # ✅ Tu avais oublié cette ligne
    })



@login_required
def employe_dashboard(request):
    try:
        personnel = Personnel.objects.get(user=request.user)
    except Personnel.DoesNotExist:
        return HttpResponseForbidden("Profil personnel manquant.")

    affectations = (
        Affectation.objects
        .filter(personnel=personnel)
        .select_related('materiel')
        .order_by('-date_debut')
    )

    notifications_non_lues = Notification.objects.filter(user=request.user, lu=False)
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')


    return render(request, 'dashboard/dashboard_emp/employe_dashboard.html', {
        'personnel': personnel,
        'affectations': affectations,
        'notifications': notifications,
        'notifications_non_lues': notifications_non_lues.count()
 
    })

@require_POST
@login_required
def marquer_notifications_lues(request):
    Notification.objects.filter(user=request.user, lu=False).update(lu=True)
    return JsonResponse({'status': 'ok'})
def generate_password(length=10):
    chars = string.ascii_letters + string.digits
    return ''.join(random.choices(chars, k=length))


@login_required
def ajouter_utilisateur(request):
    if request.user.personnel.role != 'admin':
        return HttpResponseForbidden("Accès refusé")

    mot_de_passe_genere = None
    form = UserPersonnelForm()

    if request.method == 'POST':
        form = UserPersonnelForm(request.POST, request.FILES)
        if form.is_valid():
            user, password = form.save()  # Utilise la méthode save() du form
            # ✅ Envoi d’email avec les identifiants
            send_mail(
                subject="Bienvenue sur la plateforme",
                message=(
                    f"Bonjour {user.first_name} {user.last_name},\n\n"
                    f"Votre compte a été créé.\n"
                    f"Votre login est : {user.username}\n"
                    f"Votre mot de passe est : {password}\n\n"
                    f"Merci de changer votre mot de passe après connexion."
                ),
                from_email=None,  # ou settings.DEFAULT_FROM_EMAIL
                recipient_list=[user.email],
                fail_silently=False
            )
            messages.success(request, f"Utilisateur ajouté avec succès. Mot de passe : {password}")
            return redirect('liste_utilisateurs')
        else:
            print("❌ Form non valide :", form.errors)

    return render(request, 'dashboard/dashboard_ad/utilisateur/ajouter_utilisateur.html', {
        'form': form,
        'mot_de_passe_genere': mot_de_passe_genere
    })

@login_required
def ajouter_materiel(request):
    if request.method == 'POST':
        form = MaterielForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Matériel ajouté avec succès.")
            return redirect('admin_dashboard')  # ou autre nom de vue
    else:
        form = MaterielForm()
    
    return render(request, 'dashboard/dashboard_ad/materiel/ajouter_materiel.html', {'form': form})




@login_required
def ajouter_affectation(request):
    sites = Site.objects.all()
    materiels_disponibles = Materiel.objects.none()
    personnels_site = Personnel.objects.none()
    selected_site = None

    if request.method == 'POST':
        form = AffectationForm(request.POST)
        site_id = request.POST.get('site')
        
        if site_id:
            try:
                selected_site = Site.objects.get(id=site_id)
            except Site.DoesNotExist:
                selected_site = None

        if selected_site:
            materiels_disponibles = Materiel.objects.filter(site=selected_site).exclude(
                id__in=Affectation.objects.filter(
                    Q(date_fin__isnull=True) | Q(date_fin__gt=timezone.now().date())
                ).values_list('materiel_id', flat=True)
            )
            personnels_site = Personnel.objects.filter(site=selected_site)

            form.fields['materiel'].queryset = materiels_disponibles
            form.fields['personnel'].queryset = personnels_site

        if form.is_valid():
            form.save()
            messages.success(request, "✅ Affectation enregistrée avec succès.")
            return redirect('liste_affectations')  # ou vers une autre page
        else:
            messages.error(request, "❌ Erreur lors de l’enregistrement.")
    else:
        form = AffectationForm()
        site_id = request.GET.get('site')
        if site_id:
            try:
                selected_site = Site.objects.get(id=site_id)
            except Site.DoesNotExist:
                selected_site = None

        if selected_site:
            materiels_disponibles = Materiel.objects.filter(site=selected_site).exclude(
                id__in=Affectation.objects.filter(
                    Q(date_fin__isnull=True) | Q(date_fin__gt=timezone.now().date())
                ).values_list('materiel_id', flat=True)
            )
            personnels_site = Personnel.objects.filter(site=selected_site)

            form.fields['materiel'].queryset = materiels_disponibles
            form.fields['personnel'].queryset = personnels_site

    return render(request, 'dashboard/dashboard_ad/affectation/ajouter_affectation_form.html', {
        'form': form,
        'sites': sites,
    })

@login_required
def liste_affectations(request):
    affectations = Affectation.objects.select_related('materiel', 'personnel', 'personnel__user', 'personnel__site').all()
    sites = Site.objects.all()

    search = request.GET.get('search', '').strip()
    site_id = request.GET.get('site', '').strip()
    statut = request.GET.get('statut', '').strip()

    if search:
        affectations = affectations.filter(
            models.Q(personnel__user__first_name__icontains=search) |
            models.Q(personnel__user__last_name__icontains=search) |
            models.Q(personnel__matricule__icontains=search) |
            models.Q(materiel__numero_serie__icontains=search)
        )
    if site_id:
        affectations = affectations.filter(personnel__site_id=site_id)
    if statut:
        affectations = affectations.filter(statut=statut)

    context = {
        'affectations': affectations,
        'sites': sites,
    }
    return render(request, 'dashboard/dashboard_ad/affectation/liste_affectations.html', context)

@login_required
def modifier_affectation(request, pk):
    affectation = get_object_or_404(Affectation, pk=pk)
    if request.method == 'POST':
        form = AffectationForm(request.POST, instance=affectation)
        if form.is_valid():
            form.save()
            messages.success(request, "Affectation modifiée.")
            return redirect('liste_affectations')
    else:
        form = AffectationForm(instance=affectation)
    return render(request, 'dashboard/dashboard_ad/affectation/modifier_affectation.html', {'form': form})

@login_required
def supprimer_affectation(request, pk):
    affectation = get_object_or_404(Affectation, pk=pk)
    if request.method == 'POST':
        affectation.delete()
        messages.success(request, "Affectation supprimée.")
        return redirect('liste_affectations')
    return render(request, 'dashboard/dashboard_ad/affectation/supprimer_affectation.html', {'affectation': affectation})





@login_required
def modifier_utilisateur(request, user_id):
    if request.user.personnel.role != 'admin':
        return HttpResponseForbidden("Accès refusé")

    utilisateur = get_object_or_404(User, id=user_id)
    personnel = get_object_or_404(Personnel, user=utilisateur)
    sites = Site.objects.all()

    if request.method == 'POST':
        utilisateur.username = request.POST['username']
        utilisateur.save()

        personnel.role = request.POST['role']
        personnel.poste = request.POST['poste']
        personnel.site_id = request.POST['site']
        personnel.save()

        messages.success(request, "Utilisateur modifié avec succès.")
        return redirect('liste_utilisateurs')  # ou une autre vue admin
    return render(request, 'dashboard/dashboard_ad/utilisateur/modifier_utilisateur.html', {
        'utilisateur': utilisateur,
        'personnel': personnel,
        'sites': sites
    })


@login_required
def supprimer_utilisateur(request, user_id):
    if request.user.personnel.role != 'admin':
        return HttpResponseForbidden("Accès refusé")

    utilisateur = get_object_or_404(User, id=user_id)

    if request.method == 'POST':
        utilisateur.delete()
        messages.success(request, "Utilisateur supprimé avec succès.")
        return redirect('liste_utilisateurs')

    return render(request, 'dashboard/dashboard_ad/utilisateur/confirmer_suppression.html', {
        'utilisateur': utilisateur
    })




@login_required
def liste_materiels(request):
    materiels = Materiel.objects.select_related('site').all()
    sites = Site.objects.all()
    search = request.GET.get('search', '').strip()
    site_id = request.GET.get('site', '').strip()
    etat = request.GET.get('etat', '').strip()

    if search:
        materiels = materiels.filter(
            models.Q(numero_serie__icontains=search) |
            models.Q(type__icontains=search) |
            models.Q(modele__icontains=search)
        )
    if site_id:
        materiels = materiels.filter(site_id=site_id)
    if etat:
        materiels = materiels.filter(etat=etat)
        
    context = {
        'materiels': materiels,
        'sites': sites,
        'etats': [('neuf', 'Neuf'), ('bon', 'Bon'), ('endommagé', 'Endommagé'), ('en panne', 'En panne')],
    }
    return render(request, 'dashboard/dashboard_ad/materiel/liste_materiels.html', context)


@login_required
def modifier_materiel(request, pk):
    materiel = get_object_or_404(Materiel, pk=pk)
    if request.method == 'POST':
        form = MaterielForm(request.POST, request.FILES, instance=materiel)
        if form.is_valid():
            form.save()
            messages.success(request, "Matériel modifié avec succès.")
            return redirect('liste_materiels')
    else:
        form = MaterielForm(instance=materiel)
    return render(request, 'dashboard/dashboard_ad/materiel/modifier_materiel.html', {'form': form})

@login_required
def supprimer_materiel(request, pk):
    materiel = get_object_or_404(Materiel, pk=pk)
    if request.method == 'POST':
        materiel.delete()
        messages.success(request, "Matériel supprimé.")
        return redirect('liste_materiels')
    return render(request, 'dashboard/dashboard_ad/materiel/supprimer_materiel.html', {'materiel': materiel})



@login_required
def liste_sites(request):
    sites = Site.objects.all()
    search = request.GET.get('search', '').strip()
    if search:
        sites = sites.filter(
            models.Q(nom__icontains=search) |
            models.Q(adresse__icontains=search)
        )
    return render(request, 'dashboard/dashboard_ad/site/liste_sites.html', {'sites': sites})

@login_required
def modifier_site(request, site_id):
    site = get_object_or_404(Site, id=site_id)
    if request.method == 'POST':
        form = SiteForm(request.POST, instance=site)
        if form.is_valid():
            form.save()
            return redirect('liste_sites')
    else:
        form = SiteForm(instance=site)
    return render(request, 'dashboard/dashboard_ad/site/modifier_site.html', {'form': form})


@login_required
def supprimer_site(request, site_id):
    site = get_object_or_404(Site, id=site_id)
    site.delete()
    return redirect('liste_sites')


@login_required
def site_detail(request, pk):
    site = get_object_or_404(Site, pk=pk)
    personnels = Personnel.objects.filter(site=site)
    materiels = Materiel.objects.filter(site=site)
    return render(request, 'dashboard/dashboard_ad/site/site_detail.html', {
        'site': site,
        'personnels': personnels,
        'materiels': materiels
    })
@login_required
def personnel_detail(request, pk):
    personnel = get_object_or_404(Personnel, pk=pk)
    affectations = Affectation.objects.filter(personnel=personnel)
    return render(request, 'dashboard/dashboard_ad/utilisateur/personnel_detail.html', {
        'personnel': personnel,
        'affectations': affectations
    })

@login_required
def renvoyer_mot_de_passe(request, user_id):
    if request.user.personnel.role != 'admin':
        return HttpResponseForbidden("Accès refusé")

    user = get_object_or_404(User, id=user_id)
    personnel = get_object_or_404(Personnel, user=user)
    nouveau_mdp = get_random_string(10)
    user.set_password(nouveau_mdp)
    user.save()

    # Envoi de l'email
    send_mail(
        subject="Renvoi de mot de passe - Plateforme Amendis",
        message=(
            f"Bonjour {user.first_name} {user.last_name},\n\n"
            f"Votre mot de passe a été réinitialisé.\n"
            f"Votre login est : {user.username}\n"
            f"Votre nouveau mot de passe est : {nouveau_mdp}\n\n"
            f"Merci de changer votre mot de passe après connexion."
        ),
        from_email=None,  # ou settings.DEFAULT_FROM_EMAIL
        recipient_list=[user.email],
        fail_silently=False
    )
    messages.success(request, f"Le mot de passe a été réinitialisé et envoyé à {user.email}. Nouveau mot de passe : {nouveau_mdp}")
    return redirect('personnel_detail', pk=personnel.pk)

def personnel_par_site(request, site_id):
    personnel = Personnel.objects.filter(site_id=site_id)
    data = [{'id': p.id, 'nom': f"{p.user.first_name} {p.user.last_name} ({p.role})"} for p in personnel]
    return JsonResponse(data, safe=False)

def materiel_disponible_par_site(request, site_id):
    materiels = Materiel.objects.filter(site_id=site_id).exclude(
        id__in=Affectation.objects.filter(
            Q(date_fin__isnull=True) | Q(date_fin__gt=timezone.now().date())
        ).values_list('materiel_id', flat=True)
    )
    data = [{'id': m.id, 'nom': f"{m.type} - {m.numero_serie}"} for m in materiels]
    return JsonResponse(data, safe=False)

@login_required
def materiel_detail(request, pk):
    materiel = get_object_or_404(Materiel, pk=pk)
    affectations = Affectation.objects.filter(materiel=materiel).select_related('personnel').order_by('-date_debut')
    return render(request, 'dashboard/dashboard_ad/materiel/materiel_detail.html', {
        'materiel': materiel,
        'affectations': affectations
    })

@login_required
def declarer_panne(request):
    personnel = get_object_or_404(Personnel, user=request.user)
    if request.method == 'POST':
        materiel_id = request.POST.get('materiel')
        description = request.POST.get('description')
        materiel = get_object_or_404(Materiel, id=materiel_id)

        # Création de la panne
        panne = Panne.objects.create(
            materiel=materiel,
            signalé_par=personnel,
            description=description,
            statut='en_attente',
        )

        # Notification à l'employé
        Notification.objects.create(
            user=personnel.user,
            message=f"Votre déclaration de panne pour le matériel {materiel} a été enregistrée et est en attente de traitement."
        )

        # Récupérer tous les techniciens du site concerné
        techniciens = Personnel.objects.filter(role='technicien', site=materiel.site)

        for tech in techniciens:
            # Notification interne
            Notification.objects.create(
                user=tech.user,
                message=f"Nouvelle panne signalée pour le matériel {materiel} ({materiel.numero_serie}) sur votre site."
            )

            # ✅ Notification par e-mail
            send_mail(
                subject='Nouvelle panne à traiter',
                message=(
                    f"Bonjour {tech.user.first_name},\n\n"
                    f"Une nouvelle panne a été déclarée par {personnel.user.get_full_name()} pour le matériel "
                    f"{materiel} ({materiel.numero_serie}) sur le site {materiel.site}.\n\n"
                    f"Veuillez la consulter depuis votre tableau de bord.\n\nMerci."
                ),
                from_email='amineraissouni99@gmail.com',
                recipient_list=[tech.user.email],
                fail_silently=False
            )

        return redirect('employe_dashboard')
    else:
        return redirect('employe_dashboard')
    



@login_required
def lister_les_pannes(request):
    pannes = Panne.objects.select_related('resolu_par', 'materiel').order_by('-date_signalement')

    sites = Site.objects.all()
   

    search = request.GET.get('search')
    site_id = request.GET.get('site')
    statut = request.GET.get('statut')

    # 🔎 Recherche par nom, prénom, matricule, matériel, etc.
    if search:
        pannes = pannes.filter(
            Q(signalé_par__user__first_name__icontains=search) |
            Q(signalé_par__user__last_name__icontains=search) |
            Q(materiel__nom__icontains=search) |
            Q(materiel__numero_serie__icontains=search)
        )

    if site_id:
        pannes = pannes.filter(materiel__site_id=site_id)

    if statut:
        pannes = pannes.filter(statut=statut)

    # 👤 Règles d'accès par rôle
    try:
        personnel = Personnel.objects.get(user=request.user)
        if personnel.role == 'employe':
            pannes = pannes.filter(signalé_par=personnel)
        elif personnel.role == 'technicien':
            pannes = pannes.filter(materiel__site=personnel.site)
        
        # si admin → ne rien filtrer (voir tout)
    except Personnel.DoesNotExist:
        pannes = Panne.objects.none()  # aucun résultat si l'utilisateur n'a pas de profil personnel

    return render(request, 'dashboard/dashboard_ad/panne/lister_les_pannes.html', {
        'pannes': pannes,
        'sites': sites,
    })

@login_required
def changer_statut_panne(request, panne_id):
    panne = get_object_or_404(Panne, id=panne_id)

    try:
        personnel = Personnel.objects.get(user=request.user)
    except Personnel.DoesNotExist:
        messages.error(request, "Accès refusé.")
        return redirect('technicien_dashboard')

    if personnel.role != 'technicien' or panne.materiel.site != personnel.site:
        messages.error(request, "Vous n’avez pas les droits pour modifier cette panne.")
        return redirect('technicien_dashboard')

    panne.statut = 'résolue'
    panne.resolu_par = personnel
    panne.save()

    employe_user = panne.signalé_par.user

    # ✅ Création notification
    Notification.objects.create(
        user=employe_user,
        message=f"La panne du matériel {panne.materiel} a été résolue par un technicien.",
    )

    # ✅ Envoi d'e-mail à l'employé
    send_mail(
        subject='Panne résolue',
        message=f'Bonjour {employe_user.first_name},\n\nLa panne concernant le matériel {panne.materiel} a été résolue par notre équipe technique.\n\nMerci.',
        from_email='amineraissouni99@gmail.com',
        recipient_list=[employe_user.email],
        fail_silently=False
    )

    messages.success(request, "✅ La panne a été marquée comme résolue.")
    return redirect('technicien_dashboard')


@login_required
def liste_utilisateurs(request):
    utilisateurs = Personnel.objects.select_related('user', 'site').all()
    sites = Site.objects.all()  # Pour afficher la liste des sites dans le template

    search = request.GET.get('search', '').strip()
    role = request.GET.get('role', '').strip()
    site_id = request.GET.get('site', '').strip()  # Récupère l'ID du site sélectionné

    if search:
        utilisateurs = utilisateurs.filter(
            models.Q(user__first_name__icontains=search) |
            models.Q(user__last_name__icontains=search) |
            models.Q(matricule__icontains=search) |
            models.Q(user__email__icontains=search)
        )
    if role:
        utilisateurs = utilisateurs.filter(role=role)

    if site_id:
        utilisateurs = utilisateurs.filter(site__id=site_id)
        

    return render(request, 'dashboard/dashboard_ad/utilisateur/liste_utilisateurs.html', {
        'utilisateurs': utilisateurs,
        'sites': sites,
        'site_id': site_id,  # Pour garder la sélection dans le template
        'search': search,
        'role': role,
    })

@login_required
def faire_demande_materiel(request):
    if request.method == 'POST':
        form = DemandeMaterielForm(request.POST)
        if form.is_valid():
            demande = form.save(commit=False)
            demande.demande_par = request.user.personnel  # 🔁 Correction ici
            demande.save()
            Notification.objects.create(
                user=request.user,
                message="Votre demande de matériel a été envoyée et est en attente de traitement."
            )
            return redirect('employe_dashboard')
    else:
        form = DemandeMaterielForm()
    
    return render(request, 'dashboard/dashboard_emp/demande_materiel.html', {
        'form': form,
    })


@login_required
def traiter_demande(request, demande_id, decision):
    if not request.user.personnel.role == 'admin':
        return HttpResponseForbidden("Accès réservé à l'administrateur.")
    
    demande = get_object_or_404(DemandeMateriel, id=demande_id)
    
    if decision in ['acceptee', 'refusee']:
        demande.statut = decision
        demande.save()

        # Message personnalisé
        if decision == 'acceptee':
            msg = f"✅ Votre demande de matériel pour un {demande.type_materiel} a été acceptée."
        else:
            msg = f"❌ Votre demande de matériel pour un {demande.type_materiel} a été refusée."

        utilisateur = demande.demande_par.user  # 🔁 Correction ici

        # 🔔 Notification interne
        Notification.objects.create(
            user=utilisateur,
            message=msg
        )

        # 📧 Email
        send_mail(
            subject='📢 Réponse à votre demande de matériel',
            message=f"Bonjour {utilisateur.get_full_name()},\n\n{msg}\n\nMerci.",
            from_email='amineraissouni99@gmail.com',
            recipient_list=[utilisateur.email],
            fail_silently=False
        )

        messages.success(request, f"Demande {decision} avec succès.")

    return redirect('liste_demandes_materiel')


@login_required
def liste_demandes_materiel(request):
    if not request.user.personnel.role == 'admin':
        return HttpResponseForbidden("Accès réservé à l'administrateur.")

    statut = request.GET.get('statut', '')
    matricule = request.GET.get('matricule', '').strip()

    demandes = DemandeMateriel.objects.all().order_by('-date_demande')
    if statut:
        demandes = demandes.filter(statut=statut)
    if matricule:
        demandes = demandes.filter(demande_par__matricule__icontains=matricule)

    return render(request, 'dashboard/dashboard_ad/materiel/admin_demandes_materiel.html', {
        'demandes': demandes,
        'statut': statut,
        'matricule': matricule,
    })

@login_required
def supprimer_notification(request, notification_id):
    if not request.user.is_superuser and not (hasattr(request.user, 'personnel') and request.user.personnel.role == 'admin'):
        return HttpResponseForbidden("Accès refusé.")
    notification = get_object_or_404(Notification, id=notification_id)
    notification.delete()
    messages.success(request, "Notification supprimée avec succès.")
    return redirect('admin_dashboard')

@login_required
def statistiques_admin(request):
    if not request.user.personnel.role == 'admin':
        return HttpResponseForbidden("Accès réservé à l'administrateur.")
    # Récupérer les choix du formulaire
    type_stat = request.GET.get('type', 'materiel')
    critere = request.GET.get('critere', 'site')
    image_base64 = None
    titre = ''
    # Matériels par site ou utilisateur
    if type_stat == 'materiel' and critere == 'site':
        data = Materiel.objects.values('site__nom').annotate(count=Count('id'))
        labels = [d['site__nom'] or 'Autre' for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(6,6))
        plt.pie(counts, labels=labels, autopct='%1.1f%%')
        titre = "Répartition des matériels par site"
    elif type_stat == 'materiel' and critere == 'utilisateur':
        data = Materiel.objects.values('affectation__personnel__user__username').annotate(count=Count('id'))
        labels = [d['affectation__personnel__user__username'] or 'Non affecté' for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(8,6))
        plt.bar(labels, counts)
        plt.xticks(rotation=45, ha='right')
        titre = "Nombre de matériels par utilisateur"
    elif type_stat == 'utilisateur' and critere == 'site':
        data = Personnel.objects.values('site__nom').annotate(count=Count('id'))
        labels = [d['site__nom'] or 'Autre' for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(6,6))
        plt.pie(counts, labels=labels, autopct='%1.1f%%')
        titre = "Répartition des utilisateurs par site"
    elif type_stat == 'demande' and critere == 'statut':
        data = DemandeMateriel.objects.values('statut').annotate(count=Count('id'))
        labels = [d['statut'] for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(6,4))
        plt.bar(labels, counts, color=['#f39c12', '#27ae60', '#c0392b'])
        titre = "Nombre de demandes de matériel par statut"
    # Pannes par site, matériel ou utilisateur
    elif type_stat == 'panne' and critere == 'site':
        data = Panne.objects.values('materiel__site__nom').annotate(count=Count('id'))
        labels = [d['materiel__site__nom'] or 'Autre' for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(8,6))
        plt.bar(labels, counts)
        plt.xticks(rotation=45, ha='right')
        titre = "Nombre de pannes par site"
    elif type_stat == 'panne' and critere == 'materiel':
        data = Panne.objects.values('materiel__numero_serie').annotate(count=Count('id'))
        labels = [d['materiel__numero_serie'] or 'Inconnu' for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(10,6))
        plt.bar(labels, counts)
        plt.xticks(rotation=45, ha='right')
        titre = "Nombre de pannes par matériel"
    elif type_stat == 'panne' and critere == 'utilisateur':
        data = Panne.objects.values('signalé_par__user__username').annotate(count=Count('id'))
        labels = [d['signalé_par__user__username'] or 'Inconnu' for d in data]
        counts = [d['count'] for d in data]
        plt.figure(figsize=(8,6))
        plt.bar(labels, counts)
        plt.xticks(rotation=45, ha='right')
        titre = "Nombre de pannes par utilisateur"
    else:
        image_base64 = None
    if plt.get_fignums():
        buf = BytesIO()
        plt.title(titre)
        plt.tight_layout()
        plt.savefig(buf, format='png')
        plt.close()
        image_base64 = base64.b64encode(buf.getvalue()).decode('utf-8')
        buf.close()
    return render(request, 'dashboard/dashboard_ad/statistiques.html', {
        'image_base64': image_base64,
        'type_stat': type_stat,
        'critere': critere,
        'titre': titre,
    })
    
@login_required
def importer_utilisateur(request):
    return render(request, 'importer_utilisateur.html')
@login_required
def importer_materiel(request):
    return render(request, 'importer_materiel.html')