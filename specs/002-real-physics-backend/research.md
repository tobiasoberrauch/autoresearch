# Research: Real Physics Simulation Backend

**Feature**: 002-real-physics-backend
**Date**: 2026-03-14

## Technology Decisions

### TD-001: PINNs Framework

**Decision**: DeepXDE with PyTorch backend
**Rationale**: DeepXDE 1.13.1 is the most mature, lightweight PINN framework with first-class PyTorch support (set `DDE_BACKEND=pytorch`). It provides built-in PDE solvers (Navier-Stokes, heat equation), multiple network architectures (FNN, ResNet, Fourier features), and handles complex geometry/boundary conditions. Compatible with Python 3.11+ and PyTorch 2.9.
**Alternatives considered**:
- NVIDIA PhysicsNeMo (formerly Modulus): Too heavy, requires NVIDIA GPUs, enterprise-oriented
- PyDEns: Effectively unmaintained
- NeuralPDE: Julia-only, not Python
**Package**: `deepxde>=1.13.0`

### TD-002: Group Contribution Methods

**Decision**: Custom implementation using RDKit for substructure matching
**Rationale**: No turnkey Python package implements Van Krevelen/Bicerano group contribution tables. The approach is to implement published GC tables as Python lookup dictionaries mapping SMARTS patterns to incremental property contributions, using RDKit for functional group identification in repeat units.
**Alternatives considered**:
- IBM `polymer_property_prediction`: GitHub-only, ML-based, doesn't implement classical GC
- RadonPy: Automates MD, overkill for GC-only tier
- PolyInfo (NIMS): Web-based, not programmable
**Package**: `rdkit>=2024.3.1` (for substructure matching)

### TD-003: LAMMPS Molecular Dynamics

**Decision**: `lammps` unofficial PyPI wheels + `pylammpsmpi` for parallel control
**Rationale**: Pre-built pip wheels (maintained by njzjz) provide easy installation on Linux/macOS/Windows without building from source. `pylammpsmpi` enables interactive control of parallel LAMMPS from FastAPI. For production HPC, can build from source with specific MPI stack.
**Alternatives considered**:
- Building from source: More control but complex CI/CD
- ASE's LAMMPS calculator: Good for simple jobs, less control for complex workflows
**Package**: `lammps>=2024.8.29`, `pylammpsmpi>=0.2.0`

### TD-004: DFT for Inorganics

**Decision**: ASE + PySCF (molecular/cluster DFT) + GPAW (periodic solids)
**Rationale**: ASE provides the uniform calculator interface. PySCF excels at molecular DFT (Gaussian-type orbitals), GPAW at periodic solid-state DFT (PAW/real-space grid). Both plug into ASE as calculators. The system selects PySCF vs GPAW based on whether the inorganic is molecular or periodic.
**Alternatives considered**:
- PySCF alone: Periodic DFT less mature
- GPAW alone: Installation tricky on non-Linux, overkill for molecular systems
**Package**: `ase>=3.27.0`, `pyscf>=2.12.0`, `gpaw>=25.7.0`

### TD-005: CALPHAD Thermodynamic Modeling

**Decision**: pycalphad
**Rationale**: pycalphad 0.11.1 is the only mature Python CALPHAD library. MIT licensed. Reads standard TDB files, solves multi-component Gibbs energy minimization, calculates phase diagrams. Compatible with Python 3.11+. Many open TDB databases available (SGTE, COST).
**Alternatives considered**:
- Thermo-Calc Python API: Commercial license required (out of scope)
- ESPEI: Complementary (database development), uses pycalphad internally
**Package**: `pycalphad>=0.11.0`

### TD-006: GAN for Material Generation

**Decision**: Custom Wasserstein GAN (WGAN-GP) in PyTorch
**Rationale**: No maintained PyPI package exists for materials GANs. PyTorch provides all building blocks (nn.Module, optimizers). Wasserstein GAN with gradient penalty is the most stable GAN variant for tabular/compositional data. Materials-specific GAN papers (MatGAN, CrystalGAN) are research code, not maintained libraries.
**Alternatives considered**:
- CDVAE: VAE + diffusion hybrid, more complex than needed for composition generation
- CrystalGAN: Research code only, not maintained
**Package**: None additional (PyTorch built-in)

