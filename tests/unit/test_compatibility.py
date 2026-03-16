"""Unit tests for CompatibilityChecker — pure-logic scoring of tabular data files."""
import csv
import os

import pandas as pd
import pytest

from src.crawler.compatibility import CompatibilityChecker


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def checker() -> CompatibilityChecker:
    return CompatibilityChecker()


@pytest.fixture
def formulation_csv(tmp_path):
    """Create a CSV that looks like real formulation data:
    ingredient columns, values 0-100, rows summing close to 100."""
    p = tmp_path / "formulation.csv"
    p.write_text(
        "rubber_phr,silica_phr,carbon_black_phr,zinc_oxide_phr,sulfur_phr\n"
        "55,20,15,5,5\n"
        "50,25,12,8,5\n"
        "60,15,10,10,5\n"
        "45,30,10,10,5\n"
        "48,22,18,7,5\n"
    )
    return str(p)


@pytest.fixture
def non_formulation_csv(tmp_path):
    """Create a CSV that is clearly NOT formulation data: text columns, random names."""
    p = tmp_path / "people.csv"
    p.write_text(
        "first_name,last_name,email,city\n"
        "Alice,Smith,alice@example.com,London\n"
        "Bob,Jones,bob@example.com,Paris\n"
        "Carol,Lee,carol@example.com,Tokyo\n"
    )
    return str(p)


@pytest.fixture
def semicolon_csv(tmp_path):
    """CSV using semicolons as delimiter."""
    p = tmp_path / "semi.csv"
    p.write_text(
        "polymer_phr;filler_phr;oil_phr\n"
        "60;25;15\n"
        "55;30;15\n"
    )
    return str(p)


@pytest.fixture
def tab_csv(tmp_path):
    """TSV file (tab-delimited)."""
    p = tmp_path / "data.tsv"
    p.write_text(
        "rubber\tsilica\tcarbon\n"
        "50\t30\t20\n"
        "45\t35\t20\n"
    )
    return str(p)


@pytest.fixture
def empty_csv(tmp_path):
    """CSV with a header but no data rows."""
    p = tmp_path / "empty.csv"
    p.write_text("col_a,col_b,col_c\n")
    return str(p)


# ---------------------------------------------------------------------------
# Tests — full check() method
# ---------------------------------------------------------------------------


class TestCheckFullScoring:
    """Integration-level tests for the check() entry point."""

    def test_formulation_data_scores_high(self, checker, formulation_csv):
        result = checker.check(formulation_csv)
        assert result["score"] >= 50, (
            f"Expected score >= 50 for formulation-like CSV, got {result['score']}. "
            f"Reasons: {result['reasons']}"
        )
        assert result["row_count"] == 5
        assert result["column_count"] == 5
        assert len(result["preview"]) == 5
        assert result["delimiter"] == ","

    def test_non_formulation_data_scores_low(self, checker, non_formulation_csv):
        result = checker.check(non_formulation_csv)
        assert result["score"] <= 20, (
            f"Expected score <= 20 for non-formulation CSV, got {result['score']}. "
            f"Reasons: {result['reasons']}"
        )
        assert result["row_count"] == 3
        assert result["column_count"] == 4

    def test_file_not_found_returns_zero(self, checker):
        result = checker.check("/nonexistent/path/to/file.csv")
        assert result["score"] == 0
        assert "File not found" in result["reasons"][0]
        assert result["preview"] == []
        assert result["columns"] == []
        assert result["row_count"] == 0

    def test_empty_csv_returns_zero(self, checker, empty_csv):
        result = checker.check(empty_csv)
        assert result["score"] == 0
        assert any("empty" in r.lower() or "no data" in r.lower() for r in result["reasons"])
        assert result["row_count"] == 0

    def test_result_keys_present(self, checker, formulation_csv):
        result = checker.check(formulation_csv)
        expected_keys = {"score", "reasons", "preview", "columns", "row_count", "column_count", "delimiter"}
        assert set(result.keys()) == expected_keys


# ---------------------------------------------------------------------------
# Tests — delimiter detection
# ---------------------------------------------------------------------------


