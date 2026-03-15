"""Structured data connectors for formulation ingestion.

Provides connectors for LIMS databases and CSV/Excel file parsing,
returning raw formulation dicts for downstream normalization.
"""

import io
import logging
import warnings
from typing import Any, Optional

import pandas as pd

logger = logging.getLogger(__name__)


class LIMSConnector:
    """Connects to external LIMS databases to fetch formulation records."""

    async def fetch_formulations(
        self,
        connection_string: str,
        query: str,
    ) -> list[dict[str, Any]]:
        """Fetch formulation records from an external database.

        Args:
            connection_string: Database connection URI (e.g. postgresql+asyncpg://...).
            query: SQL query that returns formulation rows. Expected columns include
                name, description, application_domain, and any ingredient/property
                columns.

        Returns:
            List of raw formulation dicts suitable for ``FormulationNormalizer``.
        """
        from sqlalchemy.ext.asyncio import create_async_engine

        engine = create_async_engine(connection_string, echo=False)
        try:
            async with engine.connect() as conn:
                result = await conn.execute(__import__("sqlalchemy").text(query))
                columns = list(result.keys())
                rows = result.fetchall()

            formulations: list[dict[str, Any]] = []
            for row in rows:
                record = dict(zip(columns, row))
                formulations.append(record)

            logger.info("Fetched %d formulation records from LIMS", len(formulations))
            return formulations
        finally:
            await engine.dispose()


# ---------------------------------------------------------------------------
# Default column-mapping presets
# ---------------------------------------------------------------------------

_DEFAULT_COLUMN_MAPPING: dict[str, str] = {
    # Source column name (lowercased) -> standard field
    "name": "name",
    "formulation_name": "name",
    "formulation": "name",
    "description": "description",
    "application_domain": "application_domain",
    "domain": "application_domain",
    "application": "application_domain",
    # Ingredient-related columns are detected by heuristic (see _detect_ingredient_columns)
}

# Common patterns that indicate ingredient percentage columns
_INGREDIENT_COLUMN_PATTERNS = (
    "ingredient",
    "component",
    "material",
    "additive",
    "filler",
    "resin",
    "solvent",
)

_PROPERTY_COLUMN_PATTERNS = (
    "tensile",
    "viscosity",
    "density",
    "hardness",
    "elongation",
    "modulus",
    "strength",
    "temperature",
    "conductivity",
    "melt",
    "glass_transition",
    "impact",
    "flexural",
    "compression",
)


class CSVParser:
    """Parse CSV or Excel files into raw formulation dicts."""

    def parse_file(
        self,
        file_path_or_bytes: str | bytes | io.BytesIO,
        column_mapping: Optional[dict[str, str]] = None,
    ) -> list[dict[str, Any]]:
        """Read a CSV or Excel file and return raw formulation dicts.

        Args:
            file_path_or_bytes: A file-system path (str) or raw bytes / BytesIO
                containing CSV or Excel data.
            column_mapping: Optional explicit mapping from source column names to
                standard fields (``name``, ``description``, ``application_domain``,
                ``ingredients``, ``properties``).  If *None*, auto-detection is used.

        Returns:
            List of raw formulation dicts.
        """
        df = self._read_dataframe(file_path_or_bytes)
        if df.empty:
            warnings.warn("Parsed file contains no data rows.")
            return []

        mapping = column_mapping or self._auto_detect_mapping(df)
        return self._rows_to_formulations(df, mapping)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _read_dataframe(source: str | bytes | io.BytesIO) -> pd.DataFrame:
        """Read source into a DataFrame, trying CSV first then Excel."""
        if isinstance(source, bytes):
            source = io.BytesIO(source)

        if isinstance(source, io.BytesIO):
            # Try CSV first, fall back to Excel
            try:
                source.seek(0)
                return pd.read_csv(source)
            except Exception:
                source.seek(0)
                return pd.read_excel(source)

        # String path
        path_lower = str(source).lower()
        if path_lower.endswith((".xlsx", ".xls")):
            return pd.read_excel(source)
        return pd.read_csv(source)

    @staticmethod
    def _auto_detect_mapping(df: pd.DataFrame) -> dict[str, str]:
        """Build a column mapping by inspecting DataFrame column names."""
        mapping: dict[str, str] = {}
        lower_cols = {c.lower().strip(): c for c in df.columns}

        # Map standard scalar fields
        for src_lower, standard in _DEFAULT_COLUMN_MAPPING.items():
            if src_lower in lower_cols:
                mapping[lower_cols[src_lower]] = standard

        # Detect ingredient columns (columns containing percentage values)
        ingredient_cols: list[str] = []
        for col in df.columns:
            col_lower = col.lower().strip()
            if any(pat in col_lower for pat in _INGREDIENT_COLUMN_PATTERNS):
                ingredient_cols.append(col)
            elif col_lower.endswith(("%", "_pct", "_percent", "_phr")):
                ingredient_cols.append(col)

        if ingredient_cols:
            mapping["__ingredient_columns__"] = ",".join(ingredient_cols)

        # Detect property columns
        property_cols: list[str] = []
        for col in df.columns:
            col_lower = col.lower().strip()
            if any(pat in col_lower for pat in _PROPERTY_COLUMN_PATTERNS):
                property_cols.append(col)

        if property_cols:
            mapping["__property_columns__"] = ",".join(property_cols)

        return mapping

    @staticmethod
    def _rows_to_formulations(
        df: pd.DataFrame,
        mapping: dict[str, str],
    ) -> list[dict[str, Any]]:
        """Convert DataFrame rows to raw formulation dicts."""
        ingredient_cols = [
            c.strip()
            for c in mapping.pop("__ingredient_columns__", "").split(",")
            if c.strip()
        ]
        property_cols = [
            c.strip()
            for c in mapping.pop("__property_columns__", "").split(",")
            if c.strip()
        ]

        # Reverse mapping: source_col -> standard_field
        col_to_field = {src: std for src, std in mapping.items()}

        formulations: list[dict[str, Any]] = []

        for _, row in df.iterrows():
            record: dict[str, Any] = {}

            # Scalar fields
            for src_col, std_field in col_to_field.items():
                value = row.get(src_col)
                if pd.notna(value):
                    record[std_field] = value
                else:
                    record[std_field] = None

            # Ingredients
            ingredients: list[dict[str, Any]] = []
            for col in ingredient_cols:
                value = row.get(col)
                if pd.notna(value):
                    try:
                        pct = float(value)
                    except (ValueError, TypeError):
                        pct = None
                    ingredients.append({"name": col, "percentage": pct})

            if ingredients:
                record["ingredients"] = ingredients

            # Properties
            properties: list[dict[str, Any]] = []
            for col in property_cols:
                value = row.get(col)
                if pd.notna(value):
                    try:
                        val = float(value)
                    except (ValueError, TypeError):
                        val = value
                    properties.append({
                        "type": col,
                        "value": val,
                        "unit": None,
                    })

            if properties:
                record["properties"] = properties

            # Ensure name field exists
            if "name" not in record or record["name"] is None:
                record["name"] = f"Formulation_{len(formulations) + 1}"
                warnings.warn(
                    f"Row {len(formulations) + 1} has no name column; "
                    f"assigned default: {record['name']}"
                )

            formulations.append(record)

        logger.info("Parsed %d formulations from CSV/Excel", len(formulations))
        return formulations
