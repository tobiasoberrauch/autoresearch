#!/usr/bin/env python3
"""CLI for the physics simulation backend.

Usage:
    uv run cli.py simulate --composition '{"Polyethylene":60,"Polypropylene":40}' --domain polymer
    uv run cli.py simulate --composition '{"Fe":70,"Cr":20,"Ni":10}' --domain alloy --tier detailed
    uv run cli.py backends
    uv run cli.py regulatory --composition '{"Polyethylene":60,"Polypropylene":40}'
    uv run cli.py generate --domain polymer --engine gan
    uv run cli.py generate --domain polymer --engine gan --simulate --export candidates.csv
    uv run cli.py health
    uv run cli.py ingredients create --file ingredients.csv
    uv run cli.py ingredients add "Polyethylene" --category polymer --cas 9002-88-4
    uv run cli.py ingredients list --category polymer
    uv run cli.py ingredients remove "Polyethylene"
    uv run cli.py data import --file formulations.csv --domain polymer
    uv run cli.py data use-db --domain polymer
    uv run cli.py data stats
    uv run cli.py train --epochs 200 --batch-size 64 --lr 0.0001 --domain polymer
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

        # CLI --exclude / --require override JSON constraints
        excluded = list(args.exclude) if args.exclude else constraints.get("excluded_ingredients")
        required = list(args.require) if args.require else constraints.get("required_ingredients")

        # If a model path is provided, recreate engine with it
        if args.model:
            engine = GenerativeEngine(model_path=args.model)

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

        # Optionally simulate each candidate through physics backend
        if args.simulate:
            from src.physics.worker import PhysicsSimulationWorker
            worker = PhysicsSimulationWorker()
            candidates = result.get("candidates", result if isinstance(result, list) else [])
            for idx, candidate in enumerate(candidates):
                composition = candidate.get("composition", candidate)
                try:
                    job = await worker.submit(
                        composition=composition,
                        material_domain=args.domain,
                    )
                    sim_result = await worker.wait_for_result(job.id, timeout=120)
                    candidate["simulation"] = {
                        "status": sim_result.status,
                        "results": sim_result.results,
                    }
                except Exception as e:
                    candidate["simulation"] = {"status": "error", "error": str(e)}

        # Optionally export to CSV
        if args.export:
            import pandas as pd
            candidates = result.get("candidates", result if isinstance(result, list) else [])
            df = pd.json_normalize(candidates)
            df.to_csv(args.export, index=False)
            print(f"Exported {len(df)} candidates to {args.export}")
            return 0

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


# ---------------------------------------------------------------------------
# ingredients subcommand (T008-T012)
# ---------------------------------------------------------------------------

def cmd_ingredients(args):
    if args.ingredients_command == 'create':
        return cmd_ingredients_create(args)
    elif args.ingredients_command == 'add':
        return cmd_ingredients_add(args)
    elif args.ingredients_command == 'list':
        return cmd_ingredients_list(args)
    elif args.ingredients_command == 'remove':
        return cmd_ingredients_remove(args)


def cmd_ingredients_create(args):
    async def _run():
        from src.services.ingredient_service import IngredientService
        svc = IngredientService()
        result = await svc.create_from_csv(args.file)
        if "error" in result:
            print(f"Error: {result['error']}")
            return 1
        print(f"Imported {result['imported']} ingredients")
        if result['skipped']:
            print(f"Skipped {len(result['skipped'])} duplicates: {', '.join(result['skipped'])}")
        return 0
    return asyncio.run(_run())


def cmd_ingredients_add(args):
    async def _run():
        from src.services.ingredient_service import IngredientService
        svc = IngredientService()
        result = await svc.add(args.name, args.category, args.cas)
        if result.get("duplicate"):
            print(f"Warning: {result['error']}")
            return 1
        print(f"Added: {result['name']} ({result['category']})")
        return 0
    return asyncio.run(_run())


def cmd_ingredients_list(args):
    async def _run():
        from src.services.ingredient_service import IngredientService
        svc = IngredientService()
        ingredients = await svc.list_all(args.category)
        if not ingredients:
            print("No ingredients found.")
            return 0
        print(f"{'Name':<30} {'Category':<20} {'CAS'}")
        print("-" * 65)
        for i in ingredients:
            cas = i['cas_number'] or ''
            print(f"{i['name']:<30} {i['category']:<20} {cas}")
        print(f"\n{len(ingredients)} total")
        return 0
    return asyncio.run(_run())


def cmd_ingredients_remove(args):
    async def _run():
        from src.services.ingredient_service import IngredientService
        svc = IngredientService()
        result = await svc.remove(args.name)
        if "error" in result:
            print(f"Error: {result['error']}")
            return 1
        print(f"Removed: {result['removed']}")
        if result['affected_formulations'] > 0:
            print(f"Warning: {result['affected_formulations']} formulations reference this ingredient")
        return 0
    return asyncio.run(_run())


# ---------------------------------------------------------------------------
# data subcommand (T013-T017)
# ---------------------------------------------------------------------------

def cmd_data(args):
    if args.data_command == 'import':
        return cmd_data_import(args)
    elif args.data_command == 'use-db':
        return cmd_data_use_db(args)
    elif args.data_command == 'stats':
        return cmd_data_stats(args)


def cmd_data_import(args):
    async def _run():
        from src.services.formulation_import import FormulationImportService
        svc = FormulationImportService()
        result = await svc.import_file(args.file, args.domain, args.tolerance)
        if "error" in result:
            print(f"Error: {result['error']}")
            return 1
        print(f"Import complete:")
        print(f"  Total rows: {result['total_rows']}")
        print(f"  Imported:   {result['imported']}")
        print(f"  Skipped:    {result['skipped']}")
        if result.get('skipped_details'):
            for s in result['skipped_details'][:5]:
                print(f"    Row {s['row']}: {s['reason']}")
        if result.get('auto_added_ingredients'):
            print(f"  Auto-added ingredients: {len(result['auto_added_ingredients'])} (unknown category)")
            for name in result['auto_added_ingredients']:
                print(f"    - {name}")
        return 0
    return asyncio.run(_run())


def cmd_data_use_db(args):
    async def _run():
        from src.services.formulation_import import FormulationImportService
        svc = FormulationImportService()
        stats = await svc.get_stats(args.domain)
        total = stats.get('total_formulations', 0)
        print(f"Found {total} formulations in database (domain: {args.domain or 'all'})")
        if total > 0:
            print("Ready for training.")
        else:
            print("No formulations found. Import with: cli.py data import --file formulations.csv")
        return 0
    return asyncio.run(_run())


def cmd_data_stats(args):
    async def _run():
        from src.services.formulation_import import FormulationImportService
        svc = FormulationImportService()
        stats = await svc.get_stats()
        total = stats.get('total_formulations', 0)
        if total == 0:
            print(stats.get('message', 'No training data.'))
            return 0
        print("Training Data Summary:")
        print(f"  Total formulations: {total}")
        print(f"  Unique ingredients: {stats.get('unique_ingredients', 0)}")
        print(f"  Domain: {stats.get('domain', 'all')}")
        top = stats.get('top_ingredients', [])
        if top:
            print(f"\n  Top ingredients by frequency:")
            for ing in top:
                print(f"    {ing['name']:<30} {ing['frequency_pct']}% of formulations")
        return 0
    return asyncio.run(_run())


# ---------------------------------------------------------------------------
# train subcommand (T018-T023)
# ---------------------------------------------------------------------------

def cmd_train(args):
    async def _run():
        from src.services.training_service import TrainingService
        svc = TrainingService()

        def progress(epoch, total, c_loss, g_loss):
            print(f"  Epoch {epoch:>4}/{total}  critic_loss: {c_loss:.4f}  gen_loss: {g_loss:.4f}")

        print(f"Loading training data...")
        result = await svc.train(
            epochs=args.epochs,
            batch_size=args.batch_size,
            lr=args.lr,
            domain=args.domain,
            resume=args.resume,
            output_path=args.output,
            progress_callback=progress,
        )

        if "error" in result:
            print(f"Error: {result['error']}")
            return 1

        status = result['status']
        if status == 'completed':
            print(f"\nTraining complete in {result.get('elapsed_seconds', 0)}s")
            print(f"Model saved: {result['model_path']}")
            print(f"Training run ID: {result['training_run_id']}")
        elif status == 'interrupted':
            print(f"\n{result['message']}")
        else:
            print(f"\nTraining failed: {result.get('error', 'unknown')}")
            return 1
        return 0
    return asyncio.run(_run())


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
    _F = argparse.RawDescriptionHelpFormatter

    parser = argparse.ArgumentParser(
        prog="autoresearch",
        description="Material discovery CLI — simulation, GAN training, and candidate generation",
        formatter_class=_F,
        epilog="Workflow: ingredients create → data import → train → generate --simulate --export",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # simulate
    p_sim = sub.add_parser("simulate", help="Run a physics simulation",
        formatter_class=_F,
        epilog='Examples:\n'
               '  uv run cli.py simulate -c \'{"Natural Rubber":60,"Carbon Black N330":25,"ZnO":5,"Sulfur":10}\' -d polymer\n'
               '  uv run cli.py simulate -c \'{"Fe":70,"Cr":20,"Ni":10}\' -d alloy --tier detailed\n'
               '  uv run cli.py simulate -c \'{"SiO2":60,"Al2O3":40}\' -d ceramic -a high')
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
    p_back = sub.add_parser("backends", help="List available simulation backends",
        epilog="Shows all registered simulation tiers (PINNs, Group Contribution, Detailed) per domain.")
    p_back.set_defaults(func=cmd_backends)

    # regulatory
    p_reg = sub.add_parser("regulatory", help="Check regulatory compliance",
        formatter_class=_F,
        epilog='Examples:\n'
               '  uv run cli.py regulatory -c \'{"Natural Rubber":60,"Carbon Black N330":25,"ZnO":5,"Sulfur":10}\'\n'
               '\nChecks REACH 2.0 SVHC, CBAM carbon footprint, and Digital Product Passport readiness.')
    p_reg.add_argument("--composition", "-c", required=True,
                       help='JSON composition')
    p_reg.set_defaults(func=cmd_regulatory)

    # generate
    p_gen = sub.add_parser("generate", help="Generate candidate compositions",
        formatter_class=_F,
        epilog='Examples:\n'
               '  uv run cli.py generate -n 50\n'
               '  uv run cli.py generate -n 50 --model models/gan/polymer_200ep.pt\n'
               '  uv run cli.py generate -n 50 --require "Natural Rubber" --exclude "FKM"\n'
               '  uv run cli.py generate -n 50 --simulate --export results.csv')
    p_gen.add_argument("--domain", "-d", default="polymer",
                       choices=["polymer", "inorganic", "alloy", "ceramic"])
    p_gen.add_argument("--engine", "-e", default="gan",
                       choices=["gan", "diffusion"])
    p_gen.add_argument("--target", "-t", default=None,
                       help='JSON target properties')
    p_gen.add_argument("--count", "-n", type=int, default=100,
                       help="Number of candidates to generate (default: 100)")
    p_gen.add_argument("--model", default=None,
                       help="Path to a trained .pt model (default: latest from DB)")
    p_gen.add_argument("--simulate", action="store_true",
                       help="Run each candidate through physics simulation")
    p_gen.add_argument("--export", default=None,
                       help="Export candidates to CSV file")
    p_gen.add_argument("--exclude", action="append", default=None,
                       help="Ingredient to exclude (repeatable)")
    p_gen.add_argument("--require", action="append", default=None,
                       help="Ingredient to require (repeatable)")
    p_gen.set_defaults(func=cmd_generate)

    # health
    p_health = sub.add_parser("health", help="Check system health",
        epilog="Reports status of dispatcher, regulatory, generative, and MAS components.")
    p_health.set_defaults(func=cmd_health)

    # ingredients
    p_ing = sub.add_parser("ingredients", help="Manage ingredient vocabulary",
        formatter_class=_F,
        epilog='Examples:\n'
               '  uv run cli.py ingredients create --file ingredients.csv\n'
               '  uv run cli.py ingredients add "Natural Rubber" --category base_polymer --cas 9006-04-6\n'
               '  uv run cli.py ingredients list --category filler\n'
               '  uv run cli.py ingredients remove "FKM"')
    ing_sub = p_ing.add_subparsers(dest="ingredients_command", required=True)

    p_ing_create = ing_sub.add_parser("create",
        help="Import ingredients from CSV (columns: name, category, cas_number)")
    p_ing_create.add_argument("--file", required=True,
        help="Path to CSV file with name,category,cas_number columns")

    p_ing_add = ing_sub.add_parser("add", help="Add a single ingredient")
    p_ing_add.add_argument("name", help="Ingredient name")
    p_ing_add.add_argument("--category", required=True,
        help="Category (e.g. base_polymer, filler, curing_agent, additive, plasticizer)")
    p_ing_add.add_argument("--cas", default=None, help="CAS registry number")

    p_ing_list = ing_sub.add_parser("list", help="List all ingredients")
    p_ing_list.add_argument("--category", default=None, help="Filter by category")

    p_ing_remove = ing_sub.add_parser("remove", help="Remove an ingredient by name")
    p_ing_remove.add_argument("name", help="Ingredient name to remove")

    p_ing.set_defaults(func=cmd_ingredients)

    # data
    p_data = sub.add_parser("data", help="Manage training data",
        formatter_class=_F,
        epilog='Examples:\n'
               '  uv run cli.py data import --file formulations.csv --domain polymer\n'
               '  uv run cli.py data use-db --domain polymer\n'
               '  uv run cli.py data stats\n'
               '\nCSV format: wide-format where column headers are ingredient names\n'
               'and values are percentages (must sum to ~100%).')
    data_sub = p_data.add_subparsers(dest="data_command", required=True)

    p_data_import = data_sub.add_parser("import",
        help="Import formulations from wide-format CSV")
    p_data_import.add_argument("--file", required=True,
        help="Path to wide-format CSV (columns=ingredients, values=percentages)")
    p_data_import.add_argument("--domain", default=None,
        help="Material domain metadata (default: general)")
    p_data_import.add_argument("--tolerance", type=float, default=5.0,
        help="Percentage sum tolerance from 100%% (default: 5.0)")

    p_data_usedb = data_sub.add_parser("use-db",
        help="Check existing DB formulations available for training")
    p_data_usedb.add_argument("--domain", default=None, help="Filter by domain")

    p_data_stats = data_sub.add_parser("stats",
        help="Show training data statistics (counts, top ingredients, ranges)")

    p_data.set_defaults(func=cmd_data)

    # train
    p_train = sub.add_parser("train", help="Train the WGAN-GP model",
        formatter_class=_F,
        epilog='Examples:\n'
               '  uv run cli.py train --epochs 200 --domain polymer\n'
               '  uv run cli.py train --resume --epochs 100\n'
               '  uv run cli.py train --epochs 50 --batch-size 64 --lr 0.0002\n'
               '\nRequires at least 50 imported formulations. Model saved to models/gan/.')
    p_train.add_argument("--epochs", type=int, default=100,
                         help="Number of training epochs (default: 100)")
    p_train.add_argument("--batch-size", type=int, default=32,
                         help="Training batch size (default: 32)")
    p_train.add_argument("--lr", type=float, default=1e-4,
                         help="Learning rate (default: 1e-4)")
    p_train.add_argument("--domain", default=None,
                         help="Train on formulations from this domain only")
    p_train.add_argument("--resume", action="store_true",
                         help="Resume from latest checkpoint for this domain")
    p_train.add_argument("--output", default=None,
                         help="Custom output path for trained model weights")
    p_train.set_defaults(func=cmd_train)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
