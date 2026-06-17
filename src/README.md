# Seattle Energy API (BentoML) — modèle réduit Top 10

## Fichiers
- `service.py` : service BentoML + endpoint `/predict`
- `schemas.py` : validation Pydantic des entrées
- `features.py` : reconstruction des features (log/ratios/bins) + imputation
- `save_to_bentoml.py` : fonction à appeler **dans le notebook** pour sauvegarder le modèle et les objets nécessaires
- `test_request.py` : appel de test en local (urllib)

## 1) Sauvegarder le modèle depuis le notebook
Dans le notebook (après avoir entraîné `rf_reduced_final` et `column_transformer_reduced`) :

```python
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
print("Saved tag:", tag)
```

## 2) Lancer l'API
Dans un terminal, dans ce dossier :

```bash
bentoml serve service:SeattleEnergyService --reload
```

Swagger UI: http://localhost:3000

## 3) Tester
```bash
python test_request.py
```
