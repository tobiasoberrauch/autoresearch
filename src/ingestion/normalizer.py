"""Formulation data normalizer.

Validates, cleans, and converts raw formulation dicts (from structured or
unstructured connectors) into canonical ``NormalizedFormulation`` dataclasses
and then into SQLAlchemy model instances for persistence.
"""

import logging
import uuid
import warnings
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, Optional

logger = logging.getLogger(__name__)


# ======================================================================
# Canonical property vocabulary
# ======================================================================

_PROPERTY_CANONICAL: dict[str, tuple[str, str]] = {
    # raw name (lowered, stripped) -> (canonical_name, default_unit)
    "tensile strength": ("tensile_strength_mpa", "MPa"),
    "tensile_strength": ("tensile_strength_mpa", "MPa"),
    "compressive strength": ("compressive_strength_mpa", "MPa"),
    "compressive_strength": ("compressive_strength_mpa", "MPa"),
    "flexural strength": ("flexural_strength_mpa", "MPa"),
    "flexural_strength": ("flexural_strength_mpa", "MPa"),
    "impact strength": ("impact_strength_kj_m2", "kJ/m2"),
    "impact_strength": ("impact_strength_kj_m2", "kJ/m2"),
    "yield strength": ("yield_strength_mpa", "MPa"),
    "yield_strength": ("yield_strength_mpa", "MPa"),
    "elongation": ("elongation_percent", "%"),
    "elongation at break": ("elongation_percent", "%"),
    "elongation_at_break": ("elongation_percent", "%"),
    "young's modulus": ("youngs_modulus_gpa", "GPa"),
    "youngs modulus": ("youngs_modulus_gpa", "GPa"),
    "elastic modulus": ("youngs_modulus_gpa", "GPa"),
    "elastic_modulus": ("youngs_modulus_gpa", "GPa"),
    "flexural modulus": ("flexural_modulus_gpa", "GPa"),
    "flexural_modulus": ("flexural_modulus_gpa", "GPa"),
    "storage modulus": ("storage_modulus_gpa", "GPa"),
    "storage_modulus": ("storage_modulus_gpa", "GPa"),
    "loss modulus": ("loss_modulus_gpa", "GPa"),
    "loss_modulus": ("loss_modulus_gpa", "GPa"),
    "viscosity": ("viscosity_pa_s", "Pa.s"),
    "melt flow": ("melt_flow_index_g_10min", "g/10min"),
    "melt flow index": ("melt_flow_index_g_10min", "g/10min"),
    "melt index": ("melt_flow_index_g_10min", "g/10min"),
    "melt_flow": ("melt_flow_index_g_10min", "g/10min"),
    "density": ("density_g_cm3", "g/cm3"),
    "specific gravity": ("specific_gravity", ""),
    "specific_gravity": ("specific_gravity", ""),
    "hardness": ("hardness_shore_a", "Shore A"),
    "shore a": ("hardness_shore_a", "Shore A"),
    "shore b": ("hardness_shore_b", "Shore B"),
    "shore d": ("hardness_shore_d", "Shore D"),
    "glass transition": ("glass_transition_c", "°C"),
    "glass_transition": ("glass_transition_c", "°C"),
    "tg": ("glass_transition_c", "°C"),
    "tm": ("melting_point_c", "°C"),
    "melting point": ("melting_point_c", "°C"),
    "melting_point": ("melting_point_c", "°C"),
    "thermal conductivity": ("thermal_conductivity_w_mk", "W/mK"),
    "thermal_conductivity": ("thermal_conductivity_w_mk", "W/mK"),
    "heat deflection": ("heat_deflection_temp_c", "°C"),
    "hdt": ("heat_deflection_temp_c", "°C"),
    "water absorption": ("water_absorption_percent", "%"),
    "water_absorption": ("water_absorption_percent", "%"),
    "moisture": ("water_absorption_percent", "%"),
    "dielectric constant": ("dielectric_constant", ""),
    "dielectric_constant": ("dielectric_constant", ""),
    "dielectric strength": ("dielectric_strength_kv_mm", "kV/mm"),
    "dielectric_strength": ("dielectric_strength_kv_mm", "kV/mm"),
    "loi": ("limiting_oxygen_index_percent", "%"),
    "oxygen index": ("limiting_oxygen_index_percent", "%"),
}


# ======================================================================
# Normalized dataclass
# ======================================================================


