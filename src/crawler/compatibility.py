"""CompatibilityChecker — assess whether a data file contains material formulation data."""
import csv
import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger(__name__)


class CompatibilityChecker:
    """Assess whether a data file contains material formulation data."""

    # Known ingredient pattern keywords (case-insensitive substring matching)
    INGREDIENT_PATTERNS: list[str] = [
        "rubber", "polymer", "silica", "carbon", "zinc", "sulfur", "filler",
        "plasticizer", "antioxidant", "accelerator", "resin", "oil", "wax",
        "stearic", "calcium", "magnesium", "alumin", "iron", "copper", "nickel",
        "titanium", "silicon", "polyethylene", "polypropylene", "nylon", "epoxy",
        "phr", "wt%", "vol%", "weight", "composition", "content", "fraction",
        "SBR", "NBR", "EPDM", "NR", "BR", "FKM", "CR", "IIR",
        "CaCO3", "TiO2", "ZnO", "MgO", "Al2O3", "SiO2", "Fe2O3",
    ]

    def check(self, file_path: str) -> dict:
        """Assess formulation compatibility of a local data file.

        Returns a dict with keys:
        - score: 0-100 compatibility score
        - reasons: list of explanation strings
        - preview: first 5 rows as list of dicts
        - columns: list of column names
        - row_count: total rows
        - column_count: total columns
        - delimiter: detected delimiter (for CSV files; ``None`` for Excel)
        """
        path = Path(file_path)
        if not path.exists():
            return {
                "score": 0,
                "reasons": [f"File not found: {file_path}"],
                "preview": [],
                "columns": [],
                "row_count": 0,
                "column_count": 0,
                "delimiter": None,
            }

        delimiter: str | None = None
        try:
            df, delimiter = self._load_file(path)
        except Exception as exc:
            return {
                "score": 0,
                "reasons": [f"Failed to load file: {exc}"],
                "preview": [],
                "columns": [],
                "row_count": 0,
                "column_count": 0,
                "delimiter": delimiter,
            }

        if df.empty:
            return {
                "score": 0,
                "reasons": ["File is empty or contains no data rows."],
                "preview": [],
                "columns": list(df.columns),
                "row_count": 0,
                "column_count": len(df.columns),
                "delimiter": delimiter,
            }

        columns = list(df.columns)
        row_count = len(df)
        column_count = len(columns)

        # --- Scoring components ---
        score = 0
        reasons: list[str] = []

        # (a) Column name matching: up to +40
        matched_columns = self._match_ingredient_columns(columns)
        if matched_columns:
            col_score = min(40, int(40 * len(matched_columns) / max(column_count, 1)))
            score += col_score
            reasons.append(
                f"{len(matched_columns)}/{column_count} columns match ingredient "
                f"patterns (+{col_score}): {', '.join(matched_columns[:8])}"
            )
        else:
            reasons.append("No columns match known ingredient patterns (+0).")

        # (b) Numeric values in 0-100 range: up to +25
        numeric_fraction = self._check_numeric_range(df)
        numeric_score = int(25 * numeric_fraction)
        score += numeric_score
        reasons.append(
            f"{numeric_fraction:.0%} of numeric values are in the 0-100 range "
            f"(+{numeric_score})."
        )

        # (c) Row sum ~ 100%: up to +25
        mean_sum, std_sum = self._check_row_sums(df)
        if mean_sum > 0:
            # Perfect when mean is ~100 and std is low
            closeness = max(0.0, 1.0 - abs(mean_sum - 100) / 100)
            consistency = max(0.0, 1.0 - std_sum / 100) if std_sum < 100 else 0.0
            row_sum_score = int(25 * closeness * consistency)
            score += row_sum_score
            reasons.append(
                f"Numeric row sums: mean={mean_sum:.1f}, std={std_sum:.1f} "
                f"(+{row_sum_score})."
            )
        else:
            reasons.append("No numeric rows to check row sums (+0).")

        # (d) Penalty for text-heavy columns: -10 each (score floor 0)
        text_cols = self._count_text_heavy_columns(df)
        if text_cols > 0:
            penalty = min(score, text_cols * 10)
            score -= penalty
            reasons.append(
                f"{text_cols} text-heavy column(s) detected (-{penalty})."
            )

        # (e) Minimum numeric columns bonus: +10 if >=3 numeric columns
        num_numeric = len(df.select_dtypes(include="number").columns)
        if num_numeric >= 3:
            score += 10
            reasons.append(
                f"{num_numeric} numeric columns present (+10)."
            )
        else:
            reasons.append(
                f"Only {num_numeric} numeric column(s) — need at least 3 (+0)."
            )

        score = max(0, min(100, score))

        preview = df.head(5).fillna("").to_dict(orient="records")

        return {
            "score": score,
            "reasons": reasons,
            "preview": preview,
            "columns": columns,
            "row_count": row_count,
            "column_count": column_count,
            "delimiter": delimiter,
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _load_file(self, path: Path) -> tuple[pd.DataFrame, str | None]:
        """Load a tabular file, auto-detecting format by extension.

        Returns ``(DataFrame, delimiter)`` where *delimiter* is ``None``
        for non-CSV formats.
        """
        suffix = path.suffix.lower()

        if suffix in (".xls", ".xlsx", ".xlsm", ".xlsb", ".odf", ".ods"):
            return pd.read_excel(path), None

        if suffix == ".tsv":
            return pd.read_csv(path, sep="\t"), "\t"

        # Default: treat as CSV with auto-detected delimiter
        delimiter = self._detect_delimiter(str(path))
        return pd.read_csv(path, sep=delimiter), delimiter

    @staticmethod
    def _detect_delimiter(file_path: str) -> str:
        """Auto-detect CSV delimiter using ``csv.Sniffer`` with fallback."""
        try:
            with open(file_path, "r", newline="", encoding="utf-8", errors="replace") as fh:
                sample = fh.read(8192)
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            return dialect.delimiter
        except csv.Error:
            pass

        # Manual fallback: try each delimiter and pick the one producing
        # the most consistent column count across the first few lines.
        best_delim = ","
        best_score = -1
        for delim in [",", ";", "\t", "|"]:
            try:
                with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
                    lines = [fh.readline() for _ in range(10)]
                lines = [ln for ln in lines if ln.strip()]
                if not lines:
                    continue
                counts = [ln.count(delim) for ln in lines]
                if counts[0] == 0:
                    continue
                # Score: high first-line count + low variance = good delimiter
                avg = sum(counts) / len(counts)
                variance = sum((c - avg) ** 2 for c in counts) / len(counts)
                score = avg / (1 + variance)
                if score > best_score:
                    best_score = score
                    best_delim = delim
            except OSError:
                continue
        return best_delim

    def _match_ingredient_columns(self, columns: list[str]) -> list[str]:
        """Return column names that match known ingredient patterns."""
        matched: list[str] = []
        patterns_lower = [p.lower() for p in self.INGREDIENT_PATTERNS]
        for col in columns:
            col_lower = col.lower()
            if any(pat in col_lower for pat in patterns_lower):
                matched.append(col)
        return matched

    @staticmethod
    def _check_numeric_range(df: pd.DataFrame) -> float:
        """Return the fraction of numeric values that fall in the 0-100 range."""
        numeric_df = df.select_dtypes(include="number")
        if numeric_df.empty:
            return 0.0
        total = numeric_df.size
        if total == 0:
            return 0.0
        in_range = ((numeric_df >= 0) & (numeric_df <= 100)).sum().sum()
        return float(in_range) / total

    @staticmethod
    def _check_row_sums(df: pd.DataFrame) -> tuple[float, float]:
        """Return ``(mean_sum, std_sum)`` of numeric row sums.

        Returns ``(0.0, 0.0)`` when there are no numeric columns.
        """
        numeric_df = df.select_dtypes(include="number")
        if numeric_df.empty or numeric_df.shape[1] < 2:
            return 0.0, 0.0
        row_sums = numeric_df.sum(axis=1)
        return float(row_sums.mean()), float(row_sums.std(ddof=0))

    @staticmethod
    def _count_text_heavy_columns(df: pd.DataFrame) -> int:
        """Count columns where >50% of non-null values are non-numeric strings."""
        count = 0
        for col in df.columns:
            if df[col].dtype == object:
                non_null = df[col].dropna()
                if non_null.empty:
                    continue
                numeric_mask = pd.to_numeric(non_null, errors="coerce").notna()
                text_fraction = 1.0 - numeric_mask.sum() / len(non_null)
                if text_fraction > 0.5:
                    count += 1
        return count