class TestDelimiterDetection:
    def test_detect_comma(self, checker, formulation_csv):
        result = checker.check(formulation_csv)
        assert result["delimiter"] == ","

    def test_detect_semicolon(self, checker, semicolon_csv):
        result = checker.check(semicolon_csv)
        assert result["delimiter"] == ";"

    def test_detect_tab_via_tsv_extension(self, checker, tab_csv):
        result = checker.check(tab_csv)
        assert result["delimiter"] == "\t"

    def test_detect_delimiter_static_fallback(self, tmp_path):
        """Test the _detect_delimiter static method directly with a pipe-separated file."""
        p = tmp_path / "pipe.csv"
        p.write_text(
            "a|b|c\n"
            "1|2|3\n"
            "4|5|6\n"
        )
        delim = CompatibilityChecker._detect_delimiter(str(p))
        assert delim == "|"


# ---------------------------------------------------------------------------
# Tests — Excel handling
# ---------------------------------------------------------------------------


class TestExcelHandling:
    @pytest.fixture
    def excel_file(self, tmp_path):
        """Create a minimal xlsx file. Skip if openpyxl is not installed."""
        pytest.importorskip("openpyxl")
        p = tmp_path / "formulation.xlsx"
        df = pd.DataFrame({
            "rubber_phr": [55, 50, 60],
            "silica_phr": [20, 25, 15],
            "carbon_phr": [15, 12, 10],
            "zinc_phr": [5, 8, 10],
            "sulfur_phr": [5, 5, 5],
        })
        df.to_excel(p, index=False)
        return str(p)

    def test_excel_scores_nonzero(self, checker, excel_file):
        result = checker.check(excel_file)
        assert result["score"] > 0
        assert result["delimiter"] is None  # Excel files have no delimiter
        assert result["row_count"] == 3
        assert result["column_count"] == 5

    def test_excel_formulation_scores_high(self, checker, excel_file):
        result = checker.check(excel_file)
        assert result["score"] >= 40, (
            f"Expected score >= 40 for formulation-like Excel, got {result['score']}"
        )


# ---------------------------------------------------------------------------
# Tests — _match_ingredient_columns
# ---------------------------------------------------------------------------


class TestMatchIngredientColumns:
    def test_matches_known_patterns(self, checker):
        columns = ["rubber_content", "silica_filler", "carbon_black", "sample_id"]
        matched = checker._match_ingredient_columns(columns)
        assert "rubber_content" in matched
        assert "silica_filler" in matched
        assert "carbon_black" in matched
        assert "sample_id" not in matched

    def test_case_insensitive(self, checker):
        columns = ["RUBBER_PHR", "Silica_Content", "ZnO_weight"]
        matched = checker._match_ingredient_columns(columns)
        assert len(matched) == 3

    def test_no_matches(self, checker):
        columns = ["first_name", "last_name", "email", "city"]
        matched = checker._match_ingredient_columns(columns)
        assert matched == []

    def test_empty_columns(self, checker):
        matched = checker._match_ingredient_columns([])
        assert matched == []

    @pytest.mark.parametrize("col,should_match", [
        ("polymer_content_wt%", True),
        ("SBR_phr", True),
        ("EPDM_fraction", True),
        ("CaCO3_loading", True),
        ("TiO2_wt%", True),
        ("temperature", False),
        ("date", False),
        ("sample_number", False),
    ])
    def test_individual_patterns(self, checker, col, should_match):
        matched = checker._match_ingredient_columns([col])
        if should_match:
            assert col in matched, f"Expected '{col}' to match ingredient patterns"
        else:
            assert col not in matched, f"Expected '{col}' NOT to match ingredient patterns"


# ---------------------------------------------------------------------------
# Tests — _check_numeric_range
# ---------------------------------------------------------------------------


