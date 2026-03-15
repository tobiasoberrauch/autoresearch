#!/usr/bin/env python3
"""CLI for the physics simulation backend.

Usage:
    uv run cli.py simulate --composition '{"Polyethylene":60,"Polypropylene":40}' --domain polymer
    uv run cli.py simulate --composition '{"Fe":70,"Cr":20,"Ni":10}' --domain alloy --tier detailed
    uv run cli.py backends
    uv run cli.py regulatory --composition '{"Polyethylene":60,"Polypropylene":40}'
    uv run cli.py generate --domain polymer --engine gan
    uv run cli.py health
"""
import argparse
import asyncio
import json
import sys


def cmd_simulate(args):
    """Run a physics simulation."""
    async def _run():
        from src.physics.worker import PhysicsSimulationWorker

        composition = json.loads(args.composition)
        worker = PhysicsSimulationWorker()
        job = await worker.submit(
            composition=composition,
            property_types=args.properties,
            material_domain=args.domain,
            tier=args.tier,
            accuracy_level=args.accuracy,
        )
        result = await worker.wait_for_result(job.id, timeout=args.timeout)

        out = {
            "job_id": str(result.id),
            "status": result.status,
            "tier": result.tier,
            "runtime_ms": result.runtime_ms,
            "ml_fallback": result.ml_fallback,
        }
        if result.results:
            out["results"] = result.results
        if result.explainability:
            out["explainability"] = result.explainability
        if result.regulatory:
            out["regulatory"] = result.regulatory
        if result.error_message:
            out["error"] = result.error_message

        print(json.dumps(out, indent=2, default=str))
        return 0 if result.status == "completed" else 1

    return asyncio.run(_run())


def cmd_backends(args):
    """List available simulation backends."""
    from src.physics.dispatcher import SimulationDispatcher

    dispatcher = SimulationDispatcher()

    # Register tiers to see what's available
    _register_all(dispatcher)

    domains = ["polymer", "inorganic", "alloy", "ceramic"]
    print(f"{'Domain':<12} {'Tier':<22} {'Properties'}")
    print("-" * 70)
    for domain in domains:
        tiers = dispatcher.get_available_tiers(domain)
        if not tiers:
            print(f"{domain:<12} (none)")
            continue
        for tier_name in tiers:
            tier = dispatcher.get_tier(tier_name, domain)
            props = ", ".join(tier.supported_properties[:4]) if tier else "?"
            if tier and len(tier.supported_properties) > 4:
                props += f" (+{len(tier.supported_properties) - 4})"
            print(f"{domain:<12} {tier_name:<22} {props}")
    return 0


def cmd_regulatory(args):
    """Check regulatory compliance for a composition."""
    async def _run():
        from src.regulatory.reach import REACHChecker
        from src.regulatory.cbam import CBAMEstimator
        from src.regulatory.dpp import DPPScorer

        composition = json.loads(args.composition)

        reach = REACHChecker()
        cbam = CBAMEstimator()
        dpp = DPPScorer()

        reach_result = reach.check_composition(composition)
        cbam_result = cbam.estimate_footprint(composition)
        dpp_result = dpp.score(
            composition=composition,
            reach_result=reach_result,
            cbam_result=cbam_result,
            has_simulation=False,
            has_supplier_info=False,
        )

        out = {
            "composition": composition,
            "reach": reach_result,
            "cbam": cbam_result,
            "dpp": dpp_result,
        }
        print(json.dumps(out, indent=2, default=str))
        return 0

    return asyncio.run(_run())


def cmd_generate(args):
    """Generate candidate compositions."""
    async def _run():
        from src.generative.engine import GenerativeEngine

        engine = GenerativeEngine()

        constraints = {}
        if args.target:
            constraints = json.loads(args.target)

        excluded = constraints.get("excluded_ingredients")
        required = constraints.get("required_ingredients")

        if args.engine == "gan":
            result = await engine.generate_candidates(
                num_candidates=args.count,
                excluded_ingredients=excluded,
                required_ingredients=required,
            )
        else:
            # Full pipeline: GAN → Diffusion refinement
            result = await engine.full_pipeline(
                num_candidates=args.count,
                refine_top_k=min(args.count, 10),
            )

        print(json.dumps(result, indent=2, default=str))
        return 0

    return asyncio.run(_run())


