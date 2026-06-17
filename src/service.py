"""
Service BentoML : prédiction de la consommation d'énergie (SiteEnergyUse kBtu)
à partir d'informations "citoyen-friendly".

Lancement (dans le dossier contenant ce fichier) :
    bentoml serve service:SeattleEnergyService --reload

Swagger UI :
    http://localhost:3000

Notes importantes :
- Le modèle doit avoir été sauvegardé dans BentoML auparavant (depuis le notebook),
  via save_to_bentoml.save_reduced_energy_model(...)
- Le service charge le modèle "latest" par défaut (modifiable via variable d'environnement MODEL_TAG).
"""
import os
from typing import Any, Dict

import bentoml
import numpy as np
import pandas as pd

from schemas import BuildingRequest, PredictionResponse
from features import build_reduced_features_from_raw, impute_like_training


def _get_env(name: str, default: str) -> str:
    v = os.getenv(name)
    return v if v and v.strip() else default


MODEL_TAG = _get_env("MODEL_TAG", "seattle_energy_rf_reduced:latest")


@bentoml.service(
    resources={"cpu": "2"},
    traffic={"timeout": 10},
)
class SeattleEnergyService:
    """
    Service BentoML.

    On charge :
    - le modèle sklearn
    - les custom_objects (préprocesseur + infos nécessaires)
    """

    def __init__(self) -> None:
        # Charger la "référence" BentoML (contient custom_objects)
        self.bento_model = bentoml.models.get(MODEL_TAG)
        self.custom: Dict[str, Any] = self.bento_model.custom_objects

        # Charger le modèle sklearn
        self.model = bentoml.sklearn.load_model(self.bento_model)

        # Récupérer objets annexes
        self.preprocessor = self.custom["preprocessor"]
        self.reduced_feature_cols = list(self.custom["reduced_feature_cols"])
        self.num_medians = self.custom["num_medians"]
        self.age_bin_edges = list(self.custom["age_bin_edges"])
        self.report_year = int(self.custom["report_year"])

        # Catégorielles du modèle réduit
        self.categorical_features = [c for c in self.reduced_feature_cols if c in ["PrimaryPropertyType", "building_age_bin"]]
        self.numeric_features = [c for c in self.reduced_feature_cols if c not in self.categorical_features]

        # Catégories connues (utile pour mapper les valeurs inconnues vers "Unknown" si possible)
        try:
            ohe = self.preprocessor.named_transformers_["cat"]
            cats = list(ohe.categories_)
            cat_cols = self.categorical_features
            self.known_categories = {col: set(cat_list) for col, cat_list in zip(cat_cols, cats)}
        except Exception:
            self.known_categories = {}

    def _normalize_categoricals(self, X_one: pd.DataFrame) -> pd.DataFrame:
        """
        Normalise les catégories :
        - NaN -> "Unknown"
        - valeur non vue -> "Unknown" si "Unknown" existe dans les catégories connues
        """
        X = X_one.copy()
        for col in self.categorical_features:
            X[col] = X[col].astype("string").fillna("Unknown")
            if col in self.known_categories and "Unknown" in self.known_categories[col]:
                X[col] = X[col].apply(lambda v: v if v in self.known_categories[col] else "Unknown")
        return X

    @bentoml.api
    def predict(self, params: BuildingRequest) -> PredictionResponse:
        """
        Endpoint POST /predict

        Entrée : BuildingRequest (Pydantic)
        Sortie : PredictionResponse
        """
        raw: Dict[str, Any] = params.model_dump()

        # 1) Construire les 10 features attendues par le modèle réduit
        X_one = build_reduced_features_from_raw(
            raw,
            report_year=self.report_year,
            age_bin_edges=self.age_bin_edges,
            reduced_feature_cols=self.reduced_feature_cols,
        )

        # 2) Normaliser catégorielles (Unknown / unseen)
        X_one = self._normalize_categoricals(X_one)

        # 3) Imputer comme en entraînement
        X_one_imputed = impute_like_training(
            X_one,
            numeric_features=self.numeric_features,
            categorical_features=self.categorical_features,
            num_medians=self.num_medians,
        )

        # 4) Transformer puis prédire
        X_vec = self.preprocessor.transform(X_one_imputed)
        pred = float(self.model.predict(X_vec)[0])

        # 5) Sécuriser (pas de NaN)
        if np.isnan(pred) or np.isinf(pred):
            raise ValueError("La prédiction retournée est invalide (NaN/Inf).")

        return PredictionResponse(prediction_site_energy_kbtu=pred)
