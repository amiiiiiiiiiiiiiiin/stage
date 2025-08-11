from django.urls import path
from .views import (
    custom_login_view,
    admin_dashboard,
    technicien_dashboard,
    employe_dashboard,
    ajouter_site,
    ajouter_utilisateur,
    ajouter_materiel,
    ajouter_affectation,
    liste_affectations,
    liste_utilisateurs,
    liste_materiels,
    supprimer_utilisateur,
    modifier_utilisateur,
    modifier_materiel,
    supprimer_materiel,
    modifier_affectation,
    supprimer_affectation,
    liste_sites,
    modifier_site,
    supprimer_site,
    site_detail,
    personnel_detail,
    renvoyer_mot_de_passe,
    personnel_par_site,
    materiel_disponible_par_site,
    materiel_detail,
    declarer_panne,
    redirect_apres_login,
    lister_les_pannes,
    logout_view,
    changer_statut_panne,
    marquer_notifications_lues,
    faire_demande_materiel,
    traiter_demande,
    liste_demandes_materiel,
    supprimer_notification,
    statistiques_admin,
   importer_utilisateur,
   importer_materiel,


)
from django.contrib.auth import views as auth_views

urlpatterns = [
    path('login/', custom_login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('redirect/', redirect_apres_login, name='redirect_apres_login'),
    # Dashboards
    path('dashboard/admin/', admin_dashboard, name='admin_dashboard'),
    
    path('dashboard/employe/', employe_dashboard, name='employe_dashboard'),

    # Admin – gestion des sites
    path('dashboard/admin/ajouter-site/', ajouter_site, name='ajouter_site'),
    path('dashboard/admin/sites/', liste_sites, name='liste_sites'),
    path('dashboard/admin/sites/modifier/<int:site_id>/', modifier_site, name='modifier_site'),
    path('dashboard/admin/sites/supprimer/<int:site_id>/',supprimer_site, name='supprimer_site'),
    path('site/<int:pk>/', site_detail, name='site_detail'),


    path('dashboard/admin/ajouter-affectation/', ajouter_affectation, name='ajouter_affectation'),
    path('dashboard/admin/liste-affectations/', liste_affectations, name='liste_affectations'),
    path('dashboard/admin/affectation/modifier/<int:pk>/', modifier_affectation, name='modifier_affectation'),
    path('dashboard/admin/affectation/supprimer/<int:pk>/', supprimer_affectation, name='supprimer_affectation'),
    
    path('dashboard/admin/ajouter-utilisateur/', ajouter_utilisateur, name='ajouter_utilisateur'),
    path('dashboard/admin/utilisateurs/', liste_utilisateurs, name='liste_utilisateurs'),
    path('dashboard/admin/utilisateurs/modifier/<int:user_id>/', modifier_utilisateur, name='modifier_utilisateur'),
    path('dashboard/admin/utilisateurs/supprimer/<int:user_id>/', supprimer_utilisateur, name='supprimer_utilisateur'),
    path('dashboard/admin/utilisateur/renvoyer-mot-de-passe/<int:user_id>/', renvoyer_mot_de_passe, name='renvoyer_mot_de_passe'),
    path('personnel/<int:pk>/', personnel_detail, name='personnel_detail'),

    path('dashboard/admin/ajouter-materiel/', ajouter_materiel, name='ajouter_materiel'),
    path('dashboard/admin/materiels/', liste_materiels, name='liste_materiels'),
    path('dashboard/admin/materiel/modifier/<int:pk>/', modifier_materiel, name='modifier_materiel'),
    path('dashboard/admin/materiel/supprimer/<int:pk>/', supprimer_materiel, name='supprimer_materiel'),
    path('materiel/<int:pk>/detail/', materiel_detail, name='materiel_detail'),

    path('api/personnel-par-site/<int:site_id>/', personnel_par_site, name='personnel_par_site'),
    path('api/materiel-disponible-par-site/<int:site_id>/', materiel_disponible_par_site, name='materiel_disponible_par_site'),
    

    path('declarer-panne/', declarer_panne, name='declarer_panne'),
    path('dashboard/admin/lister-les-pannes/', lister_les_pannes, name='lister_les_pannes'),
    path('dashboard/technicien/changer-statut/<int:panne_id>/', changer_statut_panne, name='changer_statut_panne'),

path('dashboard/technicien/', technicien_dashboard, name='technicien_dashboard'),
path('dashboard/technicien/changer-statut/<int:panne_id>/', changer_statut_panne, name='changer_statut_panne'),
path('notifications/lues/', marquer_notifications_lues, name='marquer_notifications_lues'),

 path('demande-materiel/', faire_demande_materiel, name='faire_demande_materiel'), 

path('admin/demandes-materiel/', liste_demandes_materiel, name='liste_demandes_materiel'),
path('admin/traiter-demande/<int:demande_id>/<str:decision>/', traiter_demande, name='traiter_demande'),

path('admin/notifications/supprimer/<int:notification_id>/', supprimer_notification, name='supprimer_notification'),

path('admin/statistiques/', statistiques_admin, name='statistiques_admin'),

path('changer-mot-de-passe/', auth_views.PasswordChangeView.as_view(
        template_name='changer_mot_de_passe.html',
        success_url='/changer-mot-de-passe/done/'
    ), name='changer_mot_de_passe'),
    path('changer-mot-de-passe/done/', auth_views.PasswordChangeDoneView.as_view(
        template_name='changer_mot_de_passe_done.html'
    ), name='changer_mot_de_passe_done'),

path('importer-utilisateur/', importer_utilisateur, name='importer_utilisateur'),
path('importer-materiel/', importer_materiel, name='importer_materiel'),
]
