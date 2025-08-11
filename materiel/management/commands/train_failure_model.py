from django.core.management.base import BaseCommand
from django.conf import settings
from materiel.ml.features import compute_features_for_qs
import os
import joblib
import numpy as np

# scikit-learn
from sklearn.linear_model import LogisticRegression

MODEL_DIR = os.path.join(settings.BASE_DIR, "ml_models")
MODEL_PATH = os.path.join(MODEL_DIR, "failure_model.joblib")


class Command(BaseCommand):
    help = "Entraîne le modèle de risque de panne (baseline)."

    def handle(self, *args, **options):
        os.makedirs(MODEL_DIR, exist_ok=True)

        # --- Construire X, y ---
        # Hypothèse: on crée des labels 'a eu une panne dans 90j' à partir de l'historique
        # Si tu as le modèle Panne, tu peux construire y précisément.
        # Ici, baseline: on approxime y avec nb_pannes_6m>0 (à améliorer!)
        feats = compute_features_for_qs()
        if not feats:
            self.stdout.write(self.style.WARNING("Aucun matériel – rien à entraîner."))
            return

        X = []
        y = []
        for d in feats:
            X.append([
                d["age_jours"],
                d["nb_pannes_6m"],
                d["nb_pannes_12m"],
                d["etat_flag"],
                d["site_id"],
                d["is_pc"],
                d["is_imprimante"],
            ])
            # Label proxy: a eu une panne dans les 6 derniers mois ?
            y.append(1 if d["nb_pannes_6m"] > 0 else 0)

        X = np.array(X, dtype=float)
        y = np.array(y, dtype=int)

        # Normalisation simple possible plus tard (StandardScaler). Ici, basique:
        if len(set(y)) < 2:
            # tous les labels identiques -> impossible d'entraîner un classifieur
            self.stdout.write(self.style.WARNING("Labels non variés (tous identiques). Entraînement sauté."))
            return

        model = LogisticRegression(max_iter=200)
        model.fit(X, y)

        joblib.dump({
            "model": model,
            "feature_order": [
                "age_jours",
                "nb_pannes_6m",
                "nb_pannes_12m",
                "etat_flag",
                "site_id",
                "is_pc",
                "is_imprimante",
            ],
        }, MODEL_PATH)

        self.stdout.write(self.style.SUCCESS(f"Modèle entraîné et sauvegardé → {MODEL_PATH}"))