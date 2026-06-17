"""
Fonctions de reconstruction de features "API-friendly" (modèle réduit Top 10).

Ce module ne contient PAS de logique BentoML : uniquement du feature engineering
réutilisable dans un service (service.py) ou dans des tests.

Variables/objets attendus côté service :
- report_year (int)
- age_bin_edges (list[float]) : bornes utilisées pour construire building_age_bin
- num_medians (pandas.Series ou dict) : médianes d'imputation pour les numériques
- reduced_feature_cols (list[str]) : ordre exact des colonnes attendues par le préprocesseur
"""
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd


def compute_use_type_count(text_value: Optional[str]) -> float:
    """
    Compte le nombre d'usages distincts à partir d'une chaîne utilisateur.

    Exemples:
      - "Office, Retail" -> 2
      - "Office" -> 1
      - None / "" -> NaN (sera imputé côté service)
    """
    if text_value is None or (isinstance(text_value, float) and np.isnan(text_value)):
        return np.nan

    s = str(text_value).strip()
    if s == "" or s.lower() == "nan":
        return np.nan

    # Tolérer différents séparateurs
    parts = [p.strip() for p in s.replace(";", ",").split(",")]
    parts = [p for p in parts if p != ""]

    return float(len(set(parts))) if len(parts) > 0 else np.nan


def compute_building_age_bin(
    year_built: Optional[int],
    report_year: int,
    age_bin_edges: List[float],
) -> str | float:
    """
    Reconstruit building_age_bin à partir de YearBuilt en utilisant les mêmes bornes
    que celles apprises en entraînement.

    Retour:
      - str du type "(20.0, 42.0]" si calculable
      - NaN sinon
    """
    if year_built is None or (isinstance(year_built, float) and np.isnan(year_built)):
        return np.nan

    yb = pd.to_numeric(year_built, errors="coerce")
    if pd.isna(yb):
        return np.nan

    age = report_year - yb
    # Âge négatif = incohérent
    if pd.isna(age) or age < 0:
        return np.nan

    # pd.cut renvoie un Interval ; str(Interval) donne un libellé cohérent avec l'entraînement
    interval = pd.cut(
        [age],
        bins=age_bin_edges,
        right=True,
        include_lowest=False,
    )[0]

    if pd.isna(interval):
        return np.nan

    return str(interval)


def build_reduced_features_from_raw(
    raw: Dict[str, Any],
    *,
    report_year: int,
    age_bin_edges: List[float],
    reduced_feature_cols: List[str],
) -> pd.DataFrame:
    """
    Construit un DataFrame 1 ligne avec EXACTEMENT les colonnes reduced_feature_cols,
    à partir d'entrées brutes "citoyen".

    Champs attendus dans raw (clés):
      - PrimaryPropertyType (str)
      - NumberofFloors (int/float)
      - NumberofBuildings (int/float)
      - YearBuilt (int)
      - PropertyGFABuilding (float)
      - PropertyGFATotal (float)
      - LargestPropertyUseTypeGFA (float)
      - SecondLargestPropertyUseTypeGFA (float, optionnel)
      - ThirdLargestPropertyUseTypeGFA (float, optionnel)
      - ListOfAllPropertyUseTypes (str, optionnel)

    Les ratios/logs/bins sont calculés ici.
    """
    # Extraction
    primary_type = raw.get("PrimaryPropertyType", None)
    floors = raw.get("NumberofFloors", None)
    buildings = raw.get("NumberofBuildings", None)
    year_built = raw.get("YearBuilt", None)

    gfa_building = raw.get("PropertyGFABuilding", None)
    gfa_total = raw.get("PropertyGFATotal", None)
    largest_gfa = raw.get("LargestPropertyUseTypeGFA", None)

    second_gfa = raw.get("SecondLargestPropertyUseTypeGFA", None)
    third_gfa = raw.get("ThirdLargestPropertyUseTypeGFA", None)

    uses_text = raw.get("ListOfAllPropertyUseTypes", None)

    # Conversions numériques robustes
    floors = pd.to_numeric(floors, errors="coerce")
    buildings = pd.to_numeric(buildings, errors="coerce")
    gfa_building = pd.to_numeric(gfa_building, errors="coerce")
    gfa_total = pd.to_numeric(gfa_total, errors="coerce")
    largest_gfa = pd.to_numeric(largest_gfa, errors="coerce")
    second_gfa = pd.to_numeric(second_gfa, errors="coerce")
    third_gfa = pd.to_numeric(third_gfa, errors="coerce")

    # Calculs
    # log1p : accepte 0, refuse valeurs négatives -> NaN
    log_building_gfa = (
        np.log1p(gfa_building)
        if (gfa_building is not None and not pd.isna(gfa_building) and gfa_building >= 0)
        else np.nan
    )

    building_share = (
        (gfa_building / gfa_total)
        if (not pd.isna(gfa_building) and not pd.isna(gfa_total) and gfa_total != 0)
        else np.nan
    )

    largest_use_share = (
        (largest_gfa / gfa_building)
        if (not pd.isna(largest_gfa) and not pd.isna(gfa_building) and gfa_building != 0)
        else np.nan
    )

    use_type_count = compute_use_type_count(uses_text)

    building_age_bin = compute_building_age_bin(
        year_built=year_built,
        report_year=report_year,
        age_bin_edges=age_bin_edges,
    )

    row = {
        "log_building_gfa": log_building_gfa,
        "NumberofFloors": floors,
        "NumberofBuildings": buildings,
        "ThirdLargestPropertyUseTypeGFA": third_gfa,
        "largest_use_share": largest_use_share,
        "building_share": building_share,
        "SecondLargestPropertyUseTypeGFA": second_gfa,
        "use_type_count": use_type_count,
        "PrimaryPropertyType": primary_type if primary_type is not None else "Unknown",
        "building_age_bin": building_age_bin,
    }

    df_one = pd.DataFrame([row])

    # Garantir ordre et présence EXACTS
    # (si une colonne manque par erreur, on la crée à NaN pour éviter un crash silencieux)
    for col in reduced_feature_cols:
        if col not in df_one.columns:
            df_one[col] = np.nan

    df_one = df_one[reduced_feature_cols]
    return df_one


def impute_like_training(
    X_one: pd.DataFrame,
    *,
    numeric_features: List[str],
    categorical_features: List[str],
    num_medians: Any,
) -> pd.DataFrame:
    """
    Imputation minimale cohérente avec l'entraînement :
    - Numériques -> médiane d'entraînement
    - Catégorielles -> "Unknown"

    num_medians peut être:
    - pandas.Series indexée par nom de feature
    - dict {feature: median}
    """
    X_num = X_one[numeric_features].copy()

    if hasattr(num_medians, "to_dict"):
        medians_dict = num_medians.to_dict()
    else:
        medians_dict = dict(num_medians)

    X_num = X_num.fillna(medians_dict)

    X_cat = X_one[categorical_features].copy()
    for col in categorical_features:
        X_cat[col] = X_cat[col].astype("string").fillna("Unknown")

    X_out = pd.concat([X_num, X_cat], axis=1)

    # Reproduire l'ordre original de X_one
    X_out = X_out[X_one.columns.tolist()]
    return X_out