class TestCheckNumericRange:
    def test_all_in_range(self, checker):
        df = pd.DataFrame({"a": [0, 50, 100], "b": [10, 20, 30]})
        frac = checker._check_numeric_range(df)
        assert frac == 1.0

    def test_some_out_of_range(self, checker):
        df = pd.DataFrame({"a": [0, 50, 200], "b": [10, -5, 30]})
        frac = checker._check_numeric_range(df)
        # 4 out of 6 values are in [0, 100]
        assert abs(frac - 4 / 6) < 1e-6

    def test_all_out_of_range(self, checker):
        df = pd.DataFrame({"a": [-10, 200, 300], "b": [-1, 150, 500]})
        frac = checker._check_numeric_range(df)
        assert frac == 0.0

    def test_no_numeric_columns(self, checker):
        df = pd.DataFrame({"a": ["foo", "bar"], "b": ["baz", "qux"]})
        frac = checker._check_numeric_range(df)
        assert frac == 0.0

    def test_empty_dataframe(self, checker):
        df = pd.DataFrame()
        frac = checker._check_numeric_range(df)
        assert frac == 0.0


# ---------------------------------------------------------------------------
# Tests — _check_row_sums
# ---------------------------------------------------------------------------


class TestCheckRowSums:
    def test_rows_sum_to_100(self, checker):
        df = pd.DataFrame({"a": [50, 40, 60], "b": [50, 60, 40]})
        mean_sum, std_sum = checker._check_row_sums(df)
        assert abs(mean_sum - 100.0) < 1e-6
        assert abs(std_sum) < 1e-6  # all rows sum to exactly 100

    def test_rows_sum_not_100(self, checker):
        df = pd.DataFrame({"a": [10, 20, 30], "b": [5, 10, 15]})
        mean_sum, std_sum = checker._check_row_sums(df)
        assert abs(mean_sum - 30.0) < 1e-6  # 15+25+45 / 3 = 30

    def test_no_numeric_columns(self, checker):
        df = pd.DataFrame({"a": ["foo", "bar"], "b": ["baz", "qux"]})
        mean_sum, std_sum = checker._check_row_sums(df)
        assert mean_sum == 0.0
        assert std_sum == 0.0

    def test_single_numeric_column(self, checker):
        """With fewer than 2 numeric columns, returns (0.0, 0.0)."""
        df = pd.DataFrame({"a": [50, 50], "b": ["x", "y"]})
        mean_sum, std_sum = checker._check_row_sums(df)
        assert mean_sum == 0.0
        assert std_sum == 0.0

    def test_variable_row_sums(self, checker):
        df = pd.DataFrame({"a": [30, 70, 50], "b": [70, 30, 50]})
        mean_sum, std_sum = checker._check_row_sums(df)
        assert abs(mean_sum - 100.0) < 1e-6
        # All rows sum to 100 -> std=0
        assert abs(std_sum) < 1e-6


# ---------------------------------------------------------------------------
# Tests — _count_text_heavy_columns
# ---------------------------------------------------------------------------


class TestCountTextHeavyColumns:
    def test_all_text(self, checker):
        df = pd.DataFrame({"a": ["foo", "bar", "baz"], "b": ["x", "y", "z"]})
        assert checker._count_text_heavy_columns(df) == 2

    def test_no_text(self, checker):
        df = pd.DataFrame({"a": [1, 2, 3], "b": [4.0, 5.0, 6.0]})
        assert checker._count_text_heavy_columns(df) == 0

    def test_mixed(self, checker):
        df = pd.DataFrame({
            "name": ["Alice", "Bob", "Carol"],
            "value": [10, 20, 30],
            "notes": ["good", "bad", "ok"],
        })
        # "name" and "notes" are text-heavy, "value" is numeric
        assert checker._count_text_heavy_columns(df) == 2


# ---------------------------------------------------------------------------
# Tests — _load_file edge cases
# ---------------------------------------------------------------------------


class TestLoadFile:
    def test_invalid_file_format(self, checker, tmp_path):
        """A binary file that cannot be parsed should yield score=0 with an error reason."""
        p = tmp_path / "binary.csv"
        p.write_bytes(b"\x00\x01\x02\x03\x80\x81\x82")
        result = checker.check(str(p))
        assert result["score"] == 0

    def test_single_column_csv(self, checker, tmp_path):
        """A CSV with a single column should still work (even if row-sum check is N/A)."""
        p = tmp_path / "single.csv"
        p.write_text("value\n10\n20\n30\n")
        result = checker.check(str(p))
        # Should not crash; score will be low but defined
        assert isinstance(result["score"], int)
        assert result["row_count"] == 3
        assert result["column_count"] == 1
