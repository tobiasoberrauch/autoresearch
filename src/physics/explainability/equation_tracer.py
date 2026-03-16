"""Equation traceability module for Group Contribution tier (T065).

Maps structural-group contributions to predicted property values, producing a
transparent chain of calculations that satisfies EU AI Act traceability
requirements.
"""
import logging
from typing import Any

logger = logging.getLogger(__name__)


class EquationTracer:
    """Trace group-contribution equations from structural groups to property values.

    For each predicted property the tracer records:
    - Which structural groups were identified and their counts.
    - Each group's numeric contribution to the summation.
    - The formula used (e.g. ``density = M / V``).
    - The final computed value.

    This provides a fully auditable equation chain suitable for regulatory
    compliance (EU AI Act Art. 13, 14 traceability).
    """

    async def trace(
        self,
        composition: dict[str, float],
        groups: list[dict[str, Any]],
        property_name: str,
        formula: str,
        computed_value: float,
    ) -> dict:
        """Build an equation-trace report for a single property.

        Parameters
        ----------
        composition:
            Original material composition, e.g.
            ``{"Natural Rubber": 60, "Carbon Black": 30}``.
        groups:
            List of group contribution records.  Each dict should contain at
            minimum ``"name"`` (or ``"group"``) and ``"contribution"`` (or any
            numeric contribution key such as ``"Vg_contribution"``).
        property_name:
            The property being explained (e.g. ``"density"``).
        formula:
            Human-readable formula string (e.g.
            ``"density = sum(M_i * n_i) / sum(Vg_i * n_i)"``).
        computed_value:
            Final numeric result of the formula evaluation.

        Returns
        -------
        dict with keys:
            report_type: ``"equation_trace"``
            equation_chain: mapping from property name to trace data
            composition: original composition
            compliance_summary: EU AI Act traceability note
        """
        group_contributions = self._normalise_groups(groups)
        total_contribution = sum(g["contribution"] for g in group_contributions) or 1.0

        # Annotate each group with its fractional share
        annotated_groups = []
        for g in group_contributions:
            annotated_groups.append({
                "name": g["name"],
                "count": g.get("count", 1),
                "contribution": round(g["contribution"], 6),
                "share": round(g["contribution"] / total_contribution, 6),
            })

        equation_chain = {
            property_name: {
                "groups": annotated_groups,
                "formula": formula,
                "computed_value": round(computed_value, 6),
                "total_group_contribution": round(total_contribution, 6),
            },
        }

        return {
            "report_type": "equation_trace",
            "equation_chain": equation_chain,
            "composition": composition,
            "compliance_summary": (
                "EU AI Act Art. 13/14 — Traceability: The predicted value for "
                f"'{property_name}' was computed using the group-contribution "
                f"formula: {formula}.  Each structural group's numeric "
                "contribution is listed above, allowing full reproduction "
                "and audit of the calculation chain.  No opaque model was "
                "used; the computation is purely algebraic from published "
                "group-contribution increments."
            ),
        }

    async def trace_multiple(
        self,
        composition: dict[str, float],
        property_traces: list[dict[str, Any]],
    ) -> dict:
        """Build a combined equation-trace report for multiple properties.

        Parameters
        ----------
        composition:
            Original material composition.
        property_traces:
            List of dicts each containing ``groups``, ``property_name``,
            ``formula``, and ``computed_value`` keys (same as ``trace()``
            parameters).

        Returns
        -------
        dict with combined ``equation_chain`` spanning all properties.
        """
        combined_chain: dict[str, Any] = {}
        summaries: list[str] = []

        for pt in property_traces:
            single = await self.trace(
                composition=composition,
                groups=pt["groups"],
                property_name=pt["property_name"],
                formula=pt["formula"],
                computed_value=pt["computed_value"],
            )
            combined_chain.update(single["equation_chain"])
            summaries.append(
                f"  - {pt['property_name']}: {pt['formula']} = {pt['computed_value']}"
            )

        return {
            "report_type": "equation_trace",
            "equation_chain": combined_chain,
            "composition": composition,
            "compliance_summary": (
                "EU AI Act Art. 13/14 — Traceability: The following properties "
                "were computed via group-contribution methods with full equation "
                "chains:\n" + "\n".join(summaries) + "\n"
                "All calculations are algebraic and fully reproducible from "
                "published group-contribution increments."
            ),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _normalise_groups(groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Normalise heterogeneous group dicts to a consistent schema.

        Accepted input shapes:
        - ``{"name": "...", "contribution": 1.23}``
        - ``{"group": "...", "Vg_contribution": 1.23}``
        - ``{"group": "...", "Yg_contribution": 1.23}``
        - ``{"group": "...", "Ecoh_contribution": 1.23}``
        """
        normalised: list[dict[str, Any]] = []
        for g in groups:
            name = g.get("name") or g.get("group", "unknown")
            count = g.get("count", 1)

            # Find the contribution value from whichever key is present
            contribution = g.get("contribution")
            if contribution is None:
                for key in ("Vg_contribution", "Yg_contribution",
                            "Ecoh_contribution", "Rll_contribution"):
                    if key in g:
                        contribution = g[key]
                        break
            if contribution is None:
                contribution = 0.0

            normalised.append({
                "name": name,
                "count": count,
                "contribution": float(contribution),
            })

        return normalised