### TD-007: Diffusion Model (MatterGen-style)

**Decision**: Isolated MatterGen service (Microsoft open-source) in separate container
**Rationale**: MatterGen generates stable inorganic crystal structures via diffusion over atoms, coordinates, and lattices. Pre-trained weights on HuggingFace. However, it pins torch==2.2.1 and numpy<2.0 — incompatible with main stack. Must run in isolated container/venv.
**Alternatives considered**:
- Custom diffusion model: Too much training effort for initial release
- CDVAE: Less accurate than MatterGen per benchmarks
**Package**: MatterGen from source (isolated container), `pymatgen>=2024.6.4`

### TD-008: XAI Explainability

**Decision**: SHAP (for XGBoost/sklearn) + Captum (for PyTorch/PINNs) + equation traceability (custom for GC)
**Rationale**: SHAP 0.51.0 provides TreeExplainer (fast, exact Shapley values for tree models) and KernelExplainer (model-agnostic). Captum 0.8.0 is PyTorch-native (IntegratedGradients, DeepLiftShap, GradientShap) — ideal for PINNs. GC equation traceability is inherently explainable (input→output chain), implemented as custom logging.
**Alternatives considered**:
- LIME alone: Less theoretically grounded, maintenance inactive
- SHAP alone: No native PyTorch support, KernelExplainer too slow for neural networks
**Package**: `shap>=0.51.0`, `captum>=0.8.0`

### TD-009: A2A Agent Protocols

**Decision**: FastA2A (Pydantic/Starlette) for agent-to-agent communication
**Rationale**: `fasta2a` 0.6.0 is built on Starlette (FastAPI's foundation) and integrates naturally with Pydantic models already in use. Implements A2A v0.2.5 protocol: Agent Cards (capability discovery), structured task messaging, SSE streaming. Lighter than Google's official `a2a-sdk`.
**Alternatives considered**:
- Google `a2a-sdk`: More features but heavier, less FastAPI-native
- Custom message passing: No standard, harder to extend
**Package**: `fasta2a>=0.6.0`

### TD-010: Regulatory Data Sources

**Decision**: ECHA CSV downloads (REACH 2.0 SVHC/restrictions) + Climatiq REST API (CBAM emission factors)
**Rationale**: No Python packages wrap ECHA or CBAM data. ECHA provides downloadable CSV/Excel files for SVHC Candidate List, Authorisation List, and Annex XVII restrictions (updated regularly). Climatiq API provides standardized CBAM emission factors by country and production route. Both accessed via thin REST clients using httpx.
**Alternatives considered**:
- Direct EU Commission data: Less structured, harder to parse
- Building own emissions database: Too much maintenance overhead
**Package**: None additional (use existing `httpx`, `pandas`)

## Compatibility Matrix

| Library | PyPI Package | Py 3.11 | PyTorch 2.9 | Isolation Needed |
|---------|-------------|---------|-------------|------------------|
| DeepXDE | `deepxde` | Yes | Yes | No |
| RDKit | `rdkit` | Yes | N/A | No |
| LAMMPS | `lammps` | Yes | N/A | No |
| ASE | `ase` | Yes | N/A | No |
| PySCF | `pyscf` | Yes | N/A | No |
| GPAW | `gpaw` | Yes | N/A | No (needs libxc) |
| pycalphad | `pycalphad` | Yes | N/A | No |
| MatterGen | Source | Needs 3.10 | Pins 2.2.1 | **Yes — container** |
| SHAP | `shap` | Yes | Compatible | No |
| Captum | `captum` | Yes | Yes | No |
| FastA2A | `fasta2a` | Yes | N/A | No |

**Key risk**: MatterGen requires isolated execution (separate container/venv) due to pinned torch==2.2.1 and numpy<2.0.
