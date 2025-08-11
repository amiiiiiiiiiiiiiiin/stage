from django.core.management.base import BaseCommand
from django.conf import settings
from materiel.ml.features import compute_features_for_qs
from materiel.models import Materiel
import os
import joblib
import numpy as np
from datetime import date, timedelta

MODEL_PATH = os.path.join(settings.BASE_DIR, "ml_models", "failure_model.joblib")


class Command(BaseCommand):
    help = "Prédit le risque de panne pour chaque matériel et met à jour la BD."

    def handle(self, *args, **options):
        if not os.path.exists(MODEL_PATH):
            self.stdout.write(self.style.ERROR("Modèle introuvable. Lance d'abord: python manage.py train_failure_model"))
            return

        payload = joblib.load(MODEL_PATH)
        model = payload["model"]
        feature_order = payload["feature_order"]

        feats = compute_features_for_qs()
        if not feats:
            self.stdout.write(self.style.WARNING("Aucun matériel à prédire."))
            return

        # Construire X dans le même ordre de features:
        X = []
        ids = []
        for d in feats:
            X.append([float(d[name]) for name in feature_order])
            ids.append(d["materiel_id"])

        X = np.array(X, dtype=float)
        # Probabilité de classe positive (panne)
        if hasattr(model, "predict_proba"):
            probs = model.predict_proba(X)[:, 1]
        else:
            # fallback avec fonction sigmoïde numpy
            preds = model.decision_function(X)
            probs = 1.0 / (1.0 + np.exp(-preds))

        updated = 0
        today = date.today()
        for materiel_id, p in zip(ids, probs):
            try:
                m = Materiel.objects.get(id=materiel_id)
            except Materiel.DoesNotExist:
                continue
            m.risque_panne = float(p)
            # simple règle: si >0.7 -> maintenance dans 30j, sinon N/A
            m.date_prochaine_maintenance = (today + timedelta(days=30)) if p > 0.7 else None
            m.save(update_fields=["risque_panne", "date_prochaine_maintenance"])
            updated += 1

        self.stdout.write(self.style.SUCCESS(f"Risque mis à jour pour {updated} matériel(s)."))