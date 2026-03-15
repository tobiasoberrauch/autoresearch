from enum import Enum


class MaterialDomain(str, Enum):
    polymer = "polymer"
    inorganic = "inorganic"
    alloy = "alloy"
    ceramic = "ceramic"


class SimulationTier(str, Enum):
    pinns = "pinns"
    group_contribution = "group_contribution"
    detailed = "detailed"


class DetailedMethod(str, Enum):
    lammps = "lammps"
    dft_pyscf = "dft_pyscf"
    dft_gpaw = "dft_gpaw"
    calphad = "calphad"
    empirical_oxide = "empirical_oxide"
    thermochemical = "thermochemical"


class SimulationType(str, Enum):
    pinns = "pinns"
    van_krevelen = "van_krevelen"
    bicerano = "bicerano"
    lammps = "lammps"
    dft_pyscf = "dft_pyscf"
    dft_gpaw = "dft_gpaw"
    calphad = "calphad"
    empirical_oxide = "empirical_oxide"
    thermochemical = "thermochemical"


class JobStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    timeout = "timeout"


class AccuracyLevel(str, Enum):
    screening = "screening"
    standard = "standard"
    high = "high"


class EngineType(str, Enum):
    gan = "gan"
    diffusion = "diffusion"


class CandidateProvenance(str, Enum):
    human_proposed = "human_proposed"
    gan_generated = "gan_generated"
    diffusion_refined = "diffusion_refined"


class AgentType(str, Enum):
    orchestrator = "orchestrator"
    scientist = "scientist"
    engineer = "engineer"
    analyst = "analyst"
    executor = "executor"


class AgentStatus(str, Enum):
    idle = "idle"
    busy = "busy"
    offline = "offline"
    error = "error"


class MessageType(str, Enum):
    task_assign = "task_assign"
    task_result = "task_result"
    status_update = "status_update"
    handoff = "handoff"


class ExplainabilityType(str, Enum):
    shap_lime = "shap_lime"
    equation_trace = "equation_trace"
    convergence_analysis = "convergence_analysis"


class ComplianceStatus(str, Enum):
    compliant = "compliant"
    flagged = "flagged"
    non_compliant = "non_compliant"
