"""
Sauvegarde du modèle réduit + objets nécessaires dans BentoML depuis le notebook.

Usage recommandé dans le notebook (après entraînement du modèle réduit) :

    from save_to_bentoml import save_reduced_energy_model

    tag = save_reduced_energy_model(
        model=rf_reduced_final,
        preprocessor=column_transformer_reduced,
        reduced_feature_cols=reduced_feature_cols,
        num_medians=num_medians,
        age_bin_edges=age_bin_edges,
        report_year=report_year,
        model_name="seattle_energy_rf_reduced",
    )
    print("Modèle sauvegardé :", tag)

Ensuite on peux servir
    bentoml serve service:SeattleEnergyService --reload
"""

from __future__ import annotations

from typing import Any, List

import bentoml


def save_reduced_energy_model(
    *,
    model: Any,
    preprocessor: Any,
    reduced_feature_cols: List[str],
    num_medians: Any,
    age_bin_edges: List[float],
    report_year: int,
    model_name: str = "seattle_energy_rf_reduced",
) -> str:
    """
    Sauvegarde un modèle scikit-learn dans BentoML + ses objets de préprocessing.

    On stocke tout ce dont le service a besoin dans custom_objects.
    BentoML sérialise ces objets avec cloudpickle.
    """
    bento_model = bentoml.sklearn.save_model(
        model_name,
        model,
        custom_objects={
            "preprocessor": preprocessor,
            "reduced_feature_cols": reduced_feature_cols,
            "num_medians": num_medians,
            "age_bin_edges": age_bin_edges,
            "report_year": report_year,
        },
        labels={"project": "seattle-energy", "variant": "reduced-top10"},
        metadata={"target": "SiteEnergyUse(kBtu)"},
    )

    return str(bento_model.tag)
