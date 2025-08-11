from django.contrib import admin
from .models import Materiel, Site, Personnel, Affectation, Panne, Alerte

admin.site.register(Materiel)
admin.site.register(Site)
admin.site.register(Personnel)
admin.site.register(Affectation)
admin.site.register(Panne)
admin.site.register(Alerte)



