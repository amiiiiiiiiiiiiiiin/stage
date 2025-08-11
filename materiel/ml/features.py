from datetime import date, timedelta
from django.db.models import Count
from ..models import Materiel

try:
    from ..models import Panne  # si tu as le modèle Panne
except Exception:
    Panne = None


def _safe_div(a, b):
    return a / b if b else 0.0


def compute_features_for_qs(qs=None):
    """
    Retourne une liste de dicts: [{"materiel_id":..., "age_jours":..., "nb_pannes_6m":..., ...}, ...]
    """
    if qs is None:
        qs = Materiel.objects.all().select_related("site")
    today = date.today()
    six_months = today - timedelta(days=182)
    twelve_months = today - timedelta(days=365)

    # Pré-agrégations pannes (si modèle Panne dispo)
    pannes_6m = {}
    pannes_12m = {}
    if Panne:
        # Détecte le champ date disponible sur Panne
        date_field = None
        if hasattr(Panne, "date_panne"):
            date_field = "date_panne"
        elif hasattr(Panne, "date_signalement"):
            date_field = "date_signalement"

        if date_field:
            filt_6m = {f"{date_field}__gte": six_months}
            filt_12m = {f"{date_field}__gte": twelve_months}
            for row in (
                Panne.objects.filter(**filt_6m).values("materiel_id").annotate(n=Count("id"))
            ):
                pannes_6m[row["materiel_id"]] = row["n"]
            for row in (
                Panne.objects.filter(**filt_12m).values("materiel_id").annotate(n=Count("id"))
            ):
                pannes_12m[row["materiel_id"]] = row["n"]

    data = []
    for m in qs:
        age_jours = (today - m.date_acquisition).days if m.date_acquisition else 0
        etat_flag = 1 if (m.etat or "").lower() in {"moyen", "mauvais", "défectueux", "defectueux"} else 0
        nb6 = pannes_6m.get(m.id, 0)
        nb12 = pannes_12m.get(m.id, 0)
        site_id = m.site_id or 0  # simple encodage

        data.append({
            "materiel_id": m.id,
            "age_jours": age_jours,
            "nb_pannes_6m": nb6,
            "nb_pannes_12m": nb12,
            "etat_flag": etat_flag,
            "site_id": site_id,
            # quelques one-hots simples pour type (tu peux enrichir plus tard)
            "is_pc": 1 if (m.type or "").lower() in {"pc", "ordinateur", "laptop"} else 0,
            "is_imprimante": 1 if (m.type or "").lower() in {"imprimante", "printer"} else 0,
        })
    return data