@dataclass
class NormalizedIngredient:
    name: str
    cas_number: Optional[str] = None
    percentage: Optional[float] = None
    role: Optional[str] = None


@dataclass
class NormalizedProperty:
    property_type: str
    value: float
    unit: str
    method: Optional[str] = None


@dataclass
class NormalizedFormulation:
    name: str
    description: Optional[str] = None
    application_domain: Optional[str] = None
    source_type: Optional[str] = None
    source_reference: Optional[str] = None
    ingredients: list[NormalizedIngredient] = field(default_factory=list)
    properties: list[NormalizedProperty] = field(default_factory=list)


# ======================================================================
# Normalizer
# ======================================================================


class FormulationNormalizer:
    """Validate, clean, and convert raw formulation dicts."""

    def normalize(
        self, raw_formulations: list[dict[str, Any]]
    ) -> list[NormalizedFormulation]:
        """Normalize a batch of raw formulation dicts.

        Args:
            raw_formulations: Dicts from CSVParser, LIMSConnector, or PDFExtractor.

        Returns:
            List of validated ``NormalizedFormulation`` objects.
        """
        results: list[NormalizedFormulation] = []

        for i, raw in enumerate(raw_formulations):
            try:
                normalized = self._normalize_single(raw, index=i)
                results.append(normalized)
            except Exception as exc:
                warnings.warn(
                    f"Skipping formulation at index {i}: {exc}"
                )
                logger.warning("Failed to normalize formulation %d: %s", i, exc)

        logger.info(
            "Normalized %d / %d formulations", len(results), len(raw_formulations)
        )
        return results

    def _normalize_single(
        self, raw: dict[str, Any], index: int
    ) -> NormalizedFormulation:
        """Normalize a single raw formulation dict."""
        name = str(raw.get("name") or f"Formulation_{index + 1}").strip()
        description = raw.get("description")
        if description is not None:
            description = str(description).strip() or None

        application_domain = raw.get("application_domain")
        if application_domain is not None:
            application_domain = str(application_domain).strip()

        source_type = raw.get("source_type")
        source_reference = raw.get("source_reference")

        # -- Ingredients -----------------------------------------------
        raw_ingredients = raw.get("ingredients", [])
        ingredients = self._normalize_ingredients(raw_ingredients, name)

        # -- Properties ------------------------------------------------
        raw_properties = raw.get("properties", [])
        properties = self._normalize_properties(raw_properties, name)

        return NormalizedFormulation(
            name=name,
            description=description,
            application_domain=application_domain,
            source_type=source_type,
            source_reference=source_reference,
            ingredients=ingredients,
            properties=properties,
        )

    # ------------------------------------------------------------------
    # Ingredients
    # ------------------------------------------------------------------

    def _normalize_ingredients(
        self, raw_list: list[dict[str, Any]], formulation_name: str
    ) -> list[NormalizedIngredient]:
        """Normalize and deduplicate ingredient entries."""
        normalized: list[NormalizedIngredient] = []
        seen_cas: dict[str, int] = {}  # cas_number -> index in normalized

        for entry in raw_list:
            ing_name = str(entry.get("name", "Unknown")).strip()
            cas = entry.get("cas_number")
            if cas is not None:
                cas = str(cas).strip() or None

            pct = self._safe_float(entry.get("percentage"))
            role = entry.get("role")
            if role is not None:
                role = str(role).strip() or None

            # Deduplicate by CAS number
            if cas and cas in seen_cas:
                existing_idx = seen_cas[cas]
                existing = normalized[existing_idx]
                # Keep the entry with more data
                if pct is not None and existing.percentage is None:
                    normalized[existing_idx] = NormalizedIngredient(
                        name=ing_name,
                        cas_number=cas,
                        percentage=pct,
                        role=role or existing.role,
                    )
                warnings.warn(
                    f"Duplicate CAS {cas} in '{formulation_name}'; merged."
                )
                continue

            ingredient = NormalizedIngredient(
                name=ing_name,
                cas_number=cas,
                percentage=pct,
                role=role,
            )
            if cas:
                seen_cas[cas] = len(normalized)
            normalized.append(ingredient)

        # Validate percentage sum
        percentages = [i.percentage for i in normalized if i.percentage is not None]
        if percentages:
            total = sum(percentages)
            if abs(total - 100.0) > 5.0:
                warnings.warn(
                    f"Ingredient percentages for '{formulation_name}' sum to "
                    f"{total:.2f}%, expected ~100%."
                )

        return normalized

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    def _normalize_properties(
        self, raw_list: list[dict[str, Any]], formulation_name: str
    ) -> list[NormalizedProperty]:
        """Normalize property names to canonical vocabulary."""
        normalized: list[NormalizedProperty] = []

        for entry in raw_list:
            raw_type = str(entry.get("type") or entry.get("property_type", "")).strip()
            value = self._safe_float(entry.get("value"))
            if value is None:
                warnings.warn(
                    f"Skipping property '{raw_type}' in '{formulation_name}': "
                    f"non-numeric value."
                )
                continue

            raw_unit = str(entry.get("unit") or "").strip()
            method = entry.get("method")
            if method is not None:
                method = str(method).strip() or None

            # Canonical lookup
            lookup_key = raw_type.lower().replace("_", " ").strip()
            if lookup_key in _PROPERTY_CANONICAL:
                canonical_name, default_unit = _PROPERTY_CANONICAL[lookup_key]
            else:
                # Fall through: snake_case the raw name
                canonical_name = (
                    raw_type.lower()
                    .replace(" ", "_")
                    .replace("-", "_")
                    .replace(".", "_")
                )
                default_unit = raw_unit

            unit = raw_unit if raw_unit else default_unit

            normalized.append(
                NormalizedProperty(
                    property_type=canonical_name,
                    value=value,
                    unit=unit,
                    method=method,
                )
            )

        return normalized

    # ------------------------------------------------------------------
    # DB model conversion
    # ------------------------------------------------------------------

    @staticmethod
    def to_db_models(
        normalized: NormalizedFormulation,
    ) -> dict[str, Any]:
        """Convert a NormalizedFormulation to SQLAlchemy model instances.

        Returns a dict with keys:
        - ``formulation``: a ``MaterialFormulation`` instance
        - ``ingredients``: list of (``Ingredient``, ``FormulationIngredient``) tuples
        - ``properties``: list of ``MeasuredProperty`` instances

        The caller is responsible for checking whether ``Ingredient`` records
        already exist (by CAS number or name) and reusing them as appropriate.
        """
        from src.models.formulation import MaterialFormulation, SourceType
        from src.models.ingredient import Ingredient
        from src.models.formulation_ingredient import FormulationIngredient
        from src.models.measured_property import MeasuredProperty

        formulation_id = uuid.uuid4()

        # Resolve source_type enum
        try:
            source_type_enum = SourceType(normalized.source_type)
        except (ValueError, KeyError):
            source_type_enum = SourceType.manual

        formulation = MaterialFormulation(
            id=formulation_id,
            name=normalized.name,
            description=normalized.description,
            application_domain=normalized.application_domain or "general",
            source_type=source_type_enum,
            source_reference=normalized.source_reference,
        )

        # Ingredients
        ingredient_pairs: list[tuple[Ingredient, FormulationIngredient]] = []
        for ing in normalized.ingredients:
            ingredient_obj = Ingredient(
                id=uuid.uuid4(),
                name=ing.name,
                cas_number=ing.cas_number,
                category="raw_material",
            )

            percentage = Decimal("0")
            if ing.percentage is not None:
                try:
                    percentage = Decimal(str(ing.percentage))
                except InvalidOperation:
                    percentage = Decimal("0")

            fi = FormulationIngredient(
                id=uuid.uuid4(),
                formulation_id=formulation_id,
                ingredient_id=ingredient_obj.id,
                percentage=percentage,
                role=ing.role,
            )
            ingredient_pairs.append((ingredient_obj, fi))

        # Properties
        property_models: list[MeasuredProperty] = []
        for prop in normalized.properties:
            try:
                dec_value = Decimal(str(prop.value))
            except InvalidOperation:
                continue

            mp = MeasuredProperty(
                id=uuid.uuid4(),
                formulation_id=formulation_id,
                property_type=prop.property_type,
                value=dec_value,
                unit=prop.unit or "",
                measurement_method=prop.method,
            )
            property_models.append(mp)

        return {
            "formulation": formulation,
            "ingredients": ingredient_pairs,
            "properties": property_models,
        }

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    @staticmethod
    def _safe_float(value: Any) -> Optional[float]:
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