def cmd_health(args):
    """Check system health."""
    from src.physics.dispatcher import SimulationDispatcher
    from src.physics.enums import MaterialDomain, SimulationTier

    status = {"status": "healthy", "components": {}}

    # Check dispatcher
    try:
        dispatcher = SimulationDispatcher()
        _register_all(dispatcher)
        registered = {}
        for domain in [d.value for d in MaterialDomain]:
            tiers = dispatcher.get_available_tiers(domain)
            if tiers:
                registered[domain] = tiers
        status["components"]["dispatcher"] = {
            "status": "ok",
            "registered_tiers": registered,
        }
    except Exception as e:
        status["components"]["dispatcher"] = {"status": "error", "error": str(e)}
        status["status"] = "degraded"

    # Check regulatory
    try:
        from src.regulatory.knowledge_base import RegulatoryKnowledgeBase
        RegulatoryKnowledgeBase()
        status["components"]["regulatory"] = {"status": "ok"}
    except Exception as e:
        status["components"]["regulatory"] = {"status": "error", "error": str(e)}

    # Check generative
    try:
        from src.generative.engine import GenerativeEngine
        GenerativeEngine()
        status["components"]["generative"] = {"status": "ok"}
    except Exception as e:
        status["components"]["generative"] = {"status": "error", "error": str(e)}

    # Check MAS
    try:
        from src.mas.registry import AgentRegistry
        AgentRegistry()
        status["components"]["mas"] = {"status": "ok"}
    except Exception as e:
        status["components"]["mas"] = {"status": "error", "error": str(e)}

    print(json.dumps(status, indent=2))
    return 0


def _register_all(dispatcher):
    """Register all available tiers with the dispatcher."""
    tier_imports = [
        ("src.physics.tiers.pinns", "PINNsTier"),
        ("src.physics.tiers.group_contribution.van_krevelen", "VanKrevelenTier"),
        ("src.physics.tiers.group_contribution.bicerano", "BiceranoTier"),
        ("src.physics.tiers.group_contribution.mixing_rules", "MixingRulesTier"),
        ("src.physics.tiers.group_contribution.empirical", "EmpiricalTier"),
        ("src.physics.tiers.detailed.lammps_runner", "LAMMPSTier"),
        ("src.physics.tiers.detailed.dft_runner", "DFTTier"),
        ("src.physics.tiers.detailed.calphad_runner", "CALPHADTier"),
        ("src.physics.tiers.detailed.thermochem", "ThermochemTier"),
    ]
    for module_path, class_name in tier_imports:
        try:
            import importlib
            mod = importlib.import_module(module_path)
            cls = getattr(mod, class_name)
            tier = cls()
            for domain in tier.supported_domains:
                dispatcher.register_tier(tier.tier_name, domain, tier)
        except Exception:
            pass


def main():
    parser = argparse.ArgumentParser(
        prog="autoresearch",
        description="Physics simulation backend CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # simulate
    p_sim = sub.add_parser("simulate", help="Run a physics simulation")
    p_sim.add_argument("--composition", "-c", required=True,
                       help='JSON composition, e.g. \'{"Polyethylene":60,"Polypropylene":40}\'')
    p_sim.add_argument("--domain", "-d", default="polymer",
                       choices=["polymer", "inorganic", "alloy", "ceramic"])
    p_sim.add_argument("--tier", "-t", default="auto",
                       choices=["auto", "pinns", "group_contribution", "detailed"])
    p_sim.add_argument("--accuracy", "-a", default="standard",
                       choices=["screening", "standard", "high"])
    p_sim.add_argument("--properties", "-p", nargs="*",
                       default=["density", "glass_transition_temperature", "elastic_modulus"],
                       help="Properties to compute")
    p_sim.add_argument("--timeout", type=float, default=300,
                       help="Timeout in seconds (default: 300)")
    p_sim.set_defaults(func=cmd_simulate)

    # backends
    p_back = sub.add_parser("backends", help="List available simulation backends")
    p_back.set_defaults(func=cmd_backends)

    # regulatory
    p_reg = sub.add_parser("regulatory", help="Check regulatory compliance")
    p_reg.add_argument("--composition", "-c", required=True,
                       help='JSON composition')
    p_reg.set_defaults(func=cmd_regulatory)

    # generate
    p_gen = sub.add_parser("generate", help="Generate candidate compositions")
    p_gen.add_argument("--domain", "-d", default="polymer",
                       choices=["polymer", "inorganic", "alloy", "ceramic"])
    p_gen.add_argument("--engine", "-e", default="gan",
                       choices=["gan", "diffusion"])
    p_gen.add_argument("--target", "-t", default=None,
                       help='JSON target properties')
    p_gen.add_argument("--count", "-n", type=int, default=100,
                       help="Number of candidates to generate")
    p_gen.set_defaults(func=cmd_generate)

    # health
    p_health = sub.add_parser("health", help="Check system health")
    p_health.set_defaults(func=cmd_health)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
