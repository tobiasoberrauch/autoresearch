"""Unstructured document extraction for formulation ingestion.

Extracts text from PDFs (direct text and OCR fallback) and applies
regex-based heuristics to locate formulation tables, ingredient lists,
and property measurements.
"""

import io
import logging
import re
import warnings
from typing import Any

logger = logging.getLogger(__name__)


class PDFExtractor:
    """Extract formulation data from PDF documents."""

    # ------------------------------------------------------------------
    # Text extraction
    # ------------------------------------------------------------------

    def extract_text(self, file_bytes: bytes) -> str:
        """Extract text directly from a PDF using pdfplumber.

        Args:
            file_bytes: Raw bytes of the PDF file.

        Returns:
            Concatenated text from all pages.
        """
        import pdfplumber

        text_parts: list[str] = []
        with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)

        full_text = "\n\n".join(text_parts)
        if not full_text.strip():
            warnings.warn(
                "pdfplumber extracted no text; the PDF may be scanned. "
                "Consider using extract_with_ocr()."
            )
        return full_text

    def extract_with_ocr(self, file_bytes: bytes) -> str:
        """Extract text from a scanned PDF using OCR (pytesseract).

        Converts each page to an image via pdf2image, then runs Tesseract OCR.

        Args:
            file_bytes: Raw bytes of the PDF file.

        Returns:
            OCR-extracted text from all pages.
        """
        from pdf2image import convert_from_bytes
        import pytesseract

        images = convert_from_bytes(file_bytes)
        text_parts: list[str] = []
        for i, image in enumerate(images):
            page_text = pytesseract.image_to_string(image)
            if page_text and page_text.strip():
                text_parts.append(page_text)
            else:
                warnings.warn(f"OCR produced no text for page {i + 1}")

        return "\n\n".join(text_parts)

    # ------------------------------------------------------------------
    # Formulation extraction via heuristics
    # ------------------------------------------------------------------

    def extract_formulations(self, text: str) -> list[dict[str, Any]]:
        """Extract formulation data from free-form text.

        Uses regex patterns and heuristics to identify:
        - Formulation name / header
        - Ingredient tables (name + percentage)
        - Property measurement sections (type + value + unit)

        Args:
            text: Plain text extracted from a PDF.

        Returns:
            List of raw formulation dicts (same schema as CSVParser output).
        """
        if not text or not text.strip():
            return []

        formulations: list[dict[str, Any]] = []

        # Try to split text into per-formulation sections
        sections = self._split_into_sections(text)

        for section_name, section_text in sections:
            ingredients = self._extract_ingredients(section_text)
            properties = self._extract_properties(section_text)

            if not ingredients and not properties:
                continue

            record: dict[str, Any] = {
                "name": section_name or f"Formulation_{len(formulations) + 1}",
                "ingredients": ingredients,
                "properties": properties,
            }
            formulations.append(record)

        # If no section headers were found, treat the whole document as one
        if not formulations:
            ingredients = self._extract_ingredients(text)
            properties = self._extract_properties(text)
            if ingredients or properties:
                formulations.append({
                    "name": "Formulation_1",
                    "ingredients": ingredients,
                    "properties": properties,
                })

        logger.info(
            "Extracted %d formulation(s) from PDF text (%d chars)",
            len(formulations),
            len(text),
        )
        return formulations

    # ------------------------------------------------------------------
    # Section splitting
    # ------------------------------------------------------------------

    _SECTION_HEADER_RE = re.compile(
        r"(?:^|\n)"
        r"(?:formulation|sample|recipe|blend|compound|mixture)"
        r"[\s\-:#]*"
        r"([A-Za-z0-9\-_/. ]{1,80})",
        re.IGNORECASE,
    )

    def _split_into_sections(
        self, text: str
    ) -> list[tuple[str | None, str]]:
        """Split document text into named sections.

        Returns list of (section_name, section_text) tuples.
        """
        matches = list(self._SECTION_HEADER_RE.finditer(text))
        if not matches:
            return [(None, text)]

        sections: list[tuple[str | None, str]] = []
        for i, match in enumerate(matches):
            name = match.group(1).strip() if match.group(1) else None
            start = match.start()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
            sections.append((name, text[start:end]))

        return sections

    # ------------------------------------------------------------------
    # Ingredient extraction
    # ------------------------------------------------------------------

    # Matches lines like:  "Epoxy Resin   45.2%"  or  "Silica | 12.5 | wt%"
    _INGREDIENT_LINE_RE = re.compile(
        r"(?P<name>[A-Za-z][A-Za-z0-9\s\-(),]{2,60}?)"
        r"[\s|:;,\t]+"
        r"(?P<percentage>\d{1,3}(?:\.\d{1,4})?)"
        r"\s*"
        r"(?:%|wt\.?%|vol\.?%|phr|pph|parts?)?"
    )

    # Matches table-style rows: "| Ingredient | % |"
    _TABLE_ROW_RE = re.compile(
        r"\|?\s*(?P<name>[A-Za-z][A-Za-z0-9\s\-(),]{2,60}?)\s*\|"
        r"\s*(?P<percentage>\d{1,3}(?:\.\d{1,4})?)\s*%?\s*\|?"
    )

    def _extract_ingredients(self, text: str) -> list[dict[str, Any]]:
        """Extract ingredient names and percentages from text."""
        ingredients: list[dict[str, Any]] = []
        seen_names: set[str] = set()

        # Try table rows first (more structured)
        for match in self._TABLE_ROW_RE.finditer(text):
            name = match.group("name").strip()
            pct = self._safe_float(match.group("percentage"))
            name_key = name.lower()
            if name_key not in seen_names and pct is not None:
                seen_names.add(name_key)
                ingredients.append({"name": name, "percentage": pct})

        # Fall back to general line-level patterns
        if not ingredients:
            for match in self._INGREDIENT_LINE_RE.finditer(text):
                name = match.group("name").strip()
                pct = self._safe_float(match.group("percentage"))
                name_key = name.lower()
                if name_key not in seen_names and pct is not None:
                    # Exclude lines that are clearly property measurements
                    if not self._looks_like_property(name):
                        seen_names.add(name_key)
                        ingredients.append({"name": name, "percentage": pct})

        return ingredients

    # ------------------------------------------------------------------
    # Property extraction
    # ------------------------------------------------------------------

    _PROPERTY_RE = re.compile(
        r"(?P<type>"
        r"tensile\s+strength|compressive\s+strength|flexural\s+strength|"
        r"impact\s+strength|yield\s+strength|"
        r"elongation(?:\s+at\s+break)?|"
        r"young'?s?\s+modulus|elastic\s+modulus|flexural\s+modulus|"
        r"storage\s+modulus|loss\s+modulus|"
        r"viscosity|melt\s+flow|melt\s+index|"
        r"density|specific\s+gravity|"
        r"hardness|shore\s+[A-D]|"
        r"glass\s+transition|Tg|Tm|melting\s+point|"
        r"thermal\s+conductivity|heat\s+deflection|HDT|"
        r"water\s+absorption|moisture|"
        r"dielectric\s+constant|dielectric\s+strength|"
        r"LOI|oxygen\s+index|flammability"
        r")"
        r"[\s:=]+"
        r"(?P<value>\d+(?:\.\d+)?)"
        r"\s*"
        r"(?P<unit>[A-Za-z/°%]{1,20})?",
        re.IGNORECASE,
    )

    def _extract_properties(self, text: str) -> list[dict[str, Any]]:
        """Extract material property measurements from text."""
        properties: list[dict[str, Any]] = []
        seen_types: set[str] = set()

        for match in self._PROPERTY_RE.finditer(text):
            prop_type = match.group("type").strip()
            value = self._safe_float(match.group("value"))
            unit = (match.group("unit") or "").strip() or None
            type_key = prop_type.lower()

            if type_key not in seen_types and value is not None:
                seen_types.add(type_key)
                properties.append({
                    "type": prop_type,
                    "value": value,
                    "unit": unit,
                })

        return properties

    # ------------------------------------------------------------------
    # Utilities
    # ------------------------------------------------------------------

    _PROPERTY_KEYWORDS = {
        "tensile",
        "compressive",
        "flexural",
        "elongation",
        "modulus",
        "viscosity",
        "density",
        "hardness",
        "strength",
        "conductivity",
        "absorption",
        "dielectric",
    }

    def _looks_like_property(self, name: str) -> bool:
        """Return True if the name looks more like a property than an ingredient."""
        lower = name.lower()
        return any(kw in lower for kw in self._PROPERTY_KEYWORDS)

    @staticmethod
    def _safe_float(value: str | None) -> float | None:
        if value is None:
            return None
        try:
            return float(value)
        except (ValueError, TypeError):
            return None
