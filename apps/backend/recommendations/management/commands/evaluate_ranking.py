from argparse import ArgumentParser
from collections.abc import Sequence
from dataclasses import asdict
from functools import partial
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from core.reports import write_json
from recommendations.models import ScoringConfig
from services.evaluation import baseline, bootstrap, context, holdouts
from services.evaluation.dataset import Dataset, DatasetError, load, selection_dataset
from services.evaluation.metrics import METRICS
from services.evaluation.runner import (
    DEFAULT_TOLERANCE,
    GOAL_CONFIDENCE,
    ConfigError,
    ConfigSpec,
    Report,
    Verdict,
    active_config,
    compare,
    evaluate,
    file_config,
    stored_config,
    uncertainty,
)


class Command(BaseCommand):
    help = (
        "Evaluate scoring configurations on a benchmark dataset (Precision@5/10, Recall@10, "
        "MRR, NDCG@10). The first configuration is the baseline. Changes no stored data."
    )

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument(
            "--config",
            action="append",
            default=[],
            metavar="VERSION",
            help="Stored configuration version (repeatable). Default: the active one.",
        )
        parser.add_argument(
            "--config-file",
            action="append",
            default=[],
            metavar="PATH",
            help="Unsaved configuration: JSON with weights and params (repeatable). "
            "Evaluated after the stored versions.",
        )
        parser.add_argument(
            "--dataset",
            metavar="PATH",
            help="Default: the selection benchmark (benchmark-v2 once it holds a judged real "
            "developer, otherwise personas-v2).",
        )
        parser.add_argument("--json", metavar="OUT", help="Also write the full report here.")
        parser.add_argument(
            "--require-improvement",
            action="store_true",
            help="Exit non-zero unless every configuration after the first improves on it.",
        )
        parser.add_argument("--tolerance", type=float, default=DEFAULT_TOLERANCE)
        parser.add_argument(
            "--min-score",
            type=float,
            help="Override every configuration's minimum score. Default: each configuration's "
            "own min_score, else RECOMMENDATION_MIN_SCORE.",
        )
        parser.add_argument("--top-n", type=int, help="Default: RECOMMENDATIONS_TOP_N.")
        parser.add_argument(
            "--resamples",
            type=int,
            default=bootstrap.DEFAULT_RESAMPLES,
            help="Bootstrap resamples for each comparison's interval.",
        )
        parser.add_argument(
            "--seed",
            type=int,
            default=bootstrap.DEFAULT_SEED,
            help="Bootstrap seed; the same seed always gives the same intervals.",
        )
        parser.add_argument(
            "--write-baseline",
            action="store_true",
            help="Rewrite evaluation/baselines.json from the stored configurations (all of "
            "them unless --config is given), with the pinned min score and top N. Without "
            "--dataset: benchmark-v1, personas-v2, every recorded dataset and the selection "
            "benchmark. "
            "Configurations not evaluated keep their recorded values.",
        )

        parser.add_argument(
            "--signals",
            action="store_true",
            help="Also leave out one signal of the first configuration after the other, to see "
            "which ones this dataset can judge.",
        )
        parser.add_argument(
            "--goal-confidence",
            type=float,
            help="What a learning goal counts for, for every configuration of this run. Default: "
            f"{GOAL_CONFIDENCE:.2f}, whatever LEARNING_GOAL_CONFIDENCE is.",
        )
        parser.add_argument(
            "--record-holdout",
            action="store_true",
            help="Use the holdout given with --dataset: compares exactly two stored --config, the "
            "active one first, and records the result. A holdout counts for one configuration.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        recording = options["record_holdout"]
        pinned = options["write_baseline"] or recording
        resamples, seed = options["resamples"], options["seed"]
        if resamples < 1:
            raise CommandError("--resamples must be at least 1.")
        if options["top_n"] is not None and options["top_n"] < 1:
            raise CommandError("--top-n must be at least 1.")
        goal_confidence = options["goal_confidence"]
        if goal_confidence is None:
            goal_confidence = GOAL_CONFIDENCE
        if not 0 <= goal_confidence <= 1:
            raise CommandError("--goal-confidence must be between 0 and 1.")
        try:
            if options["dataset"]:
                paths = [Path(options["dataset"])]
            elif pinned:
                paths = baseline.default_datasets()
            else:
                paths = [selection_dataset()]
            datasets = [load(path) for path in paths]
            specs = self._specs(options)
            for path, dataset in zip(paths, datasets, strict=True):
                note = holdouts.check(dataset.name, specs, recording=recording)
                if pinned:
                    baseline.check_source(path, dataset.name)
                if note:
                    self.stdout.write(note)
        except (DatasetError, ConfigError, holdouts.HoldoutError) as exc:
            raise CommandError(str(exc)) from exc
        except baseline.BaselineError as exc:
            what = "Holdout not used" if recording else "Baseline not written"
            raise CommandError(f"{what}: {exc}") from exc
        override = options["min_score"] is not None
        min_score = options["min_score"]
        if min_score is None:
            min_score = baseline.MIN_SCORE if pinned else settings.RECOMMENDATION_MIN_SCORE
        top_n = options["top_n"]
        if top_n is None:
            top_n = baseline.TOP_N if pinned else settings.RECOMMENDATIONS_TOP_N

        everything: list[Report] = []
        verdicts: list[Verdict] = []
        comparisons: list[dict[str, Any]] = []
        orders: list[dict[str, Any]] = []
        effects: list[dict[str, Any]] = []
        for index, dataset in enumerate(datasets):
            if index:
                self.stdout.write("")
            run = partial(
                evaluate,
                dataset,
                min_score=min_score,
                top_n=top_n,
                override=override,
                goal_confidence=goal_confidence,
            )
            reports = [run(spec) for spec in specs]
            if recording:  # before anything is shown: a result that was seen is a used holdout
                holdouts.record(specs, reports)
            simple = context.simple_orders(dataset, specs[0].params["tech_sources"])
            orders.append({"dataset": dataset.name, "orders": simple})
            self._print(dataset, reports, simple)
            found = compare(reports[0], reports[1:], options["tolerance"])
            prefix = f"{dataset.name}: " if len(datasets) > 1 else ""
            for verdict in found:
                result = "improvement" if verdict.improvement else "not an improvement"
                self.stdout.write(f"{prefix}{verdict.config}: {result} over {reports[0].config}")
                for failure in verdict.failures:
                    self.stdout.write(f"  - {failure}")
            for report in reports[1:]:
                intervals = uncertainty(reports[0], report, resamples=resamples, seed=seed)
                self._print_uncertainty(reports[0].config, report, intervals, resamples, seed)
                comparisons.append(
                    {
                        "dataset": dataset.name,
                        "baseline": reports[0].config,
                        "config": report.config,
                        "resamples": resamples,
                        "seed": seed,
                        "metrics": {name: i.as_dict() for name, i in intervals.items()},
                    }
                )
            if options["signals"]:
                found_effects = context.signal_effects(specs[0], reports[0], run)
                self._print_effects(specs[0].label, len(dataset.developers), found_effects)
                effects.append(
                    {
                        "dataset": dataset.name,
                        "config": specs[0].label,
                        "signals": [asdict(effect) for effect in found_effects],
                    }
                )
            everything += reports
            verdicts += found

        if options["json"]:
            out = options["json"]
            body = {
                "reports": [r.as_dict() for r in everything],
                "comparisons": comparisons,
                "simple_orders": orders,
                "signal_effects": effects,
            }
            write_json(out, body, what="Report")
            self.stdout.write(f"Report written to {out}")
        if options["write_baseline"]:
            try:
                baseline.write(everything)
            except baseline.BaselineError as exc:
                raise CommandError(f"Baseline not written: {exc}") from exc
            self.stdout.write(
                f"Baseline written to {baseline.BASELINES} ({', '.join(d.name for d in datasets)})"
            )

        if recording:
            missing = holdouts.missing_use(specs[1], specs[0])
            self.stdout.write(
                f"Holdout use recorded in {holdouts.USES}: {'not passed' if missing else 'passed'}."
            )
        if options["require_improvement"]:
            if not verdicts:
                raise CommandError("--require-improvement needs at least two configurations.")
            if not all(v.improvement for v in verdicts):
                raise CommandError("Not every configuration improves on the baseline.")

    def _specs(self, options: dict[str, Any]) -> list[ConfigSpec]:
        versions: list[str] = options["config"]
        if options["record_holdout"] and (
            len(versions) != 2
            or not options["dataset"]
            or options["config_file"]
            or options["write_baseline"]
            or options["min_score"] is not None
            or options["top_n"] is not None
            or options["goal_confidence"] is not None
        ):
            raise ConfigError(
                "--record-holdout takes --dataset and exactly two --config, and no --config-file, "
                "--write-baseline, --min-score, --top-n or --goal-confidence."
            )
        if options["write_baseline"] and options["config_file"]:
            raise ConfigError("--write-baseline records stored configurations only.")
        if options["write_baseline"] and options["min_score"] is not None:
            raise ConfigError(
                "--write-baseline records each configuration's own minimum score; "
                "--min-score cannot be used with it."
            )
        if options["write_baseline"] and options["goal_confidence"] is not None:
            raise ConfigError(
                "--write-baseline records the pinned strength of learning goals; "
                "--goal-confidence cannot be used with it."
            )
        if options["write_baseline"] and not versions:
            versions = list(
                ScoringConfig.objects.order_by("created_at", "pk").values_list("version", flat=True)
            )
        specs = [stored_config(v) for v in versions]
        specs += [file_config(p) for p in options["config_file"]]
        return specs or [active_config()]

    def _print_uncertainty(
        self,
        baseline: str,
        report: Report,
        intervals: dict[str, bootstrap.Interval],
        resamples: int,
        seed: int,
    ) -> None:
        self.stdout.write(
            f"{report.config} vs {baseline} (paired bootstrap over developers, "
            f"{resamples} resamples, seed {seed})"
        )
        for name, i in intervals.items():
            mark = "  *" if i.marked else ""
            self.stdout.write(
                f"  {name:<13} {i.diff:+.4f}  [{i.low:+.4f}, {i.high:+.4f}]  "
                f"not better {i.not_better:6.1%}{mark}"
            )
        if any(i.too_few for i in intervals.values()):
            developers = next(iter(intervals.values())).developers
            self.stdout.write(
                f"  (too few developers to mark: {developers} < {bootstrap.MIN_MARKED_DEVELOPERS})"
            )
        else:
            self.stdout.write("  * the 95% interval excludes 0; unmarked = inconclusive, not zero")

    def _print_effects(
        self, config: str, developers: int, effects: Sequence[context.Effect]
    ) -> None:
        self.stdout.write(f"\n{config} without one signal (its weight set to 0)")
        for effect in effects:
            cells = "  ".join(f"{name} {diff:+.4f}" for name, diff in effect.differences.items())
            self.stdout.write(
                f"  {effect.signal:<14} {cells}  changes {effect.developers} of {developers}"
            )
        if silent := [effect.signal for effect in effects if not effect.developers]:
            self.stdout.write(f"  This dataset cannot judge: {', '.join(silent)}")

    def _print(
        self, dataset: Dataset, reports: list[Report], simple: dict[str, dict[str, float]]
    ) -> None:
        first = reports[0]
        self.stdout.write(
            f"Dataset {dataset.name}: {len(dataset.developers)} developers; top N {first.top_n}"
        )
        if any(dev.goals for dev in dataset.developers):
            self.stdout.write(f"  a learning goal counts for {first.goal_confidence:.2f}")
        for report in reports:
            source = "overridden" if report.min_score_overridden else "configuration or default"
            self.stdout.write(
                f"  {report.config}: min score {report.min_score} on {report.min_score_basis} "
                f"({source})"
            )
        self.stdout.write("")
        width = max(len(name) for name in (*(r.config for r in reports), *simple))
        self.stdout.write(f"{'config':<{width}}  " + "  ".join(f"{m:>17}" for m in METRICS))
        for report in reports:
            cells = []
            for name in METRICS:
                value = report.metrics[name]
                if report is first:
                    cells.append(f"{value:>17.4f}")
                else:
                    delta = value - first.metrics[name]
                    cells.append(f"{value:.4f} ({delta:+.4f})".rjust(17))
            self.stdout.write(f"{report.config:<{width}}  " + "  ".join(cells))
            for kind, means in report.subsets.items():
                label = f"  {kind} only"
                subset = "  ".join(f"{means[name]:>17.4f}" for name in METRICS)
                self.stdout.write(f"{label:<{width}}  {subset}")

        for name, order in simple.items():
            line = "  ".join(f"{order[metric]:>17.4f}" for metric in METRICS)
            self.stdout.write(f"{name:<{width}}  {line}")
        if context.SEARCH_RANK in simple and context.has_personas(dataset):
            self.stdout.write(
                "The search rank of invented developers was invented with their grades."
            )

        for index, dev in enumerate(first.developers):
            self.stdout.write(f"\n{dev.id}")
            for report in reports:
                result = report.developers[index]
                values = "  ".join(f"{m} {result.metrics[m]:.4f}" for m in METRICS)
                self.stdout.write(
                    f"  {report.config}: {values}  unjudged {result.unjudged}  "
                    f"ranked {result.ranked}"
                )
                for rank, (name, grade) in enumerate(result.top, start=1):
                    shown = "?" if grade is None else str(grade)
                    self.stdout.write(f"    {rank:>2}. {name} [{shown}]")
