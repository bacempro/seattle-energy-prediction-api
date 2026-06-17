"""
Schémas Pydantic pour valider les entrées de l'API.

Objectif :
- empêcher l'envoi de valeurs incohérentes
- rester "citoyen-friendly" (on valide des champs bruts, pas les encodages)
"""
from typing import Optional

from enum import Enum

from pydantic import BaseModel, Field, field_validator, model_validator

class PrimaryPropertyTypeEnum(str, Enum):
    UNKNOWN = "Unknown"
    Distribution_Center = "Distribution Center"
    Hotel = "Hotel"
    K_12_School = "K-12 School"
    Laboratory = "Laboratory"
    Large_Office = "Large Office"
    Medical_Office = "Medical Office"
    Mixed_Use_Property = "Mixed Use Property"
    Other = "Other"
    Refrigerated_Warehouse = "Refrigerated Warehouse"
    Residence_Hall = "Residence Hall"
    Restaurant = "Restaurant"
    Retail_Store = "Retail Store"
    Self_Storage_Facility = "Self-Storage Facility"
    Senior_Care_Community = "Senior Care Community"
    Small_and_Mid_Sized_Office = "Small- and Mid-Sized Office"
    Supermarket_Grocery_Store = "Supermarket / Grocery Store"
    University = "University"
    Warehouse = "Warehouse"
    Worship_Facility = "Worship Facility"

class BuildingRequest(BaseModel):
    """
    Entrée brute de l'API.

    Notes:
    - Les champs optionnels peuvent être omis : ils seront imputés ensuite.
    """

    # Catégoriel
    PrimaryPropertyType: PrimaryPropertyTypeEnum = PrimaryPropertyTypeEnum.UNKNOWN

    # Structure
    NumberofFloors: Optional[int] = Field(
        default=None,
        description="Nombre d'étages (>= 0).",
        ge=0,
    )
    NumberofBuildings: Optional[int] = Field(
        default=None,
        description="Nombre de bâtiments (>= 0).",
        ge=0,
    )
    YearBuilt: Optional[int] = Field(
        default=None,
        description="Année de construction (ex: 1980).",
    )

    # Surfaces (GFA)
    PropertyGFABuilding: Optional[float] = Field(
        default=None,
        description="Surface bâtiment (GFA) en pieds carrés (>= 0).",
        ge=0,
    )
    PropertyGFATotal: Optional[float] = Field(
        default=None,
        description="Surface totale (GFA) en pieds carrés (> 0).",
        gt=0,
    )

    # Usages
    LargestPropertyUseTypeGFA: Optional[float] = Field(
        default=None,
        description="Surface du plus grand usage (GFA) (>= 0).",
        ge=0,
    )
    SecondLargestPropertyUseTypeGFA: Optional[float] = Field(
        default=None,
        description="Surface du 2e usage (GFA) (>= 0).",
        ge=0,
    )
    ThirdLargestPropertyUseTypeGFA: Optional[float] = Field(
        default=None,
        description="Surface du 3e usage (GFA) (>= 0).",
        ge=0,
    )
    ListOfAllPropertyUseTypes: Optional[str] = Field(
        default=None,
        description="Liste des usages séparés par virgule (ex: 'Office, Retail').",
    )

    @field_validator("YearBuilt")
    def _year_built_reasonable(cls, v):  # noqa: N805
        if v is None:
            return v
        # Valeurs plausibles (on reste large)
        if v < 1600 or v > 2100:
            raise ValueError("YearBuilt semble incohérent (attendu entre 1600 et 2100).")
        return v

    @model_validator(mode="after")
    def _cross_field_checks(self):
        """
        Règles de cohérence entre colonnes.
        - PropertyGFATotal doit être >= PropertyGFABuilding si les deux sont fournis
        - LargestPropertyUseTypeGFA doit être <= PropertyGFABuilding si les deux sont fournis
        """
        if self.PropertyGFATotal is not None and self.PropertyGFABuilding is not None:
            if self.PropertyGFATotal < self.PropertyGFABuilding:
                raise ValueError("PropertyGFATotal doit être >= PropertyGFABuilding (cohérence des surfaces).")

        if self.PropertyGFABuilding is not None and self.LargestPropertyUseTypeGFA is not None:
            if self.LargestPropertyUseTypeGFA > self.PropertyGFABuilding:
                raise ValueError("LargestPropertyUseTypeGFA doit être <= PropertyGFABuilding (cohérence des surfaces).")

        return self


class PredictionResponse(BaseModel):
    prediction_site_energy_kbtu: float = Field(
        description="Prédiction de SiteEnergyUse(kBtu)."
    )
