"""Convergence analysis module for the detailed simulation tier (T066).

Analyses energy and force convergence curves from DFT, LAMMPS, or CALPHAD
runs and produces an auditable convergence report.
"""
import logging
import math
from typing import Any

logger = logging.getLogger(__name__)


class ConvergenceAnalyzer:
    """Analyse convergence behaviour of iterative simulation methods.

    Evaluates energy and (optionally) force curves to determine whether a
    simulation has converged within acceptable thresholds, and reports
    statistics useful for reproducibility and regulatory compliance.
    """

    # Default thresholds (can be overridden via constructor)
    DEFAULT_ENERGY_THRESHOLD: float = 1e-5   # Hartree or eV — relative change
    DEFAULT_FORCE_THRESHOLD: float = 1e-3    # eV/Angstrom or Ha/Bohr
    DEFAULT_MIN_ITERATIONS: int = 3          # minimum iterations before declaring convergence

    def __init__(
        self,
        energy_threshold: float | None = None,
        force_threshold: float | None = None,
        min_iterations: int | None = None,
    ):
        self.energy_threshold = energy_threshold or self.DEFAULT_ENERGY_THRESHOLD
        self.force_threshold = force_threshold or self.DEFAULT_FORCE_THRESHOLD
        self.min_iterations = min_iterations or self.DEFAULT_MIN_ITERATIONS

    async def analyze(
        self,
        iterations: list[int],
        energies: list[float],
        forces: list[float] | None = None,
        final_accuracy: float | None = None,
    ) -> dict:
        """Analyse convergence from iteration-indexed energy/force data.

        Parameters
        ----------
        iterations:
            List of iteration indices (e.g. ``[1, 2, 3, ..., 50]``).
        energies:
            Total energy at each iteration (same length as *iterations*).
        forces:
            Optional max-force magnitude at each iteration.
        final_accuracy:
            Optional externally-provided accuracy metric (e.g. eV/atom error).

        Returns
        -------
        dict with keys:
            report_type: ``"convergence_analysis"``
            convergence_data: detailed convergence statistics
            compliance_summary: EU AI Act note on numerical reproducibility
        """
        if not iterations or not energies:
            return self._empty_report("No iteration data provided.")

        if len(iterations) != len(energies):
            return self._empty_report(
                f"Mismatch: {len(iterations)} iterations vs {len(energies)} energies."
            )

        # --- Energy convergence analysis ---
        energy_deltas = self._compute_deltas(energies)
        energy_converged = self._check_convergence(
            energy_deltas, self.energy_threshold, self.min_iterations
        )
        energy_curve = [
            {"iteration": it, "energy": round(e, 10), "delta": round(d, 10)}
            for it, e, d in zip(iterations, energies, [0.0] + energy_deltas)
        ]

        # --- Force convergence analysis (optional) ---
        force_curve: list[dict[str, Any]] | None = None
        force_converged: bool | None = None
        if forces is not None and len(forces) == len(iterations):
            force_deltas = self._compute_deltas(forces)
            force_converged = self._check_convergence(
                force_deltas, self.force_threshold, self.min_iterations
            )
            force_curve = [
                {"iteration": it, "force": round(f, 10), "delta": round(d, 10)}
                for it, f, d in zip(iterations, forces, [0.0] + force_deltas)
            ]

        # --- Overall convergence verdict ---
        converged = energy_converged
        if force_converged is not None:
            converged = converged and force_converged

        # --- Statistics ---
        stats = self._compute_stats(energies, energy_deltas)

        convergence_data: dict[str, Any] = {
            "energy_curve": energy_curve,
            "force_curve": force_curve,
            "iteration_count": len(iterations),
            "converged": converged,
            "energy_converged": energy_converged,
            "force_converged": force_converged,
            "final_energy": round(energies[-1], 10),
            "final_accuracy": final_accuracy,
            "energy_threshold": self.energy_threshold,
            "force_threshold": self.force_threshold,
            "statistics": stats,
        }

        compliance_parts = [
            "EU AI Act Art. 15 — Accuracy & Robustness: ",
            f"Simulation ran for {len(iterations)} iterations. ",
            f"Energy convergence: {'ACHIEVED' if energy_converged else 'NOT ACHIEVED'} "
            f"(threshold {self.energy_threshold}). ",
        ]
        if force_converged is not None:
            compliance_parts.append(
                f"Force convergence: {'ACHIEVED' if force_converged else 'NOT ACHIEVED'} "
                f"(threshold {self.force_threshold}). "
            )
        if final_accuracy is not None:
            compliance_parts.append(f"Reported accuracy: {final_accuracy}. ")
        compliance_parts.append(
            "Full energy and force curves are provided for independent "
            "verification and reproducibility."
        )

        return {
            "report_type": "convergence_analysis",
            "convergence_data": convergence_data,
            "compliance_summary": "".join(compliance_parts),
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _compute_deltas(series: list[float]) -> list[float]:
        """Compute absolute differences between consecutive values."""
        return [abs(series[i] - series[i - 1]) for i in range(1, len(series))]

    def _check_convergence(
        self,
        deltas: list[float],
        threshold: float,
        min_iterations: int,
    ) -> bool:
        """Determine whether the tail of *deltas* is below *threshold*.

        Convergence requires at least *min_iterations* consecutive deltas
        at the end of the series to be below the threshold.
        """
        if len(deltas) < min_iterations:
            return False

        tail = deltas[-min_iterations:]
        return all(d < threshold for d in tail)

    @staticmethod
    def _compute_stats(
        energies: list[float],
        deltas: list[float],
    ) -> dict[str, Any]:
        """Compute summary statistics for the convergence curve."""
        if not deltas:
            return {
                "mean_delta": 0.0,
                "max_delta": 0.0,
                "min_delta": 0.0,
                "final_delta": 0.0,
                "energy_range": 0.0,
            }

        return {
            "mean_delta": round(sum(deltas) / len(deltas), 10),
            "max_delta": round(max(deltas), 10),
            "min_delta": round(min(deltas), 10),
            "final_delta": round(deltas[-1], 10),
            "energy_range": round(max(energies) - min(energies), 10),
        }

    @staticmethod
    def _empty_report(reason: str) -> dict:
        """Return a valid but empty convergence report."""
        return {
            "report_type": "convergence_analysis",
            "convergence_data": {
                "energy_curve": [],
                "force_curve": None,
                "iteration_count": 0,
                "converged": False,
                "energy_converged": False,
                "force_converged": None,
                "final_energy": None,
                "final_accuracy": None,
                "statistics": {},
                "error": reason,
            },
            "compliance_summary": (
                f"EU AI Act Art. 15 — Accuracy & Robustness: Convergence "
                f"analysis could not be performed. Reason: {reason}"
            ),
        }
