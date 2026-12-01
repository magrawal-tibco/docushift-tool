"""Click CLI entrypoint for DocuShift.

The command tree mirrors the pipeline in docs/architecture.md and the surface
documented in docs/user-guide.md, and every declared command is built. Each stage
was wired up in its own phase (see docs/planning.md).

Exit codes follow one rule across the pipeline stages (user guide, "Exit
codes"): 1 for a selection that matched nothing, and 1 when a version (or a
`sync` row) failed. `reframe`, `sync`, `validate` and `csh validate` also exit 1
on a recorded error finding; `download`, `extract` and `convert` do not, because
their errors describe one file in a version that otherwise did its work.
"""

import csv
import json
from collections import Counter
from collections.abc import Callable
from pathlib import Path

import click
import requests
from rich.console import Console
from rich.markup import escape
from rich.table import Table

from docushift import __version__
from docushift.catalog import CatalogError, CatalogManager, MigrateStats
from docushift.config import ConfigManager
from docushift.discovery import DocsiteClient, DocsiteCrawler, DocsiteError, sitemap
from docushift.discovery.sitemap import SitemapCache
from docushift.models import MigrateDecision, ReleaseStatus, ScopeSource, SourceEngine, ZipSource
from docushift.reporting.findings import REGISTRY, FindingsRun, Severity, Stage
from docushift.state import StateStore
from docushift.utils import textfile
from docushift.utils.csvio import NotUtf8
from docushift.utils.slug import slugify, version_segment

# `emoji=False` tool-wide, because a finding is machine output and must survive
# the terminal byte for byte. Rich substitutes `:shortcode:` by default, so
# `palette.4.24.md:100:` printed as `palette.4.24.md💯` -- the line number gone,
# silently on a UTF-8 terminal and as a `UnicodeEncodeError` on a cp1252 one
# (`planning.md` Phase 17c). No call site in this tool writes a shortcode on
# purpose; paths and messages that happen to contain one are the only source.
console = Console(emoji=False)

DIR_PATH = click.Path(file_okay=False, path_type=Path)


def _no_selection(command: str) -> None:
    """Exits 1 for a selection that matched nothing -- `architecture.md` §7.4.

    Until Phase 7a every stage printed this and exited 0, which meant a typo in
    `--product` was indistinguishable from a clean run in any script that checked
    the status. Exit 1 here is "you asked for nothing"; a stage that ran exits 1
    only when a version failed (and `reframe`/`sync` on an error finding too).

    `--dry-run` is deliberately not exempt. A dry run over an empty selection is
    the same mistake, discovered one command earlier.
    """
    console.print(
        f"[yellow]No convert-eligible versions match this selection.[/yellow] "
        f"`docushift catalog list --eligible-only` shows what `{command}` can work on."
    )
    raise click.exceptions.Exit(1)


def _product_selectors() -> list:
    """--bu / --family / --product: the part of a selection that names products."""
    return [
        click.option("--bu", default=None, help="Restrict to a business unit (tibco | ibi)."),
        click.option("--family", default=None, help="Restrict to a product family."),
        click.option("--product", "product", default=None, help="Restrict to one product (slug or product_code)."),
    ]


def _with_options(func, options: list):
    """Applies `options` so that `--help` lists them in the order given."""
    for option in reversed(options):
        func = option(func)
    return func


def _scope_options(func):
    """Shared --bu / --family / --product / --version / --batch / --all selection options."""
    return _with_options(func, [
        click.option("--all", "select_all", is_flag=True, help="Apply to the whole catalog."),
        *_product_selectors(),
        click.option("--version", default=None, help="Restrict to a single version."),
        click.option(
            "--batch",
            default=None,
            help="Restrict to versions tagged with this convert_batch label, e.g. poc-1.",
        ),
    ])


def _product_options(func):
    """--bu / --family / --product alone, for a command that lists products' rows."""
    return _with_options(func, _product_selectors())


def _target_options(target_help: str = "Synced workspace to read."):
    """The target and three selectors `validate` takes, shared with the three `csh`
    subcommands. Only the target's help line differs between them."""
    return lambda func: _with_options(func, [
        click.option("--target-dir", type=DIR_PATH, required=True, help=target_help),
        click.option("--product", "product", default=None,
                     help="Restrict to one product: catalog slug or published folder."),
        click.option("--version", default=None,
                     help="Restrict to one version (10.4.0 or 10-4-0)."),
        click.option("--doc-class", "doc_class", default=None,
                     help="Restrict to one doc-class folder."),
    ])


def _input_options(input_dir: Path | None, output_dir: Path | None, product, version) -> None:
    """The `--input` rules `convert` and `reframe` share (Phase 34, R12-18)."""
    if (input_dir is None) != (output_dir is None):
        raise click.ClickException("--input and --output are used together, or not at all.")
    if input_dir is not None and not (product and version):
        raise click.ClickException("--input needs --product and --version to name the catalog row.")


def _run_rows(pairs, input_dir: Path | None, one: Callable, many: Callable, stats_type,
              on_result: Callable):
    """The one `--input` row, or the whole selection, as a stats object.

    `--input` names a single catalog row by `--product` and `--version`, so its
    selection is that row; `one` runs it, `many` runs everything else.
    """
    if input_dir is None:
        return many()
    found, ver = pairs[0]
    result = one(found, ver)
    stats = stats_type(results=[result])
    on_result(result)
    return stats


class _LongPathsOff(click.ClickException):
    """Exit 2: the machine cannot be trusted to see every file (Phase 46)."""

    exit_code = 2


def _require_long_paths(cfg: ConfigManager) -> None:
    """Stops a command that reads or writes workspace trees when long paths are off."""
    from docushift.utils.longpath import LONG_PATHS_OFF, long_paths_enabled

    if not long_paths_enabled(cfg.cache_dir):
        raise _LongPathsOff(LONG_PATHS_OFF)


class _DocuShiftGroup(click.Group):
    """The top-level group: turns a `CatalogError` from any command into `Error: ...`.

    `CatalogManager.load()` raises one for a version row whose product row is
    missing, and `save()` for a CSV held open in Excel -- the case the user guide
    documents. Wrapping each call site missed six commands, which ended in a
    traceback (Phase 34, R12-03); catching it once here reaches every command,
    including the next one written. The per-site catches that remain are
    harmless: they raise the same `ClickException` this would.
    """

    def invoke(self, ctx: click.Context):
        try:
            return super().invoke(ctx)
        # `NotUtf8` too (X2-04): a config file in neither UTF-8 nor Windows-1252
        # names itself and the fix, which a traceback did not.
        except (CatalogError, NotUtf8) as exc:
            raise click.ClickException(str(exc)) from exc


@click.group(cls=_DocuShiftGroup)
@click.version_option(__version__, prog_name="docushift")
@click.option(
    "--root",
    type=DIR_PATH,
    default=None,
    help="Project root holding config/, cache/, and output/. Defaults to the current directory.",
)
@click.option(
    "--locale",
    default=None,
    metavar="LOCALE",
    help="Run for one language build, e.g. ja-jp (Phase 57). Defaults to publishing.yaml's "
         "primary_locale. A localized run converts only that language's roots, keeps its own "
         "cache/state-<locale>.db and publishes into the shared loc- tree.",
)
@click.pass_context
def main(ctx: click.Context, root: Path | None, locale: str | None) -> None:
    """DocuShift: TIBCO & ibi documentation migration pipeline (docs.tibco.com -> AEM GFM)."""
    ctx.ensure_object(dict)
    config = ConfigManager(root_dir=root)
    if locale and slugify(locale) != slugify(config.locale):
        config = ConfigManager(root_dir=root, locale=slugify(locale))
    ctx.obj["config"] = config


def _primary_only(ctx: click.Context, what: str) -> None:
    """Refuses a command a localized run has no use for (Phase 57).

    The catalog CSVs are the English view, and merging is not built for
    localized trees: every one measured is IBI, which publishes unmerged.
    """
    cfg: ConfigManager = ctx.obj["config"]
    if not cfg.is_primary_locale():
        raise click.UsageError(
            f"{what} runs for the primary locale only; drop --locale {cfg.locale}."
        )


# ---------------------------------------------------------------------------
# Catalog (Phases 2-3)
# ---------------------------------------------------------------------------


@main.group()
@click.pass_context
def catalog(ctx: click.Context) -> None:
    """Discover, inspect, and edit config/products.csv and config/versions.csv."""
    _primary_only(ctx, "catalog")


def _status_cell(ver) -> str:
    """One version's lifecycle status, rendered for a table.

    `unknown` prints blank rather than as a word: it is the majority state and it
    means the report is silent, which is not a finding. Only `retired` is coloured,
    because only `retired` stops the version converting.
    """
    if ver.release_status is ReleaseStatus.UNKNOWN:
        return ""
    if ver.release_status is ReleaseStatus.RETIRED:
        return f"[red]retired[/red]{f' {ver.retirement_date}' if ver.retirement_date else ''}"
    return f"[dim]{ver.release_status}[/dim]"


def _eligible_cell(ver) -> str:
    """`convert_eligible`, annotated where the migration verdict disagrees with it.

    Folded into the eligibility cell rather than given a column of its own: at nine
    columns this table stops fitting an 80-column terminal and starts eliding its
    own headers, and the verdict is only ever read *against* eligibility anyway.

    A silent export prints nothing extra -- `unknown` is 36% of the catalog and
    means nobody has decided, which is not news. A verdict agreeing with the flag
    prints nothing either, for the same reason. Only the 458-row disagreement earns
    ink, because it is the one state in this column that asks the reader to act.
    """
    label = "yes" if ver.convert_eligible else "no"
    decision = ver.migrate_decision
    if decision is MigrateDecision.UNKNOWN:
        return label
    wants = decision is MigrateDecision.MIGRATE
    if wants == ver.convert_eligible:
        return label
    return f"{label} [yellow]({decision})[/yellow]"


def _catalog_manager(ctx: click.Context) -> CatalogManager:
    cfg: ConfigManager = ctx.obj["config"]
    return CatalogManager(cfg.products_path, cfg.versions_path, cfg.state_store(), config=cfg)


def _refresh_status(manager: CatalogManager) -> None:
    """Rewrites `versions.csv`'s status columns after a stage that does not otherwise save.

    Phase 38. A sheet held open in Excel is a warning, never a failure: the stage's
    work is done, and the columns describe it on the next save that succeeds.
    """
    try:
        manager.save()
    except CatalogError as exc:
        console.print(
            f"[yellow]The status columns in versions.csv were not refreshed: {exc} "
            f"`docushift catalog refresh` updates them.[/yellow]"
        )


@catalog.command("refresh")
@click.pass_context
def catalog_refresh(ctx: click.Context) -> None:
    """Rewrite the tool's own columns from state.db and products.csv; nothing you typed changes.

    For after a stage could not refresh `_status` and the columns beside it, which
    is almost always the sheet being open in Excel at the end of the run.
    """
    manager = _catalog_manager(ctx)
    manager.save()
    counts = Counter(row.get("_status", "") for row in manager.status_rows())
    table = Table(title="versions.csv refreshed")
    table.add_column("_status")
    table.add_column("Versions", justify="right")
    for status, count in sorted(counts.items(), key=lambda item: (-item[1], item[0])):
        table.add_row(status or "-", str(count))
    console.print(table)


@catalog.command("fetch")
@_scope_options
@click.option("--include-archived/--no-include-archived", default=True, help="Also inventory archived versions.")
@click.option("--allow-deletes", is_flag=True, help="Permit removal of versions discovery no longer returns.")
@click.option("--dry-run", is_flag=True, help="Report the merge plan without writing the CSVs.")
@click.pass_context
def catalog_fetch(
    ctx: click.Context,
    bu,
    family,
    product,
    version,
    batch,
    select_all,
    include_archived,
    allow_deletes,
    dry_run,
) -> None:
    """Fetch from docs.tibco.com and 3-way merge into the catalog CSVs."""
    if version:
        # Discovery works a whole product at a time, and the merge reads "absent
        # from this fetch" as deleted. Honouring --version would make every other
        # version of the product look removed.
        raise click.ClickException("`catalog fetch` works per product; drop --version (try --product instead).")
    if not any([select_all, bu, family, product, batch]):
        # A bare `catalog fetch` crawls the whole A-to-Z list (700+ entries). Make
        # that an explicit choice rather than the default.
        raise click.ClickException("Choose a scope: --all, or one of --bu / --family / --product / --batch.")

    cfg: ConfigManager = ctx.obj["config"]
    manager = _catalog_manager(ctx)

    # --product, --batch and --family are resolved to crawl selectors up front so
    # the crawler can skip the per-product request entirely. Only --bu still costs
    # a full crawl, because the keyword rules infer a bu for a product the catalog
    # has never seen.
    #
    # --family joined them in Phase 32 and had to: discovery no longer assigns a
    # family, so filtering the crawl's *output* by one would now match nothing
    # whatever the user typed. A family is a fact the catalog holds, so it is read
    # from there -- which also makes `--family ems` three requests instead of 700.
    # The cost is that it can only reach products already catalogued, and an
    # unknown or empty family says so rather than crawling everything.
    selectors: set[str] | None = None
    try:
        if product:
            selectors = _selectors(manager, [product])
        if batch:
            tagged = {p.slug for p, _ in manager.iter_versions(batch=batch)}
            if not tagged:
                raise click.ClickException(f"No catalog versions are tagged with batch '{batch}'.")
            batch_selectors = _selectors(manager, tagged)
            selectors = batch_selectors if selectors is None else selectors & batch_selectors
        if family:
            wanted = family.strip().lower()
            in_family = {
                p.slug
                for p in manager.load().products.values()
                if p.family == wanted and (not bu or p.bu == bu.strip().lower())
            }
            if not in_family:
                raise click.ClickException(
                    f"No catalogued product is in family '{wanted}'"
                    f"{f' under bu {bu}' if bu else ''}. A family is assigned by hand "
                    f"(`catalog set --product <slug> --family {wanted}`), so a family "
                    f"with no products cannot be fetched into existence."
                )
            family_selectors = _selectors(manager, in_family)
            selectors = family_selectors if selectors is None else selectors & family_selectors
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc

    crawler = DocsiteCrawler(DocsiteClient(cfg.load_docsite()), cfg, include_archived=include_archived)

    with console.status("Fetching product list from docs.tibco.com...") as status:
        def on_progress(index: int, total: int, slug: str) -> None:
            status.update(f"[{index}/{total}] {slug}")

        result = crawler.discover(bu=bu, selectors=selectors, on_progress=on_progress)

    for error in result.errors:
        console.print(f"[red]![/red] {error}")
    if not result.products:
        message = "Discovery returned no products; the catalog was left untouched."
        if result.advertised_but_empty:
            # The one case where the generic advice below is wrong: the slug was
            # right and the docsite lists versions for it, so telling the user to
            # check the slug would send them after the wrong thing.
            message += (
                f" The A-to-Z index lists versions for {', '.join(result.advertised_but_empty)},"
                f" but discovery could not read any -- that is a defect here, not a bad selector."
            )
        elif selectors and not result.errors:
            # Almost always a code the A-to-Z list does not use as a slug, e.g.
            # `ems` is published as `tibco-enterprise-message-service`.
            message += (
                f" Nothing matched {', '.join(sorted(selectors))} -- if the product is not in the catalog yet,"
                f" pass its docs.tibco.com slug to --product."
            )
        raise click.ClickException(message)

    try:
        stats = manager.merge_fetch_results(
            result.products,
            allow_deletes=allow_deletes,
            dry_run=dry_run,
            archive_incomplete=set(result.archive_incomplete),
        )
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc

    findings = FindingsRun("catalog", batch=batch or "", store=None if dry_run else manager.state).start()
    if not dry_run:
        _record_discovery_metadata(manager, result)
    _record_catalog_findings(
        manager, findings, stats.products_fully_retired, scope_rules_conclusive=bool(select_all)
    )
    findings.finish()

    table = Table(title="Merge" + (" (dry run -- nothing written)" if dry_run else ""))
    table.add_column("Change")
    table.add_column("Count", justify="right")
    for label, count in stats.as_dict().items():
        if label in ("deletions_blocked", "versions_hand_added", "scope_rules_unmatched", "products_fully_retired"):
            continue
        table.add_row(label.replace("_", " "), str(count))
    console.print(table)

    _report_retirements(stats)

    if stats.versions_hand_added:
        console.print(
            f"[dim]Kept {len(stats.versions_hand_added)} version(s) discovery has never returned, added by "
            f"`download --from-file` or `archive download --from-file`: "
            f"{', '.join(stats.versions_hand_added[:12])}"
            f"{' ...' if len(stats.versions_hand_added) > 12 else ''}[/dim]"
        )

    # Only conclusive over a fully fetched catalog: before that, a rule matches
    # nothing simply because its product has not been discovered yet.
    if select_all and stats.scope_rules_unmatched:
        console.print(
            f"[yellow]{len(stats.scope_rules_unmatched)} config/scope.yaml rule(s) matched no product:[/yellow] "
            + ", ".join(stats.scope_rules_unmatched[:12])
            + (" ..." if len(stats.scope_rules_unmatched) > 12 else "")
            + "\n[dim]Usually an upstream rename -- those products are no longer being excluded.[/dim]"
        )

    if result.unversioned or result.non_public:
        console.print(
            f"[dim]Skipped {result.unversioned} entries with no published versions "
            f"and {result.non_public} that are not publicly visible.[/dim]"
        )
    # Deliberately not folded into the line above. These are products the A-to-Z
    # index says have versions, so a drop is this tool's defect rather than the
    # docsite's shape -- and they are named, because the fix always starts with
    # which product.
    if result.advertised_but_empty:
        named = result.advertised_but_empty
        console.print(
            f"[yellow]{len(named)} product(s) are listed with versions but yielded none:[/yellow] "
            + ", ".join(named[:12])
            + (" ..." if len(named) > 12 else "")
            + "\n[dim]Discovery could not read their versions -- missing from the catalog, not empty upstream.[/dim]"
        )
    for note in manager.warnings():
        console.print(f"[yellow]WARN[/yellow] {note}")
    if result.errors:
        console.print(f"[yellow]{len(result.errors)} product(s) could not be reached and were left as-is.[/yellow]")
    _report_findings(findings)


def _resolve(manager: CatalogManager, selector: str) -> str:
    """`resolve_slug` with the ambiguity error surfaced as a CLI error, not a traceback."""
    try:
        return manager.resolve_slug(selector)
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc


def _selectors(manager: CatalogManager, wanted) -> set[str]:
    """Expands what the user typed into the selectors the crawler can match.

    The crawler filters the A-to-Z list on either spelling, so both are passed:
    the resolved slug, and the raw token in case the catalog does not know it yet.
    That last case is what lets `--product <slug>` work before a first fetch.

    An ambiguous `product_code` raises out of `resolve_slug` rather than being
    silently narrowed to one of the products sharing it.
    """
    out: set[str] = set()
    for token in wanted:
        token = str(token).strip().lower()
        out.add(token)
        out.add(manager.resolve_slug(token))
    return out


def _record_discovery_metadata(manager: CatalogManager, result) -> None:
    """Parks docsite ids and folder paths in state.db rather than the CSVs.

    They are machine detail the download stage needs and a human editing a
    spreadsheet does not -- see docs/architecture.md §3.
    """
    if manager.state is None:
        return
    for slug, fields in result.product_metadata.items():
        for key, value in fields.items():
            manager.state.set_product_metadata(slug, key, value)
    for (slug, version), fields in result.version_metadata.items():
        for key, value in fields.items():
            manager.state.set_version_metadata(slug, version, key, value)


@catalog.command("list")
@_scope_options
@click.option("--eligible-only", is_flag=True, help="Only versions with convert_eligible=true.")
@click.option(
    "--out-of-scope",
    "out_of_scope",
    is_flag=True,
    help="Only products excluded from conversion (in_scope=false). See docs/architecture.md §3.10.",
)
@click.option(
    "--retired",
    is_flag=True,
    help="Only versions support has retired (release_status=retired). See docs/architecture.md §3.11.",
)
@click.pass_context
def catalog_list(
    ctx: click.Context, bu, family, product, version, batch, select_all, eligible_only, out_of_scope, retired
) -> None:
    """List catalog products and versions."""
    if out_of_scope and eligible_only:
        # `--eligible-only` filters out-of-scope products out entirely, so the two
        # flags together can only ever return nothing.
        raise click.ClickException("--out-of-scope and --eligible-only select disjoint sets; pass one.")
    if retired and eligible_only:
        # Same shape: the eligibility gate excludes retired versions outright.
        raise click.ClickException("--retired and --eligible-only select disjoint sets; pass one.")

    manager = _catalog_manager(ctx)
    try:
        pairs = manager.iter_versions(
            bu=bu,
            family=family,
            slug=manager.resolve_slug(product) if product else None,
            version=version,
            batch=batch,
            eligible_only=eligible_only,
        )
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc
    if out_of_scope:
        pairs = [(p, v) for p, v in pairs if not p.in_scope]
    if retired:
        pairs = [(p, v) for p, v in pairs if v.release_status is ReleaseStatus.RETIRED]
    if not pairs:
        if out_of_scope:
            console.print("[green]No out-of-scope products in the catalog.[/green]")
            return
        if retired:
            console.print("[green]No retired versions in the catalog.[/green]")
            return
        console.print("[yellow]No matching catalog rows.[/yellow] Run `docushift catalog fetch` to populate.")
        return

    # The scope column earns its width only when something is actually excluded;
    # on a catalog with no exclusions it would be 250 blank cells.
    show_scope = any(not p.in_scope for p, _ in pairs)
    # Same rule for the lifecycle column: silence from the report is the norm for
    # 56% of versions, and a column of `unknown` would be noise.
    show_status = any(v.release_status is not ReleaseStatus.UNKNOWN for _, v in pairs)
    columns = ["Product", "BU", "Family", "Version", "Archived", "Eligible", "Batch", "Engine"]
    if show_scope:
        columns.insert(3, "Scope")
    if show_status:
        columns.insert(4 if show_scope else 3, "Status")

    table = Table(title=f"Catalog ({len(pairs)} versions)")
    for column in columns:
        table.add_column(column)
    for product, ver in pairs:
        row = [
            # The slug, not `product_code`: this column is what gets typed back at
            # `--product`, and only one of the two is guaranteed to name one product.
            product.slug,
            product.bu,
            product.family,
            ver.version,
            "yes" if ver.is_archived else "",
            "[green]yes[/green]" if ver.convert_eligible else "[dim]no[/dim]",
            ver.convert_batch or "[dim]-[/dim]",
            f"{ver.engine} ({ver.engine_source})",
        ]
        if show_scope:
            row.insert(3, "" if product.in_scope else f"[red]out[/red] ({product.scope_source})")
        if show_status:
            row.insert(4 if show_scope else 3, _status_cell(ver))
        table.add_row(*row)
    console.print(table)


def _report_retirements(stats) -> None:
    """Prints what the end-of-support rule cost this run -- docs/architecture.md §3.11.

    The emptied-product list gets its own line, in red, and is never truncated to a
    count. Everywhere else in this CLI a long list is trimmed with an ellipsis;
    here the list *is* the finding, because a product with no convertible version
    left publishes no documentation at all, and that is not something a reader
    should have to run a second command to discover.
    """
    if not stats.versions_retired:
        return
    console.print(
        f"[dim]{stats.versions_retired} in-scope eligible version(s) are retired and will be skipped "
        f"(config/eos.yaml).[/dim]"
    )
    if stats.products_fully_retired:
        console.print(
            f"[red]{len(stats.products_fully_retired)} product(s) have no convertible version left -- "
            f"every eligible version is retired:[/red]\n  "
            + "\n  ".join(stats.products_fully_retired)
        )


def _record_catalog_findings(
    manager: CatalogManager,
    findings: FindingsRun,
    emptied: list[str],
    *,
    scope_rules_conclusive: bool,
) -> None:
    """The Stage.CATALOG codes, written to the run the caller opened.

    Every one of these was already computed and printed before Phase 7a -- the
    unmatched scope rules, the stale aliases, the emptied products -- and none of
    them survived the terminal scrollback. That is the whole gap 7a closes here:
    the numbers do not change, they just become rows somebody can query a week
    later.

    `scope_rules_conclusive` is the one judgement call. A rule matching nothing is
    only a finding over a fully fetched catalog; on a `--product ems` fetch it
    means the other 633 products were not looked at. `catalog eos` reads the
    catalog on disk and so is always conclusive.
    """
    if scope_rules_conclusive:
        for rule in manager.unmatched_scope_rules():
            findings.record(
                "SCOPE_RULE_UNMATCHED",
                slug=rule,
                message=f"config/scope.yaml excludes '{rule}', which matches no catalogued product",
            )
    undated = manager.eos_report_without_dates()
    if undated:
        findings.record(
            "EOS_REPORT_NO_DATES",
            message=f"{undated} has no Retirement Date column -- statuses applied, dates kept from the catalog",
        )
    for alias in manager.unmatched_eos_aliases():
        findings.record(
            "EOS_ALIAS_STALE",
            slug=alias,
            message=f"config/eos.yaml aliases '{alias}', which the active report does not mention",
        )
    for slug in emptied:
        findings.record(
            "EOS_PRODUCT_EMPTIED",
            slug=slug,
            message="every convert-eligible version is retired -- this product publishes nothing",
        )
    for product, version in manager.iter_versions():
        if version.convert_batch and not version.convert_eligible:
            findings.record(
                "BATCH_NOT_ELIGIBLE",
                slug=product.slug,
                version=version.version,
                message=f"tagged into batch '{version.convert_batch}' but convert_eligible is false",
            )
    _record_migrate_conflicts(manager, findings)
    _record_publish_names(manager, findings)


def _record_publish_names(manager: CatalogManager, findings: FindingsRun) -> None:
    """`PUBLISH_NAME_MISSING` for a product AEM would serve at a cut address (Phase 80).

    An in-scope product with a convert-eligible version, a slug over 50 characters
    and no `config/publish-names.yaml` entry: it would publish under a folder AEM
    cuts short. A product that publishes nothing is left alone -- 66 in-scope ones
    are over 50 today with nothing eligible, and naming them would bury the one
    that matters, a new product from a delta refresh.
    """
    from docushift.config import PUBLISH_NAME_LIMIT

    config = manager.config
    if config is None:
        return
    names = config.load_publish_names()
    for product in manager.load().products.values():
        if (len(product.slug) <= PUBLISH_NAME_LIMIT or product.slug in names or not product.in_scope
                or not any(version.convert_eligible for version in product.versions.values())):
            continue
        findings.record(
            "PUBLISH_NAME_MISSING",
            slug=product.slug,
            message=(f"slug is {len(product.slug)} characters, and AEM serves a product folder cut at "
                     f"{PUBLISH_NAME_LIMIT}; add it to config/publish-names.yaml before it is synced"),
        )


@catalog.command("eos")
@click.pass_context
def catalog_eos(ctx: click.Context) -> None:
    """Re-apply the end-of-support report to the catalog's release-status columns.

    `catalog fetch` does this too, but only as a side effect of re-crawling the
    docsite at two requests a second. When a new report lands and nothing else has
    changed, this is the whole update.
    """
    manager = _catalog_manager(ctx)
    try:
        stats = manager.apply_eos()
    except (CatalogError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    # Opened only once the report has applied (Phase 34, R12-09). Opened before,
    # a missing or malformed report left a run with no finish time, and that run
    # became `report --run last`, labelled "did not finish".
    findings = FindingsRun("catalog", store=manager.state).start()

    # Conclusive here in a way it is not during a scoped fetch: this command reads
    # the catalog on disk, so a rule that matches nothing really matches nothing.
    _record_catalog_findings(
        manager, findings, stats.products_fully_retired, scope_rules_conclusive=True
    )
    findings.finish()

    summary = manager.triage_summary()
    counts = summary["release_status_counts"]
    table = Table(title="Release status (all catalogued versions)")
    table.add_column("release_status")
    table.add_column("Versions", justify="right")
    for status, count in counts.items():
        table.add_row(status, str(count))
    console.print(table)

    covered, total = manager.eos_coverage()
    console.print(f"[dim]The report carries rows for {covered} of {total} catalogued products.[/dim]")

    _report_retirements(stats)
    if not stats.versions_retired:
        # Printed next to the coverage line on purpose: "nothing retired" over 251
        # covered products is a result, over 3 it is a join that is not working.
        console.print("[green]No in-scope eligible version is retired by the current report.[/green]")
    for note in manager.warnings():
        if "eos.yaml" in note:
            console.print(f"[yellow]WARN[/yellow] {note}")
    _report_findings(findings)


def _record_migrate_conflicts(manager: CatalogManager, findings: FindingsRun) -> None:
    """Every version whose imported verdict disagrees with `convert_eligible`.

    Split out of `_record_migration_findings` because it needs no export to run --
    it reads two columns already in the sheet. That is what lets `catalog fetch`
    and `catalog eos` surface the conflict too: a fetch that flips
    `convert_eligible` on an archived row has just created or cleared one, and
    finding that out only when somebody next runs `catalog migrate` would make the
    conflict count a stale number rather than a standing one.
    """
    for product, version in manager.iter_versions():
        decision = version.migrate_decision
        if decision is MigrateDecision.UNKNOWN:
            continue
        wants = decision is MigrateDecision.MIGRATE
        if wants == version.convert_eligible:
            continue
        findings.record(
            "MIGRATE_DECISION_CONFLICT",
            slug=product.slug,
            version=version.version,
            message=(
                f"migrate_decision is '{decision}' but convert_eligible is "
                f"{str(version.convert_eligible).lower()}"
            ),
        )


def _record_migration_findings(manager: CatalogManager, findings: FindingsRun, stats: MigrateStats) -> None:
    """The Stage.CATALOG codes Phase 25 adds, written to the caller's run.

    The conflict rows are recorded per version rather than as one summary finding.
    458 of them is a working list somebody filters `report` by, and a single row
    reading "458 conflicts" is a number, not a list.
    """
    for alias in manager.unmatched_migration_aliases():
        findings.record(
            "MIGRATE_ALIAS_STALE",
            slug=alias,
            message=f"config/docsite-migration.yaml aliases '{alias}', which the active export does not carry",
        )
    for raw, (rows, migrating) in sorted(stats.unmatched.items(), key=lambda kv: (-kv[1][0], kv[0])):
        findings.record(
            "MIGRATE_SHEET_SLUG_UNMATCHED",
            slug=raw,
            message=(
                f"the export decides {rows} version(s) of '{raw}' ({migrating} to migrate), "
                f"which matches no catalogued product -- add an alias to docsite-migration.yaml"
            ),
        )
    _record_migrate_conflicts(manager, findings)


@catalog.command("migrate")
@click.pass_context
def catalog_migrate(ctx: click.Context) -> None:
    """Re-apply the docsite migration export to the catalog's decision columns.

    Records the verdict; changes no version's eligibility. Where the two disagree
    the conflict is counted here and recorded as a finding -- resolving one is
    `catalog set --migrate-decision` or `catalog enable/--disable`, row by row.
    """
    manager = _catalog_manager(ctx)
    try:
        stats = manager.apply_migrate_decisions()
    except (CatalogError, ValueError) as exc:
        raise click.ClickException(str(exc)) from exc
    # After the apply step, for `catalog eos`'s reason: a missing sheet must not
    # leave an open run behind (R12-09).
    findings = FindingsRun("catalog", store=manager.state).start()

    _record_migration_findings(manager, findings, stats)
    findings.finish()

    table = Table(title="Migration verdict against convert_eligible")
    table.add_column("migrate_decision")
    table.add_column("eligible", justify="right")
    table.add_column("not eligible", justify="right")
    table.add_row("migrate", str(stats.migrate_eligible), f"[yellow]{stats.migrate_not_eligible}[/yellow]")
    table.add_row("do_not_migrate", f"[yellow]{stats.declined_eligible}[/yellow]", str(stats.declined_not_eligible))
    table.add_row("unknown", "", "")
    console.print(table)

    console.print(
        f"[dim]The export decides {stats.decided} of {stats.decided + stats.undecided} "
        f"catalogued versions; {stats.undecided} have no row in it and read 'unknown'.[/dim]"
    )
    if stats.manual:
        console.print(f"[dim]{stats.manual} row(s) carry a manual decision and were not re-read from the export.[/dim]")

    if stats.conflicts:
        # Highlighted rather than buried: this is the number the command exists to
        # produce, and it is the one thing in the output nobody should scroll past.
        console.print(
            f"[yellow]WARN[/yellow] {stats.conflicts} version(s) disagree with convert_eligible "
            f"({stats.migrate_not_eligible} wanted but ineligible, "
            f"{stats.declined_eligible} eligible but declined). Nothing was changed for them."
        )
    else:
        console.print("[green]Every decided version agrees with convert_eligible.[/green]")

    if stats.unmatched:
        rows = sum(count for count, _ in stats.unmatched.values())
        migrating = sum(m for _, m in stats.unmatched.values())
        console.print(
            f"[yellow]WARN[/yellow] {len(stats.unmatched)} export slug(s) match no catalogued product "
            f"-- {rows} row(s), {migrating} of them marked migrate. Add aliases to docsite-migration.yaml."
        )
    for token in stats.unknown_decisions:
        console.print(f"[yellow]WARN[/yellow] export used an unrecognized decision '{token}', ignored")
    _report_findings(findings)


def _report_findings(findings: FindingsRun) -> None:
    """The one line that makes a run's findings findable again."""
    summary = findings.summary()
    if not summary:
        return
    if not findings.run_id:
        # A dry run opens no run (`store=None`), so there is no id to point at,
        # and `report --run 0` would answer "No run 0" (Phase 34, R12-10).
        console.print(f"[dim]Would record {summary}; a dry run records nothing.[/dim]")
        return
    console.print(f"[dim]Recorded {summary} -- `docushift report --run {findings.run_id}`.[/dim]")


@catalog.command("show")
@click.option("--product", "product", required=True, help="Product to describe (slug or product_code).")
@click.pass_context
def catalog_show(ctx: click.Context, product: str) -> None:
    """Show one product and its full version history."""
    cfg: ConfigManager = ctx.obj["config"]
    manager = _catalog_manager(ctx)
    slug = _resolve(manager, product)
    found = manager.get_product(slug)
    if found is None:
        raise click.ClickException(f"No product '{product}' in the catalog.")
    product = found

    # An excluded product still prints its whole version history -- excluded is
    # not absent (§3.10) -- so the scope line has to say plainly that none of the
    # rows below will ever be converted, whatever their Eligible column says.
    scope = (
        "in_scope=true"
        if product.in_scope
        else f"[red]in_scope=false[/red] -- no version is ever converted; source: {product.scope_source}"
    )
    console.print(
        f"[bold]{product.display_name}[/bold] ({product.slug})\n"
        f"  bu={product.bu}  family={product.family} (source: {product.family_source})\n"
        f"  product_code={product.product_code}  custom_override={product.custom_override}\n"
        f"  {scope}\n"
        f"  workspace={cfg.family_dir(product.bu, product.family)}"
    )
    table = Table(title=f"{len(product.versions)} versions")
    for column in ("Version", "Archived", "Eligible", "Status", "Batch", "Released", "Engine", "ZIP (stored)"):
        table.add_column(column)
    for _, ver in manager.iter_versions(slug=slug):
        table.add_row(
            ver.version,
            "yes" if ver.is_archived else "",
            _eligible_cell(ver),
            _status_cell(ver),
            ver.convert_batch or "-",
            ver.release_date or "-",
            f"{ver.engine} ({ver.engine_source})",
            # A manual row usually has no URL, so name the source rather than
            # printing a bare "-" that reads as "nothing to download".
            #
            # "stored", not "the endpoint": on an active `auto` row this is what
            # the last `catalog fetch` templated, and `download` derives its own
            # (`PackageDownloader.resolve_urls`). `download --dry-run` is the
            # column to read for what would actually be fetched.
            ver.zip_url or (f"[dim]{ver.zip_source}[/dim]" if ver.zip_source is not ZipSource.AUTO else "-"),
        )
    console.print(table)

    # Phase 38: the sheet's four status columns, in a table of their own so the
    # catalog table above keeps its width.
    where = Table(title="Where each version stands")
    for column in ("Version", "_status", "Since", "_sync_status", "Placed"):
        where.add_column(column)
    progress = {row["version"]: row for row in manager.status_rows(slug)}
    for _, ver in manager.iter_versions(slug=slug):
        row = progress.get(ver.version, {})
        where.add_row(ver.version, row.get("_status") or "-", row.get("_status_date") or "-",
                      row.get("_sync_status") or "-", row.get("_sync_date") or "-")
    console.print(where)
    targets = sorted({row["_sync_target"] for row in progress.values() if row.get("_sync_target")})
    if targets:
        console.print("[dim]Last placed by `sync` in: " + ", ".join(targets) + "[/dim]")


@catalog.command("enable")
@click.option("--product", "product", required=True, help="Product to modify (slug or product_code).")
@click.option("--version", required=True, help="Version to modify.")
@click.option("--disable", is_flag=True, help="Set convert_eligible=false instead of true.")
@click.pass_context
def catalog_enable(ctx: click.Context, product: str, version: str, disable: bool) -> None:
    """Toggle convert_eligible for one product version."""
    manager = _catalog_manager(ctx)
    slug = _resolve(manager, product)
    if not manager.set_conversion_eligibility(slug, version, not disable):
        raise click.ClickException(f"No version '{version}' for product '{slug}'.")
    console.print(f"{slug}@{version}: convert_eligible = {'false' if disable else 'true'}")


@catalog.command("set")
@click.option("--product", "product", required=True, help="Product to modify (slug or product_code).")
@click.option("--version", default=None, help="Target a version row instead of the product row.")
@click.option("--bu", default=None, help="Set the business unit (products.csv).")
@click.option("--family", default=None, help="Set the family; also sets family_source=manual.")
@click.option("--display-name", default=None, help="Set the product display name.")
@click.option(
    "--in-scope/--out-of-scope",
    "in_scope",
    default=None,
    help="Include or exclude the whole product from conversion; also sets scope_source=manual, "
    "which outranks config/scope.yaml permanently.",
)
@click.option(
    "--engine",
    # Taken from the enum rather than retyped, so adding a generator in one place
    # is enough. The list includes the engines Stage 5 cannot convert: naming one
    # by hand is a legitimate correction of a bad detection, and it is more useful
    # in the sheet than `auto` even when nothing downstream acts on it.
    type=click.Choice([e.value for e in SourceEngine]),
    default=None,
    help="Override the detected engine; also sets engine_source=manual (permanent).",
)
@click.option("--zip-url", default=None, help="Override the resolved download endpoint.")
@click.option(
    "--zip-source",
    type=click.Choice(["auto", "manual"]),
    default=None,
    help="Mark the package as hand-supplied (manual) or fetchable (auto). See docs/user-guide.md.",
)
@click.option(
    "--release-status",
    "release_status",
    # From the enum for the same reason `--engine` is. Includes `unknown`, which is
    # the honest way to say "the report was wrong about this one" without asserting
    # a lifecycle stage nobody has verified.
    type=click.Choice([s.value for s in ReleaseStatus]),
    default=None,
    help="Override support's retirement verdict; also sets release_status_source=manual, "
    "which outranks the end-of-support report permanently. Only 'retired' blocks conversion.",
)
@click.option(
    "--migrate-decision",
    "migrate_decision",
    # From the enum for the reason `--release-status` is, and `unknown` matters
    # here for a second one: it is how somebody retracts a verdict the export
    # asserted without asserting the opposite.
    type=click.Choice([d.value for d in MigrateDecision]),
    default=None,
    help="Record the final call on whether this version moves to the new docsite; also sets "
    "migrate_decision_source=manual, which outranks the export permanently. Gates nothing.",
)
@click.option(
    "--batch",
    "convert_batch",
    default=None,
    help="Tag the version into a run label, e.g. poc-1. Pass '' to unschedule it.",
)
@click.pass_context
def catalog_set(
    ctx: click.Context,
    product,
    version,
    bu,
    family,
    display_name,
    in_scope,
    engine,
    zip_url,
    zip_source,
    release_status,
    migrate_decision,
    convert_batch,
) -> None:
    """Set a catalog field, recording the change as a manual edit."""
    manager = _catalog_manager(ctx)
    product_edits = {
        "bu": bu,
        "family": family,
        "display_name": display_name,
        # `--in-scope/--out-of-scope` is a tri-state flag: None means untouched.
        # Passed on as a string because every set_product_field value is one.
        "in_scope": None if in_scope is None else str(in_scope).lower(),
    }
    version_edits = {
        "engine": engine,
        "zip_url": zip_url,
        "zip_source": zip_source,
        "release_status": release_status,
        "migrate_decision": migrate_decision,
        "convert_batch": convert_batch,
    }

    if not any(v is not None for v in {**product_edits, **version_edits}.values()):
        raise click.ClickException("Nothing to set. Pass at least one field option.")
    if any(v is not None for v in version_edits.values()) and not version:
        raise click.ClickException(
            "--engine, --zip-url, --zip-source, --release-status, --migrate-decision and --batch "
            "are version fields; pass --version too."
        )

    slug = _resolve(manager, product)
    # Every check runs before the first write (Phase 34, R12-08). Each field is
    # saved on its own, so a mixed edit that failed on the version used to leave
    # the product edit written behind an `Error:` line.
    found = manager.get_product(slug)
    if found is None:
        raise click.ClickException(f"No product '{product}' in the catalog.")
    if any(v is not None for v in version_edits.values()) and found.versions.get(version) is None:
        raise click.ClickException(f"No version '{version}' for product '{slug}'.")
    cfg: ConfigManager = ctx.obj["config"]
    new_bu = bu.strip().lower() if bu is not None else found.bu
    # `--bu` is checked for `--family`'s reason (R12-07): it names the workspace
    # folder and the publishing repository, so a typo is not a harmless label. It
    # also decides which families `--family` is checked against, and an unknown bu
    # declares none, which used to switch that check off. Gated, like the family
    # check, on taxonomy.yaml declaring business units at all.
    units = cfg.load_taxonomy()["business_units"]
    if bu is not None and units and new_bu not in units:
        raise click.ClickException(
            f"bu '{new_bu}' is not declared in taxonomy.yaml. "
            f"Declared business units: {', '.join(sorted(units))}."
        )
    if family is not None:
        # The rule `set_product_field` applies, asked here against the bu this
        # call leaves behind, so a refused family writes nothing at all.
        declared = cfg.families(new_bu)
        if declared and family.lower() not in declared:
            raise click.ClickException(
                f"family '{family.lower()}' is not declared in taxonomy.yaml for bu '{new_bu}'. "
                f"Declared families for '{new_bu}': {', '.join(sorted(declared))}. "
                f"Add it under business_units.{new_bu}.families first."
            )

    try:
        for name, value in product_edits.items():
            if value is not None and not manager.set_product_field(slug, name, value):
                raise click.ClickException(f"No product '{product}' in the catalog.")
        for name, value in version_edits.items():
            if value is not None and not manager.set_version_field(slug, version, name, value):
                raise click.ClickException(f"No version '{version}' for product '{slug}'.")
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc

    console.print(f"Updated {slug}" + (f"@{version}" if version else ""))


@catalog.command("import")
@click.option("--allow-deletes", is_flag=True, help="Permit removal of rows that discovery no longer returns.")
@click.pass_context
def catalog_import(ctx: click.Context, allow_deletes: bool) -> None:
    """Re-import and normalize the CSVs, checking for spreadsheet damage."""
    manager = _catalog_manager(ctx)
    try:
        problems = manager.validate()
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc

    if problems and not allow_deletes:
        for problem in problems:
            console.print(f"[red]![/red] {problem}")
        raise click.ClickException(
            f"{len(problems)} problem(s) found; nothing written. "
            f"Fix the CSVs, or re-run with --allow-deletes if the removals are intended."
        )
    for problem in problems:
        console.print(f"[yellow]![/yellow] {problem} [dim](allowed)[/dim]")

    # Warnings never block the write: an undeclared family is accepted and its
    # workspace folder auto-registered, per docs/architecture.md §4.2.
    for note in manager.warnings():
        console.print(f"[yellow]WARN[/yellow] {note}")

    manager.save()
    console.print("Catalog re-imported and normalized.")


@catalog.command("batches")
@click.pass_context
def catalog_batches(ctx: click.Context) -> None:
    """List the convert_batch labels in use and how many versions each selects."""
    counts = _catalog_manager(ctx).batches()
    if not counts:
        console.print(
            "[yellow]No versions are tagged into a batch.[/yellow]\n"
            "Tag some with `docushift catalog set --product <p> --version <v> --batch poc-1`, "
            "or by filling the convert_batch column in config/versions.csv."
        )
        return

    table = Table(title=f"Scheduled batches ({sum(counts.values())} versions)")
    table.add_column("convert_batch")
    table.add_column("Versions", justify="right")
    for label, count in counts.items():
        table.add_row(label, str(count))
    console.print(table)


@catalog.command("sitemap")
@click.option("--product", default=None, help="One product (slug or product_code); default all in scope.")
@click.pass_context
def catalog_sitemap(ctx: click.Context, product: str | None) -> None:
    """Cache the docsite's Coveo sitemap and report what it lists per version.

    Planning.md Phase 33, step 1: the per-page live URLs the origin 301 map needs.
    Writes the raw XML to `cache/coveo/` and one row per catalog version to
    `reports/coveo-sitemap.csv`. Reads nothing back into the catalog.
    """
    cfg: ConfigManager = ctx.obj["config"]
    manager = _catalog_manager(ctx)
    root_path = str((cfg.load_docsite().get("sitemap") or {}).get("root") or "")
    if not root_path:
        raise click.ClickException("config/docsite.yaml declares no sitemap.root")

    catalog_data = manager.load()
    try:
        slugs = {manager.resolve_slug(product.strip().lower())} if product else {
            p.slug for p in catalog_data.products.values() if p.in_scope
        }
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc
    if product and not slugs & set(catalog_data.products):
        # Refused as `catalog show` refuses it (Phase 34, R12-12). An unknown code
        # resolves to itself, matches no row, and used to rewrite the report with
        # its header alone.
        raise click.ClickException(f"No product '{product}' in the catalog.")

    cache = SitemapCache(cfg.cache_dir / "coveo")
    with console.status("Fetching the Coveo sitemap...") as status:
        def on_progress(index: int, total: int, slug: str) -> None:
            status.update(f"[{index}/{total}] {slug}")

        try:
            result = sitemap.fetch(DocsiteClient(cfg.load_docsite()), cache, root_path, slugs, on_progress)
        except (DocsiteError, sitemap.SitemapError) as exc:
            raise click.ClickException(f"sitemap root: {exc}") from exc

    for error in result.errors:
        console.print(f"[red]![/red] {error}")

    rows = []
    for slug in sorted(slugs):
        prod = catalog_data.products.get(slug)
        if prod is None:
            continue
        listed = set(result.products.get(slug, []))
        for ver in prod.versions.values():
            try:
                pages = cache.pages(slug, ver.version)
            except sitemap.SitemapError as exc:
                console.print(f"[red]![/red] {slug}@{ver.version}: {exc}")
                pages = None
            rows.append({
                "slug": slug,
                "version": ver.version,
                "archived": ver.is_archived,
                "leaf": "yes" if pages is not None else "no",
                "pages": len(pages) if pages is not None else "",
                "access_levels": ";".join(sorted({p.access_level for p in pages or []})),
            })
        catalogued = {sitemap.match_leaf(listed, slug, v.version) for v in prod.versions.values()}
        for stem in sorted(listed - catalogued):
            rows.append({"slug": slug, "version": f"(uncatalogued leaf {stem})", "archived": "",
                         "leaf": "yes", "pages": "", "access_levels": ""})

    report = cfg.root_dir / "reports" / "coveo-sitemap.csv"
    fieldnames = ["slug", "version", "archived", "leaf", "pages", "access_levels"]
    try:
        # `--product` refreshes that product's rows and keeps every other one
        # (R12-12). The report is the whole catalog's; rewriting it from one
        # product's rows turned a 500-line report into a handful.
        kept = []
        if product and report.is_file():
            with open(report, newline="", encoding="utf-8") as fh:
                kept = [row for row in csv.DictReader(fh) if row.get("slug") not in slugs]
        report.parent.mkdir(parents=True, exist_ok=True)
        with open(report, "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            # Stable on slug, so each product's rows keep the order they were built in.
            writer.writerows(sorted([*kept, *rows], key=lambda row: row["slug"] or ""))
    except OSError as exc:
        # Guarded as `report --export` is (R12-05). The write comes after the whole
        # fetch, and the report is the file somebody has open in Excel; the cached
        # XML survives, so a re-run once it is closed costs no requests.
        raise click.ClickException(f"Could not write {report} (open in Excel?): {exc}") from exc

    with_leaf = sum(1 for r in rows if r["leaf"] == "yes" and not str(r["version"]).startswith("("))
    catalogued_rows = sum(1 for r in rows if not str(r["version"]).startswith("("))
    console.print(
        f"[green]Sitemap:[/green] {result.fetched} fetched, {result.reused} reused; "
        f"{len(result.products)} of {len(slugs)} products have a sitemap; "
        f"{with_leaf} of {catalogued_rows} catalog versions have a page list."
    )
    if result.missing:
        console.print(f"  {len(result.missing)} product(s) not in the sitemap root: "
                      + ", ".join(result.missing[:15]) + (" ..." if len(result.missing) > 15 else ""))
    if result.not_served:
        console.print(f"  {len(result.not_served)} file(s) answered with the docsite login page "
                      "instead of a sitemap (no such file)")
    if result.duplicates:
        console.print(f"  [dim]root lists more than once (first used): {', '.join(result.duplicates)}[/dim]")
    console.print(f"  Report: {report}")


@catalog.command("triage")
@click.pass_context
def catalog_triage(ctx: click.Context) -> None:
    """Report family classification progress and list unclassified products."""
    summary = _catalog_manager(ctx).triage_summary()
    total = summary["total"]
    if not total:
        console.print("[yellow]Catalog is empty.[/yellow] Run `docushift catalog fetch` to populate.")
        return

    table = Table(title=f"Family classification ({total} products)")
    table.add_column("family_source")
    table.add_column("Products", justify="right")
    for source, count in summary["counts"].items():
        table.add_row(source, str(count))
    console.print(table)

    unclassified = summary["unclassified"]
    console.print(f"\n[bold]{len(unclassified)} of {total}[/bold] products still need triage.")
    if unclassified:
        console.print("  " + ", ".join(unclassified[:40]) + (" ..." if len(unclassified) > 40 else ""))

    # Printed as a suggestion and nothing else. A keyword rule has not assigned a
    # family since Phase 32, but it still knows what it *would* have said, and a
    # reviewer working through this list is better off agreeing or disagreeing
    # with a name than inventing one from the slug.
    hints = summary["rule_hints"]
    if hints:
        console.print(
            f"\n[dim]{len(hints)} of them match a taxonomy keyword rule. Suggestions only -- "
            f"confirm with `catalog set --product <slug> --family <key>`:[/dim]"
        )
        for slug, family in list(hints.items())[:20]:
            console.print(f"  [dim]{slug} -> {family}[/dim]")
        if len(hints) > 20:
            console.print(f"  [dim]... and {len(hints) - 20} more[/dim]")

    # The half of the family review products.csv cannot show (Phase 37): a family
    # with no product has no row to carry its `_family_*` columns.
    empty = summary["empty_families"]
    if empty:
        console.print(
            f"\n[bold]{len(empty)}[/bold] famil{'y is' if len(empty) == 1 else 'ies are'} declared in "
            f"config/taxonomy.yaml with no product assigned: " + ", ".join(empty)
        )

    # Scope is reported next to triage because the two answer the same question
    # for a reviewer -- how much of the catalog is actually work -- and because an
    # out-of-scope product needs no family, so it should not read as a backlog.
    out_of_scope = summary["out_of_scope"]
    # `manual` is counted separately and not folded into the out-of-scope figure:
    # the same provenance covers a product pinned *into* scope against the rule
    # file, and reading those two as one number would misstate both.
    manual = summary["scope_counts"][str(ScopeSource.MANUAL)]
    console.print(
        f"\n[bold]{len(out_of_scope)} of {total}[/bold] products are out of scope "
        f"({summary['scope_counts'][str(ScopeSource.SCOPE_RULE)]} by config/scope.yaml); "
        f"{manual} carry a manual scope decision."
    )
    if out_of_scope:
        console.print("  " + ", ".join(out_of_scope[:40]) + (" ..." if len(out_of_scope) > 40 else ""))

    # Reported here for the same reason scope is: it is the other permanent gate,
    # and a reviewer asking "how much of this catalog is work" needs both numbers.
    retired_total = summary["release_status_counts"][str(ReleaseStatus.RETIRED)]
    console.print(
        f"\n[bold]{retired_total}[/bold] version(s) are retired, of which "
        f"[bold]{summary['versions_retired']}[/bold] would otherwise be converted."
    )
    if summary["products_fully_retired"]:
        console.print(
            f"[red]{len(summary['products_fully_retired'])} product(s) have no convertible version "
            f"left:[/red]\n  " + "\n  ".join(summary["products_fully_retired"])
        )


# ---------------------------------------------------------------------------
# Pipeline stages (Phases 4-7)
# ---------------------------------------------------------------------------


def _ingest_target(manager: CatalogManager, product, version, *, archived: bool = False, dry_run: bool = False):
    """Resolves `--from-file`'s `(product, version)`, adding the version row if needed.

    Both selectors are required: `--from-file` files one specific package, and a
    scope-shaped selector would silently pick one of several matches. The
    product/version asymmetry is `architecture.md` §3.8's -- an unknown product is
    an error, an unknown version on a known product is added with a warning.

    `archived` is `archive download`'s row (Phase 34, R12-01): archived and not
    convert-eligible, so a reference ZIP for an old release stays out of the
    pipeline and shows in `archive list`. Before, it took the model defaults --
    active and eligible -- and `download --all` queued a templated fetch for it.
    It is also `zip_source=manual`, the mark `catalog fetch` reads as "added by
    hand, never discovered" (R2-07), so a later fetch keeps the row rather than
    refusing it as a deletion. Nothing selects an ineligible row, so the pin
    makes no stage skip anything.

    `dry_run` returns `(product, None)` for a version not yet catalogued, and adds
    nothing.
    """
    if not product or not version:
        raise click.ClickException("--from-file needs both --product and --version.")
    slug = _resolve(manager, product)
    found = manager.get_product(slug)
    if found is None:
        raise click.ClickException(
            f"No product '{product}' in the catalog. A hand-supplied package still needs a "
            f"product row -- run `docushift catalog fetch --product {product}` first."
        )
    if version not in found.versions:
        if dry_run:
            return found, None
        where = "an archived row, outside the pipeline" if archived else "the row"
        console.print(
            f"[yellow]WARN[/yellow] {slug}: no version '{version}' in the catalog; adding {where}. "
            f"You are holding the package, which is better evidence than discovery's silence."
        )
        fields = (
            {"is_archived": True, "convert_eligible": False, "zip_source": ZipSource.MANUAL}
            if archived else {}
        )
        try:
            manager.add_version(slug, version, **fields)
        except CatalogError as exc:
            raise click.ClickException(str(exc)) from exc
        found = manager.get_product(slug)
    return found, found.versions[version]


def _download_selection(manager: CatalogManager, bu, family, product, version, batch, select_all):
    """The versions a `download` invocation acts on, with the scope rules enforced."""
    if not any([select_all, bu, family, product, batch]):
        raise click.ClickException("Choose a scope: --all, or one of --bu / --family / --product / --batch.")
    try:
        return manager.iter_versions(
            bu=bu,
            family=family,
            slug=_resolve(manager, product) if product else None,
            version=version,
            batch=batch,
            eligible_only=True,
        )
    except CatalogError as exc:
        raise click.ClickException(str(exc)) from exc


def _report_download(stats) -> None:
    """The five-outcome summary every download run ends with."""
    from docushift.downloader import Outcome

    table = Table(title="Download")
    table.add_column("Outcome")
    table.add_column("Versions", justify="right")
    for outcome, label in (
        (Outcome.DOWNLOADED, "Downloaded"),
        (Outcome.CURRENT, "Already current"),
        (Outcome.SKIPPED_MANUAL, "Skipped (manual)"),
        (Outcome.NO_URL, "No ZIP endpoint"),
        (Outcome.FAILED, "Failed"),
    ):
        table.add_row(label, str(stats.count(outcome)))
    console.print(table)
    if stats.bytes_written:
        console.print(f"[dim]{stats.bytes_written / 1_048_576:.1f} MiB written.[/dim]")
    # Named individually rather than counted: "3 failed" out of 200 is not
    # actionable, and these are the rows a human has to do something about.
    for result in stats.results:
        if result.outcome is Outcome.NO_URL:
            console.print(f"[yellow]![/yellow] {result.slug}@{result.version}: {result.message}")
    for result in stats.failures:
        console.print(f"[red]![/red] {result.slug}@{result.version}: {result.message}")


@main.command()
@_scope_options
@click.option("--force", is_flag=True, help="Re-download even if the cached ZIP is current.")
@click.option(
    "--workers",
    type=int,
    default=None,
    help="Parallel downloads. Defaults to docsite.yaml's max_concurrent_requests.",
)
@click.option(
    "--from-file",
    "from_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="File a hand-obtained ZIP at the canonical path instead of fetching. Needs --product and --version.",
)
@click.option("--dry-run", is_flag=True, help="List what would be fetched without writing.")
@click.pass_context
def download(ctx, bu, family, product, version, batch, select_all, force, workers, from_file, dry_run) -> None:
    """Download convert_eligible packages into families/<locale>-<bu-slug>-<family-slug>/downloads/.

    Archived versions are never downloaded here -- pull one on demand with
    `docushift archive download` instead.
    """
    if from_file is None:
        _primary_only(ctx, "download (other than --from-file)")
    from docushift.downloader import Outcome, PackageDownloader

    cfg: ConfigManager = ctx.obj["config"]
    manager = _catalog_manager(ctx)

    if from_file:
        # Refused rather than ignored (Phase 34, R12-02): `--from-file` files one
        # package, so a scope flag or a fetch tuning flag beside it means the
        # caller expected something this path does not do.
        stray = [
            flag for flag, value in (
                ("--all", select_all), ("--bu", bu), ("--family", family),
                ("--batch", batch), ("--force", force), ("--workers", workers),
            ) if value
        ]
        if stray:
            raise click.UsageError(f"--from-file files one package; {', '.join(stray)} has no meaning with it.")
        found, ver = _ingest_target(manager, product, version, dry_run=dry_run)
        target = cfg.download_path(found.bu, found.family, found.slug, version)
        if dry_run:
            # It used to do the real ingest: copy the ZIP, add the row, and pin it
            # manual, which exempts the version from every later `download`.
            then = f"add version {version} to the catalog and set" if ver is None else "set"
            console.print(
                f"Would file {from_file} -> {target}\n"
                f"[dim]and {then} zip_source=manual (dry run -- nothing written).[/dim]"
            )
            return
        downloader = PackageDownloader(cfg, manager)
        try:
            result = downloader.ingest_file(found, ver, from_file, target)
        except (OSError, CatalogError) as exc:
            raise click.ClickException(str(exc)) from exc
        console.print(
            f"Filed {from_file} -> {result.path}\n"
            f"[dim]sha256 {result.checksum}  {result.size / 1_048_576:.1f} MiB  zip_source=manual[/dim]"
        )
        _refresh_status(manager)
        return

    pairs = _download_selection(manager, bu, family, product, version, batch, select_all)
    if not pairs:
        _no_selection("download")

    if dry_run:
        # The Source column asks the downloader rather than reading `zip_url`, so a
        # dry run shows the endpoint the real run would fetch. Reading the column
        # is how the wrong template survived a phase of spot-checks (§2.2).
        #
        # `From` says which name the URL carries (Phase 40): `sitemap` is the name
        # the version was published under, `template` the catalog slug's. Only the
        # first candidate is shown; the template is tried after it if it fails.
        resolver = PackageDownloader(cfg, manager)
        table = Table(title=f"Would download ({len(pairs)})")
        for column in ("Product", "Version", "From", "Source", "Target"):
            table.add_column(column)
        origins: Counter[str] = Counter()
        for found, ver in pairs:
            if ver.zip_source is not ZipSource.AUTO:
                origin, source = str(ver.zip_source), str(ver.zip_source)
            else:
                candidates = resolver.resolve_urls(found, ver)
                origin, source = candidates[0] if candidates else ("-", "[yellow]unresolved[/yellow]")
            origins[origin] += 1
            table.add_row(
                found.slug,
                ver.version,
                origin,
                source,
                str(cfg.download_path(found.bu, found.family, found.slug, ver.version)),
            )
        console.print(table)
        console.print(", ".join(f"{count} {origin}" for origin, count in origins.most_common()))
        return

    findings = FindingsRun("download", batch=batch or "", store=manager.state).start()
    downloader = PackageDownloader(cfg, manager, workers=workers, findings=findings)
    console.print(f"Downloading {len(pairs)} version(s) with {downloader.workers} worker(s)...")

    def on_result(result) -> None:
        # Flushed per version, for §7.1's reason: a batch that dies on version 200
        # keeps the findings of the first 199.
        findings.flush()
        if result.outcome is Outcome.DOWNLOADED:
            note = " (resumed)" if result.resumed else ""
            console.print(
                f"  [green]v[/green] {result.slug}@{result.version} "
                f"{result.size / 1_048_576:.1f} MiB{note}"
            )
        elif result.outcome is Outcome.FAILED:
            console.print(f"  [red]x[/red] {result.slug}@{result.version}")

    # The run is finished on every path (Phase 34, R12-04): it never was, so every
    # `download` read back as "did not finish", the display for a crashed run. An
    # exception escaping the batch records exit 1.
    exit_code = 1
    try:
        stats = downloader.download_many(pairs, force=force, on_result=on_result)
        exit_code = 1 if stats.failures else 0
    finally:
        findings.finish(exit_code=exit_code)
    _report_download(stats)
    _report_findings(findings)
    _refresh_status(manager)
    # Exit 1 on a failed version, like `reframe` and `sync` (R12-06, the user's
    # call): a chained `download && extract` must not carry on past a package
    # that never arrived. A version with no endpoint is a report line, not a
    # failure, as a missing package is in `extract`.
    if exit_code:
        raise click.exceptions.Exit(1)


def _report_extract(stats) -> None:
    """The six-outcome summary, the engine tally, and the two lists a human acts on."""
    from docushift.extractor import ExtractOutcome
    from docushift.models import CONVERTIBLE_ENGINES, SourceEngine

    table = Table(title="Extract")
    table.add_column("Outcome")
    table.add_column("Versions", justify="right")
    for outcome, label in (
        (ExtractOutcome.EXTRACTED, "Extracted"),
        (ExtractOutcome.CURRENT, "Already current"),
        (ExtractOutcome.MEASURED, "Measured from cache"),
        (ExtractOutcome.NO_PACKAGE, "No package"),
        (ExtractOutcome.REFUSED, "Refused (unsafe archive)"),
        (ExtractOutcome.FAILED, "Failed"),
    ):
        table.add_row(label, str(stats.count(outcome)))
    console.print(table)
    if stats.files_written:
        console.print(f"[dim]{stats.files_written} file(s) written.[/dim]")

    tally = stats.engine_tally()
    if tally:
        engines = Table(title="Engines")
        engines.add_column("Engine")
        engines.add_column("Versions", justify="right")
        for engine, count in tally.items():
            engines.add_row(str(engine), str(count))
        console.print(engines)

    # Two lists, not one count, because they are two different facts (§7.3 step
    # 2). `auto` means the detector failed and is a bug to investigate; a named
    # engine with no handler is a scoping decision for a human. Collapsing them
    # into "23 versions will not convert" makes neither actionable.
    undetected = [r for r in stats.results if r.engine is SourceEngine.AUTO and r.path]
    unconvertible = [
        r for r in stats.results
        if r.path and r.engine is not SourceEngine.AUTO and r.engine not in CONVERTIBLE_ENGINES
    ]
    for result in undetected:
        console.print(
            f"[yellow]?[/yellow] {result.slug}@{result.version}: engine undetected (`auto`)"
        )
    for result in unconvertible:
        console.print(
            f"[yellow]![/yellow] {result.slug}@{result.version}: "
            f"{result.engine} is identified but has no converter"
        )
    _report_inventory(stats)

    for result in stats.results:
        # A partial walk is named too (Phase 34, R3-04): its columns are blank, and
        # a blank row with no line to say why reads as "never extracted".
        partial = result.inventory is not None and result.inventory.partial
        if result.outcome is ExtractOutcome.NO_PACKAGE or partial:
            console.print(f"[yellow]![/yellow] {result.slug}@{result.version}: {result.message}")
    for result in stats.failures:
        console.print(f"[red]x[/red] {result.slug}@{result.version}: {result.message}")


def _gb(size: int) -> str:
    return f"{size / 1_000_000_000:.3f} GB" if size >= 1_000_000_000 else f"{size / 1_000_000:.1f} MB"


def _report_inventory(stats) -> None:
    """The four §6.2/§6.3/§6.4 report blocks, in order.

    Every one of them names its version rather than only totalling, for the
    reason §7.3 gave for the two engine lists: a number nobody can trace back to
    a package is not something anybody can act on.
    """
    from docushift.engines.csh import CshStatus
    from docushift.extractor import AssetCategory, Destination

    measured = stats.measured
    if not measured:
        return

    sources, names = stats.csh_totals()
    console.print(f"[dim]CSH: {sources} source(s), {names} identifier(s).[/dim]")
    for result in measured:
        for source in result.inventory.csh_sources:
            if source.status in (CshStatus.UNPARSEABLE, CshStatus.UNREADABLE):
                # A located source that will not read is not the same fact as no
                # source at all, and only one of them is acceptable to find out
                # about after publishing (architecture.md §5.4.4).
                console.print(
                    f"[yellow]![/yellow] {result.slug}@{result.version}: "
                    f"{source.path.as_posix()} is {source.status}"
                )

    totals: dict[tuple[str, str], list[int]] = {}
    for result in measured:
        for _root, category, destination, files, size in result.inventory.rows():
            bucket = totals.setdefault((category, destination), [0, 0])
            bucket[0] += files
            bucket[1] += size
    if totals:
        table = Table(title="Assets")
        table.add_column("Category")
        table.add_column("Destination")
        table.add_column("Files", justify="right")
        table.add_column("Size", justify="right")
        order = {str(value): index for index, value in enumerate(AssetCategory)}
        place = {str(value): index for index, value in enumerate(Destination)}
        for (category, destination), (files, size) in sorted(
            totals.items(), key=lambda item: (place[item[0][1]], order[item[0][0]])
        ):
            table.add_row(category, destination, str(files), _gb(size))
        console.print(table)

    for result in measured:
        for segment, bucket in sorted(
            result.inventory.unclaimed.items(), key=lambda item: -item[1].files
        ):
            console.print(
                f"[yellow]?[/yellow] {result.slug}@{result.version}: {bucket.files} unclaimed "
                f"file(s) in {segment}/ ({_gb(bucket.bytes)}) -- no destination"
            )

    for result in measured:
        for directory, files in result.inventory.triage:
            # Reported, never classified: the files stay in `_doc_files` until a
            # human adds a marker. `api-exchange-gateway/` is why.
            console.print(
                f"[yellow]?[/yellow] {result.slug}@{result.version}: {directory}/ "
                f"{files} file(s), no known generator marker"
            )


@main.command()
@_scope_options
@click.option("--force", is_flag=True, help="Re-extract even if the package has not changed.")
@click.option(
    "--measure-only",
    is_flag=True,
    help="Walk trees already extracted and fill their inventory columns. No package needed.",
)
@click.option("--dry-run", is_flag=True, help="List what would be unpacked without writing.")
@click.pass_context
def extract(ctx, bu, family, product, version, batch, select_all, force, measure_only, dry_run) -> None:
    """Extract packages into the family workspace and detect their source engine.

    Extraction runs over the same selection as `download`, so an archived or
    ineligible version is never unpacked. Serial by design: two large unzips onto
    one disk contend rather than overlap.

    `--measure-only` is for a workspace whose trees outlived their packages: it
    fills `_has_csh`/`_api_files`/`_doc_files` from the tree on disk and unpacks
    nothing. The columns then describe what is there, not what is upstream.
    """
    from docushift.extractor import ExtractOutcome, PackageExtractor

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    manager = _catalog_manager(ctx)

    # Opposites, not variants: one insists on re-reading the package, the other
    # never opens it. Silently letting one win would make the run a guess.
    if measure_only and force:
        raise click.UsageError("--measure-only and --force are opposites; pass one.")

    pairs = _download_selection(manager, bu, family, product, version, batch, select_all)
    if not pairs:
        _no_selection("extract")

    if dry_run:
        verb = "measure" if measure_only else "extract"
        table = Table(title=f"Would {verb} ({len(pairs)})")
        for column in ("Product", "Version", "Package" if not measure_only else "Tree", "Target"):
            table.add_column(column)
        for found, ver in pairs:
            target = cfg.extract_path(found.bu, found.family, found.slug, ver.version)
            if measure_only:
                # The tree is the input here, so its absence -- not the ZIP's -- is
                # what the reader needs to see before committing to the run.
                present = target.is_dir()
                if present and ver.api_files is not None and ver.doc_files is not None:
                    state = "[dim]already measured[/dim]"
                else:
                    state = "present" if present else "[yellow]missing[/yellow]"
            else:
                source = cfg.download_path(found.bu, found.family, found.slug, ver.version)
                state = "present" if source.is_file() else "[yellow]missing[/yellow]"
            table.add_row(found.slug, ver.version, state, str(target))
        console.print(table)
        return

    findings = FindingsRun("extract", batch=batch or "", store=manager.state).start()
    extractor = PackageExtractor(cfg, manager, findings=findings)
    console.print(
        f"{'Measuring' if measure_only else 'Extracting'} {len(pairs)} version(s)..."
    )

    def on_result(result) -> None:
        # Flushed per version, so an unzip that dies on version 200 keeps the
        # findings of the first 199 (§7.1).
        findings.flush()
        if result.outcome is ExtractOutcome.EXTRACTED:
            roots = f", {result.roots} root(s)" if result.roots else ""
            console.print(
                f"  [green]v[/green] {result.slug}@{result.version} "
                f"{result.files} file(s), {result.engine}{roots}"
            )
        elif result.outcome is ExtractOutcome.MEASURED:
            inventory = result.inventory
            counted = f"{inventory.doc_files} doc file(s)" if inventory else "measured"
            console.print(
                f"  [green]v[/green] {result.slug}@{result.version} {counted}, {result.engine}"
            )
        elif result.outcome in (ExtractOutcome.FAILED, ExtractOutcome.REFUSED):
            console.print(f"  [red]x[/red] {result.slug}@{result.version}")

    exit_code = 1
    try:
        stats = extractor.extract_many(
            pairs, force=force, on_result=on_result, measure_only=measure_only,
        )
        exit_code = 1 if stats.failures else 0
    finally:
        findings.finish(exit_code=exit_code)
    _report_extract(stats)
    _report_findings(findings)
    # A failed or refused package exits 1 (R12-06), as `download` does. A version
    # with no package is a report line, not a failure.
    if exit_code:
        raise click.exceptions.Exit(1)


def _report_convert(stats, findings) -> None:
    """The five-outcome summary, the two asset blocks, and the findings tally."""
    from docushift.converter import ConvertOutcome

    table = Table(title="Convert")
    table.add_column("Outcome")
    table.add_column("Versions", justify="right")
    for outcome, label in (
        (ConvertOutcome.CONVERTED, "Converted"),
        (ConvertOutcome.CURRENT, "Already current"),
        (ConvertOutcome.NO_TREE, "No extracted tree"),
        (ConvertOutcome.ENGINE_UNKNOWN, "Engine unknown"),
        (ConvertOutcome.FAILED, "Failed"),
    ):
        table.add_row(label, str(stats.count(outcome)))
    console.print(table)
    if stats.documents:
        console.print(f"[dim]{stats.documents} topic(s), {stats.assets} asset(s) written.[/dim]")
    if stats.out_files:
        # What the trees hold, not what this run wrote: the two differ on a
        # `current` version that was walked to fill blank columns.
        console.print(f"[dim]{stats.out_files} file(s) standing in the measured output tree(s).[/dim]")

    for result in stats.converted:
        counts = result.counts
        console.print(
            f"[dim]{result.slug}@{result.version}: {counts.resolved} resolved, "
            f"{counts.skin} skin, {counts.escaped} escaped, {counts.dangling} dangling, "
            f"{counts.case_mismatch} case-mismatch, {counts.orphan_files} orphan "
            f"({_gb(counts.orphan_bytes)})[/dim]"
        )
        if result.csh is not None and (result.csh.entries or result.csh.unresolved):
            rescued = f", {result.csh.rescued} rescued version-wide" if result.csh.rescued else ""
            console.print(
                f"[dim]{result.slug}@{result.version}: CSH {len(result.csh.entries)} resolved, "
                f"{len(result.csh.unresolved)} unresolved, "
                f"{len(result.csh.ambiguous)} ambiguous{rescued}[/dim]"
            )
        # Invariant 10: HTML the engine looked at and did not convert is a count
        # with a reason, never a silence. Flare's largest reasons are whole
        # directories -- 8,078 API files, an 8,004-file `ja` tree -- and a run that
        # writes 400 topics out of 9,000 files needs to say where the rest went.
        if result.skipped:
            reasons = ", ".join(
                f"{count} {reason}" for reason, count in sorted(result.skipped.items())
            )
            console.print(f"[dim]{result.slug}@{result.version}: skipped {reasons}[/dim]")

    # Named individually rather than counted, the same rule `download` and
    # `extract` follow: "23 versions will not convert" is not something a human
    # can act on, and these are exactly the rows somebody has to look at.
    for result in stats.results:
        if result.outcome in (ConvertOutcome.ENGINE_UNKNOWN, ConvertOutcome.NO_TREE):
            console.print(f"[yellow]![/yellow] {result.slug}@{result.version}: {result.message}")
    for result in stats.failures:
        console.print(f"[red]x[/red] {result.slug}@{result.version}: {result.message}")

    summary = findings.summary()
    if summary:
        console.print(f"[dim]Findings: {summary}.[/dim]")


@main.command()
@_scope_options
@click.option("--force", is_flag=True, help="Re-convert even if the extracted tree has not changed.")
@click.option("--dry-run", is_flag=True, help="List what would be converted without writing.")
@click.option("--input", "input_dir", type=DIR_PATH, default=None, help="Convert a standalone extracted folder.")
@click.option("--output", "output_dir", type=DIR_PATH, default=None, help="Destination for the converted GFM.")
@click.option("--reshelve-orphans", is_flag=True,
              help="Move orphan topics of trees already converted to unfiled/, out of the TOC (Phase 43).")
@click.pass_context
def convert(ctx, bu, family, product, version, batch, select_all, force, dry_run, input_dir, output_dir,
            reshelve_orphans) -> None:
    """Convert extracted HTML to AEM-ready GFM in output/.

    Runs over the same selection as `download` and `extract`, narrowed to what has
    actually been extracted: a version with no tree is a report line, not an abort.
    A version whose engine has no registered converter is skipped and named --
    never guessed at.
    """
    from docushift.converter import ConvertOutcome, ConvertStats, DocumentConverter

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    manager = _catalog_manager(ctx)

    _input_options(input_dir, output_dir, product, version)
    if reshelve_orphans and (input_dir or output_dir or force or dry_run):
        raise click.UsageError("--reshelve-orphans works on the catalog's converted trees; "
                               "it takes no --input, --output, --force or --dry-run")

    pairs = _download_selection(manager, bu, family, product, version, batch, select_all)
    if not pairs:
        _no_selection("convert")

    if dry_run:
        table = Table(title=f"Would convert ({len(pairs)})")
        for column in ("Product", "Version", "Engine", "Tree", "Target"):
            table.add_column(column)
        for found, ver in pairs:
            tree = input_dir or cfg.extract_path(found.bu, found.family, found.slug, ver.version)
            target = output_dir or cfg.output_path(found.bu, found.family, found.slug, ver.version)
            table.add_row(
                found.slug,
                ver.version,
                str(ver.engine),
                "present" if tree.is_dir() else "[yellow]missing[/yellow]",
                str(target),
            )
        console.print(table)
        return

    findings = FindingsRun("convert", batch=batch or "", store=manager.state).start()
    converter = DocumentConverter(cfg, manager, findings=findings)
    if reshelve_orphans:
        _reshelve(converter, pairs, findings)
        return
    console.print(f"Converting {len(pairs)} version(s)...")

    def on_result(result) -> None:
        if result.outcome is ConvertOutcome.CONVERTED:
            console.print(
                f"  [green]v[/green] {result.slug}@{result.version} "
                f"{result.documents} topic(s), {result.assets} asset(s), {result.units} unit(s), "
                f"{result.nav_nodes} nav node(s)"
                + (f", {result.generated} generated" if result.generated else "")
                + f" -> {result.out_files} file(s)"
            )
            # X3-08: why a version is rebuilt on every run, on the line itself.
            if result.message:
                console.print(f"    [dim]{escape(result.message)}[/dim]")
        elif result.outcome is ConvertOutcome.FAILED:
            console.print(f"  [red]x[/red] {result.slug}@{result.version}")

    # In a `finally`, as `extract` has it (Phase 34, R12-09): an exception after
    # `start()` left the run open, and it became `report --run last`.
    exit_code = 1
    try:
        stats = _run_rows(
            pairs, input_dir,
            lambda found, ver: converter.convert_one(found, ver, force=force, tree=input_dir,
                                                     output=output_dir),
            lambda: converter.convert_many(pairs, force=force, on_result=on_result),
            ConvertStats, on_result,
        )
        exit_code = 1 if stats.failures else 0
    finally:
        findings.finish(exit_code=exit_code)
    _report_convert(stats, findings)
    # A failed version exits 1 (R12-06, the user's call), so `convert && reframe`
    # stops at it. Error *findings* still do not gate here, unlike `reframe`: a
    # converter error is one topic in a tree that otherwise converted.
    if exit_code:
        raise click.exceptions.Exit(1)


def _reshelve(converter, pairs, findings) -> None:
    """`convert --reshelve-orphans`: Phase 43's pass over trees already written."""
    from docushift.converter import ConvertOutcome

    console.print(f"Reshelving orphans in {len(pairs)} version(s)...")
    counts: dict[str, int] = {}
    exit_code = 1
    try:
        for found, ver in pairs:
            try:
                result = converter.reshelve_one(found, ver)
            except Exception as exc:  # noqa: BLE001 - one version, not the run
                result = converter._failed(found.slug, ver.version, ver.engine, str(exc))
            label = {ConvertOutcome.CONVERTED: "reshelved",
                     ConvertOutcome.CURRENT: "nothing to move"}.get(result.outcome, str(result.outcome))
            counts[label] = counts.get(label, 0) + 1
            if result.outcome is ConvertOutcome.CONVERTED:
                console.print(f"  [green]v[/green] {result.slug}@{result.version}: {escape(result.message)}")
            elif result.outcome is ConvertOutcome.FAILED:
                console.print(f"  [red]x[/red] {result.slug}@{result.version}: {escape(result.message)}")
            elif result.message:
                console.print(f"  [yellow]![/yellow] {result.slug}@{result.version}: "
                              f"{escape(result.message)}")
        exit_code = 1 if counts.get(str(ConvertOutcome.FAILED)) else 0
    finally:
        findings.finish(exit_code=exit_code)
    console.print(", ".join(f"{count} {label}" for label, count in sorted(counts.items())))
    if exit_code:
        raise click.exceptions.Exit(1)


# --- Reframe (Phase 20) ------------------------------------------------------


def _report_reframe_funnel(stats, manager) -> None:
    """The three file counts across the pipeline, and the two ratios (Phase 24).

    **Two percentages, never one.** The merge's own work is `_md_files` ->
    `_reframed_md_files` -- 8,639 Markdown files into 747 pages across the pilot,
    91.4%. End-to-end from the source tree is 13,564 -> 747, 94.5%, and most of
    the difference between the two figures is `convert` declining to emit a file
    at all rather than anything being compressed. Printing only the second would
    credit the merge with the converter's skips; printing only the first would
    withhold the number that was actually asked for.

    Summed over every result carrying a measurement, so a `--force`-less re-run
    over unchanged trees prints the same funnel as the run that built them. Rows
    whose catalog columns are blank contribute nothing to either end: a version
    this run did not reach must not deflate the ratio for the ones it did.
    """
    if manager is None:
        # `--input` against a standalone folder. There is no catalog row to read
        # the two "before" counts off, and a funnel with one of three columns is
        # not a funnel.
        return
    doc_files = md_files = 0
    for result in stats.results:
        if not result.reframed_md_files:
            continue
        version = manager.get_version(result.slug, result.version)
        if version is None:
            continue
        doc_files += version.doc_files or 0
        md_files += version.md_files or 0
    merged = stats.reframed_md_files
    if not merged or not md_files:
        return
    console.print(
        f"[dim]Files: {doc_files} source doc -> {md_files} converted -> {merged} merged "
        f"({_pct(md_files, merged)} fewer at the merge, {_pct(doc_files, merged)} end to end); "
        f"{stats.reframed_files} file(s) standing in the measured merged tree(s).[/dim]"
    )


def _pct(before: int, after: int) -> str:
    """`before -> after` as a reduction. Blank when there is no denominator."""
    return f"{(1 - after / before) * 100:.1f}%" if before else "-"


def _report_reframe(stats, findings, manager=None) -> None:
    """The five-outcome summary, the merge ratio, the funnel, and the findings tally."""
    from docushift.reframe import ReframeOutcome

    table = Table(title="Reframe")
    table.add_column("Outcome")
    table.add_column("Versions", justify="right")
    for outcome, label in (
        (ReframeOutcome.REFRAMED, "Reframed"),
        (ReframeOutcome.CURRENT, "Already current"),
        (ReframeOutcome.NOT_FLARE, "Not Flare or DITA (skipped)"),
        (ReframeOutcome.NO_OUTPUT, "No converted tree"),
        (ReframeOutcome.FAILED, "Failed"),
    ):
        table.add_row(label, str(stats.count(outcome)))
    console.print(table)
    if stats.topics:
        console.print(f"[dim]{stats.topics} topic(s) read into {stats.pages} page(s).[/dim]")
    _report_reframe_funnel(stats, manager)
    # R6's queue is the stage's one hand-off to a human, so the count goes in the
    # summary rather than only in the note. Named per version, because a writer
    # works one doc set at a time.
    if stats.queued:
        console.print(f"[dim]{stats.queued} page(s) queued for editorial review:[/dim]")
        for result in stats.reframed:
            if result.queued:
                console.print(
                    f"[dim]  {result.slug}@{result.version}: {result.queued} of "
                    f"{result.pages} -- see review-queue.csv[/dim]"
                )

    # `NOT_FLARE` is counted and never named. It is the overwhelming majority of any
    # full-catalog selection and naming it would bury the rows that need reading --
    # the opposite call to `ENGINE_UNKNOWN` in `convert`, which is rare and is a
    # to-do. `NO_OUTPUT` is named: it means somebody expected a merge and the
    # conversion has not run.
    for result in stats.results:
        if result.outcome is ReframeOutcome.NO_OUTPUT:
            console.print(f"[yellow]![/yellow] {result.slug}@{result.version}: {result.message}")
    for result in stats.failures:
        console.print(f"[red]x[/red] {result.slug}@{result.version}: {result.message}")

    summary = findings.summary()
    if summary:
        console.print(f"[dim]Findings: {summary}.[/dim]")


@main.command()
@_scope_options
@click.option("--force", is_flag=True, help="Re-merge even if the converted tree and policy are unchanged.")
@click.option("--dry-run", is_flag=True, help="List what would be reframed without writing.")
@click.option("--renormalize", is_flag=True,
              help="Recompute every page name, ignoring rename-map.csv. Published URLs will move.")
@click.option("--input", "input_dir", type=DIR_PATH, default=None, help="Reframe a standalone converted folder.")
@click.option("--output", "output_dir", type=DIR_PATH, default=None, help="Destination for the merged GFM.")
@click.pass_context
def reframe(ctx, bu, family, product, version, batch, select_all, force, dry_run, renormalize,
            input_dir, output_dir) -> None:
    """Merge granular Flare topics into fewer, larger pages in reframed/.

    Runs over the same selection as `convert`, and skips every version whose engine
    is not Flare -- a doc set whose topics are already page-sized is counted, not
    warned about. The converted tree is read and never written to, so a boundary
    rule can be tuned and the merge re-run without re-converting anything.
    """
    _primary_only(ctx, "reframe")
    from docushift.reframe import ReframeOutcome, Reframer, ReframeStats, reframes

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    manager = _catalog_manager(ctx)

    _input_options(input_dir, output_dir, product, version)

    pairs = _download_selection(manager, bu, family, product, version, batch, select_all)
    if not pairs:
        _no_selection("reframe")

    if dry_run:
        # The Reframer's own resolution, so the Pinned column shows an automatic
        # pin too (Phase 42). Constructing one reads config and writes nothing.
        planner = Reframer(cfg, manager)
        table = Table(title=f"Would reframe ({len(pairs)})")
        for column in ("Product", "Version", "Engine", "Converted", "Cap", "Pinned", "Target"):
            table.add_column(column)
        for found, ver in pairs:
            policy = planner._policy(found)
            source = input_dir or cfg.output_path(found.bu, found.family, found.slug, ver.version)
            target = output_dir or cfg.reframed_path(found.bu, found.family, found.slug, ver.version)
            merged = reframes(ver.engine, policy)
            table.add_row(
                found.slug,
                ver.version,
                str(ver.engine) if merged else f"[dim]{ver.engine}[/dim]",
                "present" if source.is_dir() else "[yellow]missing[/yellow]",
                str(policy.max_words) if merged else "[dim]-[/dim]",
                planner.pin_for(found, ver) or "[dim]-[/dim]",
                str(target) if merged else "[dim]skipped[/dim]",
            )
        console.print(table)
        return

    findings = FindingsRun("reframe", batch=batch or "", store=manager.state).start()
    reframer = Reframer(cfg, manager, findings=findings, renormalize=renormalize)
    console.print(f"Reframing {len(pairs)} version(s)...")

    def on_result(result) -> None:
        if result.outcome is ReframeOutcome.REFRAMED:
            console.print(
                f"  [green]v[/green] {result.slug}@{result.version} "
                f"{result.topics} topic(s) -> {result.pages} page(s)"
            )
        elif result.outcome is ReframeOutcome.FAILED:
            console.print(f"  [red]x[/red] {result.slug}@{result.version}")

    # In a `finally`, as `convert` has it (R12-09; X2-05 is the reframe case):
    # an exception after `start()` left the run open as `report --run last`.
    failed = 1
    try:
        stats = _run_rows(
            pairs, input_dir,
            lambda found, ver: reframer.reframe_one(found, ver, force=force, source=input_dir,
                                                    output=output_dir),
            lambda: reframer.reframe_many(pairs, force=force, on_result=on_result),
            ReframeStats, on_result,
        )

        # The exit gate `sync` and `validate` use. `convert` gates on failed rows
        # only (R12-06), not on error findings. The difference is what an error
        # means: a converter error is one topic in a tree somebody will read a
        # report about, and a Reframe error is a merge that produced pages nobody
        # should publish. Integration plan §7 Q4.
        # Rows *and* findings, the shape `sync` settled on: a version can fail on
        # an `OSError` that no register code claims, and that row is still a doc
        # set with no merged tree.
        failed = len(stats.failures) or findings.counts()[Severity.ERROR]
    finally:
        findings.finish(exit_code=1 if failed else 0)
    # No manager for `--input`: that path names a catalog row only to key the
    # metadata, and the folder it merged is not the one the row was measured from.
    _report_reframe(stats, findings, manager if input_dir is None else None)
    if failed:
        raise click.exceptions.Exit(1)


def _who(result) -> str:
    """`ems@8.6.0`, or plain `ems` for a row about the product rather than a version.

    6d's `archives` folder spans every version a product ever had, so it carries no
    version string -- and `ems@` reads as a version this tool failed to name.
    """
    return f"{result.slug}@{result.version}" if result.version else result.slug


def _report_sync(stats, findings) -> None:
    """The five-outcome summary, what was written above the versions, and findings.

    Counted in **rows, not versions**, since 6c: a run reports one row per
    (version, doc-class) that had something to say, so a version with converted
    help and two folders of PDFs contributes three. The per-doc-class column is
    what makes that readable rather than merely inflated.

    6d's two columns come last and are not `DOC_CLASSES`: they are the other tree,
    and `archives` is not even per-version. They appear only for the products that
    have them -- 13 of 422 for `api-references` -- so the common run's table is the
    same width it was.
    """
    from docushift.sync import API_REFERENCES, ARCHIVES, DOC_CLASSES, SyncOutcome

    columns = (*DOC_CLASSES, API_REFERENCES, ARCHIVES)
    seen = [name for name in columns if any(r.doc_class == name for r in stats.results)]
    table = Table(title="Sync")
    table.add_column("Outcome")
    table.add_column("Rows", justify="right")
    for name in seen:
        table.add_column(name, justify="right")
    for outcome, label in (
        (SyncOutcome.SYNCED, "Synced"),
        (SyncOutcome.CURRENT, "Already current"),
        (SyncOutcome.MAPS_REFRESHED, "Maps refreshed"),
        (SyncOutcome.NO_OUTPUT, "No source tree"),
        (SyncOutcome.SKIPPED, "Skipped"),
        (SyncOutcome.FAILED, "Failed"),
    ):
        rows = [r for r in stats.results if r.outcome is outcome]
        table.add_row(
            label,
            str(len(rows)),
            *[str(sum(1 for r in rows if r.doc_class == name)) for name in seen],
        )
    console.print(table)
    if stats.files:
        console.print(f"[dim]{stats.files} file(s), {_gb(stats.bytes)} copied.[/dim]")
    console.print(
        f"[dim]{stats.products} product metadata.yml, {stats.dropdowns} version.yml written.[/dim]"
    )
    # 20d. Which tree a version published from is not recoverable from the target --
    # a merged tree and a converted one are both just Markdown once copied -- and it
    # is the one fact somebody reading this report after a pilot needs.
    merged = sorted({r.slug for r in stats.results if r.merged and r.outcome is SyncOutcome.SYNCED})
    if merged:
        console.print(f"[dim]Published merged (Stage 6b): {', '.join(merged)}.[/dim]")
    # 20d.1. Said here rather than raised as a finding: an empty `publish_base_url`
    # is the expected shipped state, so a warning on every correct run would train
    # people to skip it. The count is what makes the search-and-replace tractable.
    if stats.redirect_maps:
        where = f"under {stats.redirect_base}" if stats.redirect_base \
            else "tree-rooted (no publish_base_url set)"
        console.print(
            f"[dim]{stats.redirect_rows} redirect(s) in {stats.redirect_maps} "
            f"published map(s), {where}.[/dim]"
        )

    # Named individually rather than counted, the rule `convert` follows: these are
    # exactly the rows somebody has to look at.
    for path in stats.unparsed:
        console.print(f"[yellow]![/yellow] {path}: could not be parsed, left unchanged")
    expected = [r for r in stats.results if r.outcome is SyncOutcome.NO_OUTPUT and r.expected]
    if expected:
        console.print(f"[dim]{len(expected)} PDF-only version(s): no online help to publish; "
                      f"their documents publish as usual.[/dim]")
    for result in stats.results:
        if result.outcome in (SyncOutcome.NO_OUTPUT, SyncOutcome.SKIPPED) and not result.expected:
            console.print(f"[yellow]![/yellow] {_who(result)}: {result.message}")
    for result in stats.failures:
        console.print(f"[red]x[/red] {_who(result)}: {result.message}")

    summary = findings.summary()
    if summary:
        console.print(f"[dim]Findings: {summary}.[/dim]")


@main.command()
@_scope_options
@click.option("--target-dir", type=DIR_PATH, required=True, help="Target GitHub workspace directory.")
@click.option("--force", is_flag=True, help="Re-copy even where the published tree already matches.")
@click.option("--dry-run", is_flag=True, help="Show what would be copied without writing.")
@click.pass_context
def sync(ctx, bu, family, product, version, batch, select_all, target_dir, force, dry_run) -> None:
    """Distribute converted output and shipped documents into a target workspace.

    Runs over the same selection as `convert`: a version with no output tree is a
    report line, not an abort. Places all four doc-classes -- `online-help` from
    the converted tree, and `user-guides`, `release-information` and
    `reference-documents` from the *extracted* one, so a version that never
    converted still publishes the PDFs it shipped.

    Writes a second tree where the family has one: `api-references/` (copied
    verbatim from the extracted package) and `archives/` (built from the catalog's
    archived rows) go to the `-resources` sibling. English only -- the localized
    tree carries every language and an API reference has none.

    Filesystem only. This writes the trees and reports what it wrote; it creates no
    repository and runs no git command (`architecture.md` §6.0).
    """
    from docushift.sync import ONLINE_HELP, WorkspaceDistributor
    from docushift.sync.distributor import NO_HTML_HELP

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    manager = _catalog_manager(ctx)

    pairs = _download_selection(manager, bu, family, product, version, batch, select_all)
    if not pairs:
        _no_selection("sync")

    distributor = WorkspaceDistributor(cfg, manager)

    if dry_run:
        from docushift.sync import apirefs, router
        from docushift.sync import archives as archive_index
        from docushift.sync import documents as document_index

        resources = cfg.publishes_resources()
        table = Table(title=f"Would sync ({len(pairs)})")
        for column in ("Product", "Version", "Online help", "Documents", "API refs", "Destination"):
            table.add_column(column)
        refused: list[str] = []
        for found, ver in pairs:
            # X1-12: the run's own decision, not a second one. Testing `output/`
            # said "present" for a product that publishes merged, with no merge
            # or a stale one, and the real run then refused it.
            _source, merged, refusal = distributor._source(found, ver)
            if refusal and merged:
                online_help = "[yellow]refused[/yellow]"
                refused.append(f"{found.slug}@{ver.version}: {refusal}")
            elif refusal == NO_HTML_HELP:
                online_help = "[dim]PDF-only[/dim]"
            elif refusal:
                online_help = "[yellow]missing[/yellow]"
            else:
                online_help = "merged" if merged else "present"
            tree = cfg.extract_path(found.bu, found.family, found.slug, ver.version)
            segment = version_segment(ver.version)
            destination = distributor.doc_class_dir(found, target_dir, ONLINE_HELP) / segment
            # The same base the real run uses, or the dry run would predict
            # folder names the run will not write (Phase 15b).
            content = distributor.content_tree(found, ver, tree) if tree.is_dir() else tree
            grouped = (
                document_index.group(router.route_version(content, ver.engine))
                if tree.is_dir() else {}
            )
            roots = (
                apirefs.select(content, distributor.api_roots(found.slug, ver.version, tree))
                if resources and tree.is_dir() else []
            )
            table.add_row(
                found.slug,
                ver.version,
                online_help,
                ", ".join(f"{name} {len(files)}" for name, files in grouped.items()) or "[dim]-[/dim]",
                ", ".join(root.name for root in roots) or "[dim]-[/dim]",
                str(destination),
            )
        console.print(table)
        for line in refused:
            console.print(f"[yellow]![/yellow] {escape(line)}")

        # Per product, not per version: the folder has no version segment, and one
        # line per selected version would repeat one product's history N times.
        if resources:
            for found in {p.slug: p for p, _ in pairs}.values():
                entries = archive_index.entries_for(found, distributor.archive_path_of(found))
                if entries:
                    console.print(
                        f"[dim]{found.slug}: {len(entries)} archived version(s) -> "
                        f"{distributor.resources_dir(found, target_dir) / archive_index.ARCHIVES}"
                        f"[/dim]"
                    )
        return

    findings = FindingsRun("sync", batch=batch or "", store=manager.state).start()
    distributor.findings = findings
    console.print(f"Syncing {len(pairs)} version(s) into {target_dir}...")

    from docushift.sync import SyncOutcome

    def on_result(result) -> None:
        if result.outcome is SyncOutcome.SYNCED:
            where = f"{result.doc_class}/{result.segment}" if result.segment else result.doc_class
            console.print(
                f"  [green]v[/green] {_who(result)} -> {where} "
                f"{result.files} file(s), {_gb(result.bytes)}"
            )
            if result.renamed:
                console.print(f"    [dim]{len(result.renamed)} case-only rename(s) recorded in git, "
                              f"e.g. {escape(result.renamed[0][0])} -> {escape(result.renamed[0][1])}[/dim]")
            if result.message:
                console.print(f"    [yellow]{escape(result.message)}[/yellow]")
        elif result.outcome is SyncOutcome.MAPS_REFRESHED:
            console.print(f"  [green]v[/green] {_who(result)} -> {result.doc_class}/{result.segment} "
                          f"{result.files} map(s) refreshed in place")
        elif result.outcome is SyncOutcome.FAILED:
            console.print(f"  [red]x[/red] {_who(result)} ({result.doc_class})")

    stats = distributor.sync_many(pairs, target_dir, force=force, on_result=on_result)
    # Phase 15e. `validate` has always exited 1 on an error; `sync` reported six
    # failed versions on screen and exited 0, which tells a batch driver reading
    # the status that six failures were a success. Rows *and* findings: a version
    # can fail on an `OSError` that no register code claims, and that row is still
    # a tree the target directory does not have.
    failed = len(stats.failures) or findings.counts()[Severity.ERROR]
    findings.finish(exit_code=1 if failed else 0)
    _report_sync(stats, findings)
    _refresh_status(manager)
    if failed:
        raise click.exceptions.Exit(1)


@main.command()
@_target_options("Synced workspace to validate.")
@click.option(
    "--check-external",
    is_flag=True,
    help="Also request every absolute URL once. Off by default; no network without it.",
)
@click.option("--dry-run", is_flag=True, help="List what would be walked, reading no file.")
@click.pass_context
def validate(ctx, target_dir, product, version, doc_class, check_external, dry_run) -> None:
    """Check a published workspace for broken links, bad anchors and AEM artifacts.

    Reads the target directory and nothing else. The selectors filter *directory
    names*, not catalog rows, so a tree another machine synced validates with no
    `versions.csv` agreement required -- which is the point, because a published
    tree outlives the row that produced it.

    Exits 1 if and only if it recorded at least one error -- it has no rows to
    fail, so findings are its only gate. Warnings and notes do not change the exit
    code, and a selection that matched no published folder exits 1 like every
    other stage.

    Writes nothing into the target. There is no `--fix`: the published tree is
    regenerated by `sync`, and a repair applied here would be reverted by the next
    run.
    """
    from docushift.validation import Validator

    # The `StateStore` directly, and no `CatalogManager`: §7.1 says this command
    # reads the target and the database records the run. Constructing a catalog
    # here would make a target whose products left `versions.csv` unvalidatable,
    # which is the one tree somebody most wants checked.
    cfg: ConfigManager = ctx.obj["config"]
    # A dry run opens no file, so it cannot miss one.
    if not dry_run:
        _require_long_paths(cfg)
    validator = Validator(target_dir)
    # Phase 80: `--product` takes the catalog slug; the folder is its publish name.
    product = cfg.publish_name(product) if product else product
    selection = validator.selection(product, version, doc_class)
    folders = [folder for entry in selection for folder in entry.versions]
    if not folders:
        console.print(
            f"[yellow]No published version folders match this selection in {target_dir}.[/yellow] "
            f"`docushift status --target-dir {target_dir}` shows what is on the shelf."
        )
        raise click.exceptions.Exit(1)

    if dry_run:
        table = Table(title=f"Would validate ({len(folders)})")
        for column in ("Tree", "Product", "Doc-class", "Version"):
            table.add_column(column)
        for folder in folders:
            table.add_row(folder.tree, folder.slug, folder.doc_class, folder.segment or "[dim]-[/dim]")
        console.print(table)
        residue = sum(len(entry.residue) for entry in selection)
        if residue:
            console.print(f"[dim]{residue} .part folder(s) would be skipped as sync residue.[/dim]")
        return

    findings = FindingsRun("validate", store=cfg.state_store()).start()
    validator.findings = findings
    console.print(f"Validating {len(folders)} published folder(s) in {target_dir}...")

    def on_folder(result) -> None:
        if not result.findings:
            return
        marker = "[red]x[/red]" if result.errors else "[yellow]![/yellow]"
        console.print(
            f"  {marker} {result.folder.relative.as_posix()} "
            f"{len(result.findings)} finding(s), {result.errors} error(s)"
        )

    stats = validator.run(
        product, version, doc_class,
        on_folder=on_folder,
        fetch=_external_fetcher(cfg) if check_external else None,
        selection=selection,
    )
    errors = findings.counts()[Severity.ERROR]
    findings.finish(exit_code=1 if errors else 0)
    _report_validate(stats, findings, check_external)
    if errors:
        raise click.exceptions.Exit(1)


def _external_fetcher(cfg: ConfigManager):
    """`--check-external`'s request policy: HEAD, then GET, then it is dead.

    The docsite's own policy, through `utils/http.py` -- the same retry rules, the
    same `User-Agent`, the same politeness floor the crawler and the downloader
    share. A third copy of the retry configuration is how two of them end up
    disagreeing about what a 429 means.

    Built only when the flag is set, which is what makes "no network without it" a
    property of the code rather than a promise: with the flag off there is no
    session to make a call with.

    HEAD first and GET after, because a meaningful share of documentation hosts
    answer 405 to HEAD, and a linter that called those dead would be reporting on
    the server's taste rather than on the link.
    """
    from docushift.utils.http import Throttle, build_session

    crawl = dict(cfg.load_docsite().get("crawl") or {})
    timeout = float(crawl.get("timeout_seconds", 30))
    throttle = Throttle.from_crawl(crawl)
    session = build_session(crawl, accept="*/*")

    def fetch(url: str) -> bool:
        throttle.wait()
        try:
            response = session.head(url, timeout=timeout, allow_redirects=True)
            if response.status_code == 405 or response.status_code >= 500:
                throttle.wait()
                response = session.get(url, timeout=timeout, allow_redirects=True, stream=True)
                response.close()
            return response.status_code < 400
        except requests.RequestException:
            return False

    return fetch


def _report_validate(stats, findings: FindingsRun, checked_external: bool) -> None:
    """The run's counts, then its findings, grouped the way `report` groups them."""
    table = Table(title="Validate")
    for column, justify in (
        ("Walked", "right"), ("Files", "right"), ("References", "right"),
        ("HTML", "right"), ("External", "right"), ("Tree-rooted", "right"),
        ("Anchors", "right"),
    ):
        table.add_column(column, justify=justify)
    table.add_row(
        f"{stats.folders} folder(s)",
        str(stats.files),
        str(stats.references),
        str(stats.html),
        str(stats.absolute),
        str(stats.tree_rooted),
        f"{stats.anchors_matched}/{stats.fragments}",
    )
    console.print(table)
    if stats.residue:
        console.print(f"[dim]{stats.residue} .part folder(s) skipped as sync residue.[/dim]")
    if stats.dropped:
        console.print(
            f"[dim]{stats.dropped} help identifier(s) dropped against a prior version; "
            f"`docushift csh report --since` lists them.[/dim]"
        )
    if checked_external:
        console.print(f"[dim]{stats.external_checked} distinct external URL(s) requested.[/dim]")

    from docushift.reporting import report as views

    rows = [
        {"stage": str(f.stage), "severity": str(f.severity), "code": f.code,
         "slug": f.slug, "version": f.version, "path": f.path,
         "message": f.message, "count": f.count}
        for f in findings.all
    ]
    for stage_group in views.group(rows):
        for code_group in stage_group.codes:
            colour = {"error": "red", "warning": "yellow"}.get(code_group.severity, "dim")
            console.print(
                f"[{colour}]{code_group.code}[/{colour}] "
                f"{len(code_group.rows)} row(s), {code_group.occurrences} occurrence(s)"
            )
            # Errors are named individually -- they are exactly the rows somebody
            # has to look at, and the gate is about them. Warnings and notes are
            # counted here and read back with `report --run last`.
            if code_group.severity != str(Severity.ERROR):
                continue
            for row in code_group.rows:
                console.print(
                    f"  [red]x[/red] {escape(str(row['path']))}: {escape(str(row['message']))}"
                )

    summary = findings.summary()
    console.print(f"[dim]Findings: {summary or 'none'}.[/dim]")


# ---------------------------------------------------------------------------
# Context-sensitive help, as the shelf has it (Phase 7c)
# ---------------------------------------------------------------------------


@main.group("csh")
def csh_group() -> None:
    """Context-sensitive help on a published tree: what is mapped, and what moved.

    Takes `--target-dir` like `validate`, and reads the catalog nowhere. That is a
    deliberate override of the original plan's "coverage across a batch": a batch
    is a `versions.csv` column, and `docushift report --run last --code
    CSH_UNRESOLVED` already answers "did CSH come through for the batch I just
    converted" from the run's own findings. What had no reader is the shelf --
    which identifiers are published, where they point, and what changed since the
    version before.
    """


def _published(target_dir: Path, product, version, doc_class, command: str):
    """The walk every `csh` subcommand starts with. Exits 1 on an empty selection.

    **The `-resources` sibling is skipped.** `transforms/csh.py` writes `csh.yml`
    into the version's Markdown output root, which `sync` places in the docs tree
    and nowhere else; the resources tree holds copied API-reference trees and the
    archive index, neither of which has a help map or ever will. Walking it would
    double the row count of `csh report` to print zeroes, and would build a
    `FolderIndex` over a Javadoc frame set to look for frontmatter that is not
    there.
    """
    from docushift.validation.tree import walk

    # Phase 80: `--product` takes the catalog slug; the folder is its publish name.
    if product:
        product = click.get_current_context().obj["config"].publish_name(product)
    selection = [
        entry for entry in walk(target_dir, product, version, doc_class)
        if not entry.is_resources
    ]
    if not any(entry.versions for entry in selection):
        console.print(
            f"[yellow]No published version folders match this selection in "
            f"{target_dir}'s docs tree(s).[/yellow] `{command}` reads the docs tree "
            f"only -- a help map is never published into `-resources`. "
            f"`docushift status --target-dir {target_dir}` shows what is on the shelf."
        )
        raise click.exceptions.Exit(1)
    return selection


@csh_group.command("list")
@_target_options()
@click.option(
    "--identifier",
    default=None,
    help="Look one identifier up across every published version in the selection.",
)
def csh_list(target_dir: Path, product, version, doc_class, identifier) -> None:
    """Every help identifier in the selection, with its target and whether it is there.

    `--identifier` is the query worth building the command for. A support engineer
    arrives with "the Help button for `Gateway.BusinessAgreements` is broken in
    6.11.0" and wants to know where it went; this answers that across the whole
    shelf in one call. Without it the command is `cat csh.yml` with extra steps.

    The lookup is byte-exact, because `GatewayInstances` and `gatewayInstances` are
    two different live help targets in the corpus (`design.md` §9.1). A case-only
    near-miss is reported as such rather than matched.
    """
    from docushift.validation import csh as check

    selection = _published(target_dir, product, version, doc_class, "csh list")
    maps = [
        check.load(folder)
        for entry in selection for folder in entry.versions if folder.segment
    ]
    if identifier is not None:
        _csh_lookup(maps, identifier)
        return

    total = sum(len(found.entries) for found in maps)
    carrying = [found for found in maps if found.entries]
    if total > _CSH_LIST_LIMIT:
        console.print(
            f"[yellow]{total} identifiers across {len(carrying)} version folder(s) "
            f"-- too many to read.[/yellow] Narrow with --product/--version, or use "
            f"--identifier to look one up."
        )
        for found in carrying:
            console.print(
                f"  {found.folder.relative.as_posix()}  "
                f"[bold]{len(found.entries)}[/bold] identifier(s)"
            )
        return

    if not carrying:
        console.print(
            f"[dim]No `csh.yml` in {len(maps)} version folder(s). "
            f"A version whose package shipped no help map gets no file (§9.4).[/dim]"
        )
        return
    for found in carrying:
        table = Table(title=found.folder.relative.as_posix())
        table.add_column("Identifier")
        table.add_column("Target")
        table.add_column("On disk", justify="center")
        for key in sorted(found.entries):
            target = found.entries[key]
            there = (found.folder.path / target.partition("#")[0]).is_file()
            table.add_row(key, target, "[green]yes[/green]" if there else "[red]no[/red]")
        console.print(table)


# Above this, a listing stops being something a person reads and the command says
# so instead of filling the scrollback. The corpus's largest single map is 223
# identifiers, so a whole product's versions fit and a whole tree does not.
_CSH_LIST_LIMIT = 400


def _csh_lookup(maps, identifier: str) -> None:
    """`--identifier`: every version that carries it, and every one that nearly does."""
    hits = [(found, found.entries[identifier]) for found in maps if identifier in found.entries]
    folded = identifier.lower()
    near = [
        (found, key) for found in maps for key in found.entries
        if key != identifier and key.lower() == folded
    ]
    if not hits and not near:
        console.print(
            f"[yellow]{identifier} is in no published `csh.yml` in this selection.[/yellow]"
        )
        return
    if hits:
        table = Table(title=identifier)
        table.add_column("Product")
        table.add_column("Version")
        table.add_column("Target")
        table.add_column("On disk", justify="center")
        for found, target in hits:
            there = (found.folder.path / target.partition("#")[0]).is_file()
            table.add_row(
                found.folder.slug, found.folder.segment or "-", target,
                "[green]yes[/green]" if there else "[red]no[/red]",
            )
        console.print(table)
    # Named rather than matched: two identifiers differing only in case are two
    # help targets, and silently folding them is how one Help button answers for
    # the other.
    for found, key in near:
        console.print(
            f"[dim]{found.folder.slug}@{found.folder.segment or '-'} carries "
            f"[bold]{key}[/bold], which differs only in case.[/dim]"
        )
    versions = {found.folder.segment for found, _ in hits}
    missing = [
        found.folder for found in maps
        if found.entries and found.folder.segment not in versions
    ]
    for folder in missing:
        console.print(
            f"[yellow]![/yellow] {folder.slug}@{folder.segment} has a help map "
            f"and does not carry {identifier}."
        )


@csh_group.command("report")
@_target_options()
@click.option(
    "--since",
    default=None,
    help="Print the full diff of one product's map against this version, identifier by identifier.",
)
def csh_report(target_dir: Path, product, version, doc_class, since) -> None:
    """Coverage across the shelf, and what changed between versions.

    One row per product: how many versions are published, how many carry a map,
    how many distinct identifiers and target pages there are, and how many
    identifiers were lost against the version below.

    `--since` prints the §7.6 comparison **in full** -- dropped, added and
    retargeted, every identifier named. That is the half the finding cannot carry:
    `CSH_IDENTIFIER_DROPPED` is one row per version with the magnitude in its
    count, because 784 per-identifier rows over the corpus would be 376 from two
    products re-keying their help. The register carries the magnitude; this
    carries the detail.
    """
    from docushift.validation import csh as check

    selection = _published(target_dir, product, version, doc_class, "csh report")
    coverages = [check.coverage(entry) for entry in selection if entry.versions]

    if since is not None:
        _csh_since(coverages, since)
        return

    table = Table(title=f"CSH coverage in {target_dir}")
    for column, justify in (
        ("Product", "left"), ("Published", "right"), ("Mapped", "right"),
        ("Identifiers", "right"), ("Pages", "right"), ("Compared", "right"),
        ("Dropped", "right"),
    ):
        table.add_column(column, justify=justify)
    for entry in coverages:
        dropped = f"[yellow]{entry.dropped}[/yellow]" if entry.dropped else "0"
        table.add_row(
            entry.slug, str(entry.published), str(entry.mapped), str(entry.identifiers),
            str(entry.pages), str(entry.comparable), dropped,
        )
    console.print(table)
    mapped = sum(entry.mapped for entry in coverages)
    published = sum(entry.published for entry in coverages)
    console.print(
        f"[dim]{mapped} of {published} published version folder(s) carry a help map; "
        f"{sum(e.comparable for e in coverages)} comparable pair(s), "
        f"{sum(e.dropped for e in coverages)} identifier(s) dropped.[/dim]"
    )


def _csh_since(coverages, since: str) -> None:
    """The full diff against one named version. Narrow on purpose."""
    from docushift.utils.slug import version_segment

    wanted = version_segment(since) or since
    shown = 0
    for entry in coverages:
        for change in entry.diffs:
            if change.prior.folder.segment != wanted:
                continue
            shown += 1
            before, after = change.prior.folder, change.current.folder
            console.print(
                f"[bold]{entry.slug}[/bold] {before.segment} -> {after.segment}"
                f"  [dim]({len(change.prior.entries)} -> {len(change.current.entries)} "
                f"identifiers)[/dim]"
            )
            for label, colour, keys in (
                ("dropped", "red", change.dropped),
                ("added", "green", change.added),
                ("retargeted", "yellow", change.retargeted),
            ):
                if not keys:
                    continue
                console.print(f"  [{colour}]{len(keys)} {label}[/{colour}]")
                for key in keys:
                    if label == "retargeted":
                        console.print(
                            f"    {key}: {change.prior.entries[key]} -> "
                            f"{change.current.entries[key]}"
                        )
                    elif label == "dropped":
                        console.print(f"    {key} [dim](was {change.prior.entries[key]})[/dim]")
                    else:
                        console.print(f"    {key} -> {change.current.entries[key]}")
            if change.wholesale:
                console.print(
                    "  [dim]More than 90% of the map went. That is usually a product "
                    "re-keying its help rather than losing it -- 15 of the corpus's 51 "
                    "dropping pairs look like this.[/dim]"
                )
    if not shown:
        console.print(
            f"[yellow]No published version in this selection has {wanted} directly "
            f"below it with a help map.[/yellow] `docushift csh report --target-dir …` "
            f"shows which products have a comparable pair."
        )


@csh_group.command("validate")
@_target_options()
@click.pass_context
def csh_validate(ctx: click.Context, target_dir: Path, product, version, doc_class) -> None:
    """The CSH checks alone: `csh.yml`, the frontmatter mirror, and §7.6's regression.

    Runs exactly the functions `docushift validate` runs -- `validation/csh.py` is
    the only thing in the tool that reads a help map or compares two -- so the two
    commands cannot give different answers. What it does differently is skip the
    link, anchor, asset and artifact passes, which is its whole independent value
    and the phase claims no more for it.

    Gates by §7.4's one rule: exit 1 if and only if it recorded an error. On CSH
    that means a `csh.yml` value naming a file that is not there, or a map that
    would not parse. A dropped identifier is a warning and never fails a run --
    16% of the corpus's version upgrades drop at least one.
    """
    from docushift.validation import csh as check
    from docushift.validation.links import FolderIndex

    cfg: ConfigManager = ctx.obj["config"]
    selection = _published(target_dir, product, version, doc_class, "csh validate")
    findings = FindingsRun("csh validate", store=cfg.state_store()).start()

    folders = 0
    mapped = 0
    for entry in selection:
        rows = list(check.check_regression(entry))
        for folder in entry.versions:
            folders += 1
            found = check.load(folder)
            mapped += int(bool(found.entries))
            rows.extend(check.check_map(found, FolderIndex(folder.path)))
        for finding in rows:
            findings.record(
                finding.code, finding.slug, finding.version, finding.path,
                finding.message, finding.count,
            )
        findings.flush()

    errors = findings.counts()[Severity.ERROR]
    findings.finish(exit_code=1 if errors else 0)
    console.print(
        f"Read {mapped} help map(s) in {folders} published folder(s) in {target_dir}."
    )
    for finding in findings.all:
        colour = {Severity.ERROR: "red", Severity.WARNING: "yellow"}.get(finding.severity, "dim")
        count = f" [dim]x{finding.count}[/dim]" if finding.count > 1 else ""
        console.print(
            f"[{colour}]{finding.code}[/{colour}] "
            f"{escape(str(finding.path))}: {escape(str(finding.message))}{count}"
        )
    console.print(f"[dim]Findings: {findings.summary() or 'none'}.[/dim]")
    if errors:
        raise click.exceptions.Exit(1)


@main.command()
@click.option("--bu", default=None, help="Restrict to a business unit (tibco | ibi).")
@click.option("--family", default=None, help="Restrict to a product family.")
@click.option(
    "--target-dir",
    type=DIR_PATH,
    default=None,
    help="Published workspace to count against. Without it there is no published row.",
)
@click.option("--engines", "by_engine", is_flag=True, help="Report engine resolution and what is still `auto`.")
@click.pass_context
def status(
    ctx: click.Context, bu: str | None, family: str | None, target_dir: Path | None, by_engine: bool
) -> None:
    """Where every version is in the pipeline, read from the catalog and state.db.

    Reports a `Published` row only with `--target-dir`, and counts it from the
    disk. Sync currency is compared against the target and never recorded
    (`architecture.md` §7.2), so the database cannot answer that question and this
    command does not pretend it can.

    Says nothing about findings -- that is `docushift report`. The two commands
    read different sources on purpose, so they cannot give two answers to one
    question.
    """
    from docushift.reporting import status as status_report

    cfg: ConfigManager = ctx.obj["config"]
    manager = _catalog_manager(ctx)

    published = None
    if target_dir is not None:
        published = status_report.published_counts(cfg, manager, target_dir, bu=bu, family=family)

    funnel = status_report.funnel(manager, bu=bu, family=family, published=published)
    if not funnel.catalogued:
        console.print("[yellow]No catalogued versions match. Run `docushift catalog fetch`.[/yellow]")
        return

    scope = ", ".join(filter(None, [f"bu={bu}" if bu else "", f"family={family}" if family else ""]))
    table = Table(title="Status" + (f" ({scope})" if scope else ""))
    table.add_column("Step")
    table.add_column("Versions", justify="right")
    table.add_column("of eligible", justify="right")
    table.add_column("Source", style="dim")
    # The share is measured against the eligible population, so the four gate rows
    # above it have no share to show -- they are what produce the denominator.
    gates = ("Catalogued", "In scope", "Not retired", "Convert eligible")
    for label, count, source in funnel.rows():
        share = f"{count / funnel.eligible:.0%}" if funnel.eligible and label not in gates else ""
        table.add_row(label, str(count), share, source)
    console.print(table)

    if funnel.converted > funnel.extracted:
        # Not a broken funnel: `convert --input` runs a tree this tool never
        # downloaded, so the output rows are real and the two steps above them are
        # genuinely empty. Said plainly, because a step that exceeds the one before
        # it reads as a bug.
        console.print(
            f"[dim]{funnel.converted - funnel.extracted} version(s) were converted from a tree this "
            f"workspace did not extract -- `convert --input`.[/dim]"
        )
    if funnel.errors:
        console.print(
            f"[yellow]{funnel.errors} version(s) carry a recorded error -- "
            f"`docushift report --run last` for what it was.[/yellow]"
        )
    if published is not None and not published:
        console.print(f"[dim]Nothing published under {target_dir} yet.[/dim]")

    if by_engine:
        engines = status_report.engines(manager, bu=bu, family=family)
        engine_table = Table(title="Engines (convert-eligible versions)")
        engine_table.add_column("Engine")
        engine_table.add_column("Versions", justify="right")
        for name, count in engines.rows():
            engine_table.add_row(name, str(count))
        console.print(engine_table)
        # Two lists, not one: `auto` is a detector that has not run, and a named
        # engine with no handler is a scoping call. See design.md invariant 7.
        if engines.undetermined:
            console.print(
                f"[yellow]{len(engines.undetermined)} version(s) still `auto` -- "
                f"run `docushift extract` to detect:[/yellow] "
                + _first(engines.undetermined)
            )
        if engines.unconvertible:
            console.print(
                f"[yellow]{len(engines.unconvertible)} version(s) name an engine with no "
                f"converter:[/yellow] " + _first(engines.unconvertible)
            )


def _first(items: list[str], limit: int = 12) -> str:
    """A long list, trimmed. The emptied-product list in §3.11 is the exception."""
    return ", ".join(items[:limit]) + (f" ... (+{len(items) - limit})" if len(items) > limit else "")


def _minute(stamp: str | None) -> str:
    """`2026-09-15T11:04:09+00:00` -> `2026-09-15 11:04`, so seven columns fit.

    The full stamp stays in the table and in the Markdown export; a run list is
    scanned, and a truncated ISO string with an ellipsis through it is worse than
    no seconds at all.
    """
    if not stamp:
        return ""
    return stamp.replace("T", " ")[:16]


def _resolve_run(store: StateStore, which: str) -> dict:
    """`last`, or a run id. A run that is not there is an error, never an empty report."""
    if which == "last":
        run = store.last_run()
        if run is None:
            raise click.ClickException(
                "No run has been recorded yet. Run a stage command -- `docushift convert`, "
                "`docushift extract` -- and its findings will be here."
            )
        return run
    try:
        run_id = int(which)
    except ValueError:
        raise click.ClickException(f"--run takes `last` or a run id, not '{which}'.") from None
    run = store.get_run(run_id)
    if run is None:
        raise click.ClickException(f"No run {run_id} in state.db. `docushift report --runs` lists them.")
    return run


@main.command()
@click.option("--run", "which_run", default="last", help="Which run to report on: `last` or a run id.")
@click.option("--runs", "list_runs", is_flag=True, help="List recent runs and their finding counts.")
@click.option(
    "--stage",
    # A `Choice`, so `--stage Convert` or a typo cannot read as a clean run
    # (Phase 34, R12-11). Case-insensitive; Click hands back the stored spelling.
    type=click.Choice([str(s) for s in Stage], case_sensitive=False),
    default=None,
    help="Only findings discovered by this stage.",
)
@click.option(
    "--severity",
    type=click.Choice([str(s) for s in Severity]),
    default=None,
    help="Only findings at this severity.",
)
@click.option("--code", default=None, help="Only this finding code, e.g. TOPIC_LINK_DANGLING.")
@click.option(
    "--slug",
    default=None,
    help="Only findings about this product slug, exactly as the run recorded it "
    "(e.g. tibco-enterprise-message-service, not ems).",
)
@click.option("--explain", "explain_code", default=None, help="Describe one code and stop.")
@click.option(
    "--export",
    "export_path",
    type=click.Path(dir_okay=False, path_type=Path),
    default=None,
    help="Write the report as Markdown to this file.",
)
@click.option("--prune", is_flag=True, help="Drop the findings of older runs. Use with --keep.")
@click.option(
    "--keep",
    # Not a bare `int`: a negative value reached the store and ended in a
    # traceback (Phase 34, R12-13).
    type=click.IntRange(min=0),
    default=10,
    show_default=True,
    help="Runs to keep findings for.",
)
@click.pass_context
def report(
    ctx: click.Context,
    which_run: str,
    list_runs: bool,
    stage: str | None,
    severity: str | None,
    code: str | None,
    slug: str | None,
    explain_code: str | None,
    export_path: Path | None,
    prune: bool,
    keep: int,
) -> None:
    """What a run found: the findings register, read back.

    Reads `runs` and `findings` and nothing else -- not the catalog. A report
    resolving a slug against `products.csv` would describe a run in terms of state
    that has changed since the run, which is what the run table exists to prevent
    (`architecture.md` §7.3).

    Never gates. A run that reported errors did its work; exit 1 here means the run
    or the export path was the problem, not what was found.
    """
    from docushift.reporting import report as report_view

    cfg: ConfigManager = ctx.obj["config"]
    store = cfg.state_store()

    if explain_code is not None:
        # Answered from the register, so it needs no run and no database -- which
        # is what makes `--explain` usable on a machine that has run nothing.
        try:
            for line in report_view.explain(explain_code.strip().upper()):
                console.print(line)
        except KeyError:
            raise click.ClickException(
                f"{explain_code} is not a registered finding code. "
                f"`docushift report --explain` takes one of {len(REGISTRY)} codes; "
                f"see docs/planning.md §7.5."
            ) from None
        return

    if prune:
        runs, rows = store.prune_findings(keep)
        console.print(
            f"Pruned {rows} finding(s) from {runs} run(s); "
            f"the newest {keep} keep theirs and every `runs` row is intact."
        )
        return

    if list_runs:
        recent = store.recent_runs()
        if not recent:
            console.print("[yellow]No runs recorded yet.[/yellow]")
            return
        table = Table(title="Recent runs")
        for column in ("Run", "Command", "Batch", "Started", "Finished", "Exit", "Findings"):
            table.add_column(column, justify="right" if column in ("Run", "Exit", "Findings") else "left")
        for row in recent:
            table.add_row(
                str(row["run_id"]),
                row["command"],
                row["batch"] or "",
                _minute(row["started_at"]),
                _minute(row["finished_at"]) or "[yellow]-[/yellow]",
                "" if row["exit_code"] is None else str(row["exit_code"]),
                str(row["findings"]),
            )
        console.print(table)
        return

    if code is not None:
        # Normalised as `--explain` normalises it, and refused when the register
        # does not know it (R12-11): `--code topic_link_dangling` matched nothing
        # and printed a green "Nothing to report". A retired code is still let
        # through when the run holds it -- old runs keep the codes they wrote.
        code = code.strip().upper()
    run = _resolve_run(store, which_run)
    rows = store.query_findings(
        run["run_id"], stage=stage, severity=severity, code=code, slug=slug
    )
    if code is not None and code not in REGISTRY and not store.query_findings(run["run_id"], code=code):
        raise click.ClickException(
            f"{code} is not a registered finding code. `docushift report --explain <CODE>` "
            f"describes one; see docs/planning.md §7.5."
        )
    filters = ", ".join(
        f"{name}={value}"
        for name, value in (("stage", stage), ("severity", severity), ("code", code), ("slug", slug))
        if value
    )

    console.print(f"[bold]{report_view.describe_run(run)}[/bold]")
    if filters:
        console.print(f"[dim]Filtered by {filters}.[/dim]")
    console.print(f"[dim]{report_view.summarize(rows)}.[/dim]")

    if not rows and slug and not store.query_findings(run["run_id"], slug=slug):
        # Said apart from a clean result (R12-11). `report` reads no catalog, so
        # it cannot resolve `ems` to its slug; the likeliest cause of a slug no
        # row in the run carries is a product code typed in its place.
        console.print(
            f"[yellow]No finding in this run is about slug '{escape(slug)}'.[/yellow] "
            f"Findings are keyed on the docs.tibco.com slug "
            f"(`tibco-enterprise-message-service`, not `ems`); `catalog list` shows them."
        )
    elif not rows:
        console.print("[green]Nothing to report for this selection.[/green]")
    for stage_group in report_view.group(rows):
        table = Table(title=stage_group.stage)
        table.add_column("Code")
        table.add_column("Severity")
        table.add_column("Rows", justify="right")
        table.add_column("Occurrences", justify="right")
        table.add_column("Obligation", style="dim")
        for group in stage_group.codes:
            registered = group.registered
            table.add_row(
                group.code,
                group.severity,
                str(len(group.rows)),
                str(group.occurrences),
                registered.obligation if registered is not None else "[yellow]retired code[/yellow]",
            )
        console.print(table)

    # Named individually only when the selection is narrow enough to be read. A
    # convert run over the whole catalog writes tens of thousands of rows, and
    # printing them is how a report stops being read at all.
    if (code or slug) and len(rows) <= 200:
        for row in rows:
            where = f"{row['slug']}@{row['version']}" if row["version"] else row["slug"]
            count = f" x{row['count']}" if (row["count"] or 1) > 1 else ""
            console.print(f"  [dim]{escape(where)}[/dim] {escape(str(row['message']))}{count}")

    if export_path is not None:
        text = report_view.render_markdown(run, rows, filters=filters)
        try:
            export_path.parent.mkdir(parents=True, exist_ok=True)
            textfile.write_text(export_path, text)
        except OSError as exc:
            raise click.ClickException(f"Could not write {export_path}: {exc}") from exc
        console.print(f"Wrote {export_path}")


# ---------------------------------------------------------------------------
# Archived versions (on-demand, outside the pipeline)
# ---------------------------------------------------------------------------


@main.group()
def archive() -> None:
    """Work with archived versions, which the conversion pipeline deliberately skips.

    Archived versions are inventoried in the catalog for a complete product history
    but default to `convert_eligible=false`, so they are never downloaded or
    extracted by `download`/`extract`. This group is the escape hatch for pulling
    one when a question about an old release actually comes up.
    """


@archive.command("list")
@_product_options
@click.pass_context
def archive_list(ctx: click.Context, bu, family, product) -> None:
    """List archived versions and their ZIP endpoints."""
    manager = _catalog_manager(ctx)
    pairs = [
        (found, ver)
        for found, ver in manager.iter_versions(
            bu=bu, family=family, slug=_resolve(manager, product) if product else None
        )
        if ver.is_archived
    ]
    if not pairs:
        console.print("[yellow]No archived versions match.[/yellow]")
        return

    table = Table(title=f"Archived versions ({len(pairs)})")
    for column in ("Product", "Family", "Version", "Released", "Eligible", "ZIP"):
        table.add_column(column)
    for found, ver in pairs:
        table.add_row(
            found.slug,
            found.family,
            ver.version,
            ver.release_date or "-",
            "[green]yes[/green]" if ver.convert_eligible else "[dim]no[/dim]",
            ver.zip_url or "[red]missing[/red]",
        )
    console.print(table)


@archive.command("download")
@click.option("--product", "product", required=True, help="Product to pull (slug or product_code).")
@click.option("--version", required=True, help="Archived version to pull.")
@click.option(
    "--from-file",
    "from_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
    default=None,
    help="File a hand-obtained ZIP at the archive path instead of fetching it.",
)
@click.option("--extract", "do_extract", is_flag=True, help="Also unpack it, within archive/.")
@click.option("--force", is_flag=True, help="Re-download even if the archived ZIP is already present.")
@click.pass_context
def archive_download(ctx, product, version, from_file, do_extract, force) -> None:
    """Pull one archived version's ZIP into families/<family>/archive/.

    Outside the pipeline's working set on purpose: an archived ZIP in `downloads/`
    would look to `extract` like a package awaiting conversion. `--extract` unpacks
    within `archive/` for the same reason, never into `extracted/`.
    """
    from docushift.downloader import PackageDownloader
    from docushift.extractor import UnsafeArchiveError, safe_extract

    cfg: ConfigManager = ctx.obj["config"]
    manager = _catalog_manager(ctx)

    found, ver = (
        _ingest_target(manager, product, version, archived=True)
        if from_file else _archive_target(manager, product, version)
    )
    target = cfg.archive_path(found.bu, found.family, found.slug, ver.version)
    downloader = PackageDownloader(cfg, manager)

    if from_file:
        try:
            # `pin_manual=False`: `zip_source` states where the *pipeline's* package
            # for a version comes from, and a reference ZIP pulled outside the
            # working set is not that. Pinning here would make `download` skip a
            # version whose real package was never supplied.
            result = downloader.ingest_file(found, ver, from_file, target, pin_manual=False)
        except OSError as exc:
            raise click.ClickException(str(exc)) from exc
        console.print(f"Filed {from_file} -> {result.path}")
    elif target.exists() and not force:
        console.print(f"[dim]Already present: {target}[/dim]")
    else:
        if not ver.zip_url:
            # Archived `zipPath` values are the ones most likely to be missing or
            # stale, which is exactly why the same command takes --from-file.
            raise click.ClickException(
                f"{found.slug}@{ver.version} has no zip_url. Archived endpoints go stale -- "
                f"obtain the ZIP and re-run with --from-file <zip>."
            )
        target.parent.mkdir(parents=True, exist_ok=True)
        console.print(f"Fetching {ver.zip_url}")
        try:
            result = downloader.fetch_to(ver.zip_url, target)
        except OSError as exc:
            raise click.ClickException(str(exc)) from exc
        console.print(f"Wrote {target} [dim]({result.size / 1_048_576:.1f} MiB, sha256 {result.checksum})[/dim]")

    if do_extract:
        destination = target.parent / f"{found.slug}-{ver.version}"
        try:
            written = safe_extract(target, destination)
        except (UnsafeArchiveError, OSError) as exc:
            raise click.ClickException(str(exc)) from exc
        console.print(f"Extracted {written} file(s) -> {destination}")


def _archive_target(manager: CatalogManager, product: str, version: str):
    """Resolves a `(product, version)` that must already be in the catalog."""
    slug = _resolve(manager, product)
    found = manager.get_product(slug)
    if found is None:
        raise click.ClickException(f"No product '{product}' in the catalog.")
    ver = found.versions.get(version)
    if ver is None:
        raise click.ClickException(
            f"No version '{version}' for product '{slug}'. Run `docushift catalog show "
            f"--product {slug}` to see what is catalogued."
        )
    return found, ver


VERIFY_STATUSES = ("not-verified", "stale", "lost", "issues", "logged", "explained", "clean")


@main.command()
@click.option("--target-dir", type=DIR_PATH, default=None,
              help="Folder holding the published repos, e.g. ../ibi-docs-aem. Not needed with --retriage.")
@click.option("--product", "product", default=None, help="Restrict to one product: catalog slug or published folder.")
@click.option("--version", default=None, help="Restrict to one version (9.3.8 or 9-3-8).")
@click.option("--bu", default=None, help="Restrict to one business unit (ibi, tibco).")
@click.option("--family", default=None, help="Restrict to one family.")
@click.option("--latest-only", is_flag=True, help="Only the newest published version of each product.")
@click.option("--status", "statuses", multiple=True, type=click.Choice(VERIFY_STATUSES),
              help="Only versions whose _verify_status is this; repeatable (e.g. not-verified, stale).")
@click.option("--max", "limit", type=int, default=0, help="At most this many versions in this wave.")
@click.option("--skip-published", is_flag=True, help="Local comparison only; do not read the staging site.")
@click.option("--live-sample", type=int, default=20, show_default=True,
              help="docs.tibco.com pages to compare per version; 0 skips the live check.")
@click.option("--redirect-sample", type=int, default=10, show_default=True,
              help="301.yml rows followed per version; 0 checks only that both maps are there.")
@click.option("--seed", type=int, default=None,
              help="Seed for the redirect sample; printed on every run so it can be repeated.")
@click.option("--base-url", default=None,
              help="Staging host for this run; default publishing.yaml's verify_base_urls by BU.")
@click.option("--refresh", is_flag=True, help="Fetch again what cache/verify/ already holds.")
@click.option("--refresh-rebuilt", is_flag=True,
              help="Phase 95: fetch a version again only when staging's 'Last published' day is on or "
                   "after the day the cache last read it; otherwise read it from cache/verify/.")
@click.option("--changed-only", is_flag=True,
              help="Phase 95, with --refresh-rebuilt: in a rebuilt version, fetch again only the pages and "
                   "pictures changed in git since its last check. For re-checks after our own merges.")
@click.option("--workers", type=click.IntRange(min=1), default=None,
              help="Pages fetched at once. Defaults to docsite.yaml's verify.max_concurrent_requests (6).")
@click.option("--dry-run", is_flag=True, help="List the versions this wave would verify, and stop.")
@click.option("--retriage", is_flag=True,
              help="Re-apply verify-triage.yaml to every version's latest stored findings; no request.")
@click.pass_context
def verify(ctx, target_dir, product, version, bu, family, latest_only, statuses, limit, skip_published,
           live_sample, redirect_sample, seed, base_url, refresh, refresh_rebuilt, changed_only, workers,
           dry_run, retriage) -> None:
    """Prove nothing was lost: old pages vs published pages vs staging (Phases 55, 58).

    For every selected published online-help version: each old page's topic, text
    and images against the page it became, and the old TOC's structure against
    `toc.yml` (local); each page and the menu against what the product's staging
    site serves; and a sample of docs.tibco.com pages against the downloaded copy.

    Every version's `301.yml` and its product's are checked for presence, and a
    random sample of rows is followed (Phase 60): the old URL is listed, the target
    page and anchor exist, the page holds the old text, and staging serves it.

    Every version's documents (PDFs, readmes, licences) are checked against its
    package too (Phase 66): each published byte for byte in its doc-class folder,
    listed in that folder's `index.md`, and nothing else there. A version with no
    online help is checked on its documents alone. Local only.

    Each version's result is kept: `reports/verify/<bu>/<slug>/<version>-<date>.csv`
    (one row per old page) and `.html`, a row in `state.db`, and `_verify_status` /
    `_verify_date` in versions.csv. `reports/verify/INDEX.html` shows every published
    version's latest status. Findings listed in `config/verify-triage.yaml` are
    still reported and count as explained. Exits 1 on an unexplained error.

    `docushift --locale en-us verify ...` checks only that language's folders
    (Phase 64); without `--locale`, every published language is checked.

    Phase 77: a finding triaged `logged` is in Jira, to be fixed later; a version
    whose every finding is triaged and one is logged reads `logged`.
    `reports/verify/ISSUES.html` groups every version's latest findings by kind,
    the unlogged first. `--retriage` re-applies the triage file to the stored
    findings and rewrites the statuses and both reports, with no request.
    """
    import datetime
    import random

    from docushift.verify import anchors, report, triage
    from docushift.verify.driver import Verifier
    from docushift.verify.fetch import DEFAULT_WORKERS, Fetcher

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    try:
        triaged = triage.load(cfg.config_dir / "verify-triage.yaml")
    except triage.TriageError as exc:
        raise click.ClickException(str(exc)) from exc
    if retriage:
        _verify_retriage(ctx, cfg, triaged)
        return
    if target_dir is None:
        raise click.UsageError("--target-dir is required (except with --retriage).")
    if changed_only and not refresh_rebuilt:
        raise click.UsageError("--changed-only goes with --refresh-rebuilt.")
    if refresh and refresh_rebuilt:
        raise click.UsageError("--refresh and --refresh-rebuilt: choose one.")
    if seed is None:
        seed = random.SystemRandom().randrange(1_000_000)
    hosts = {} if skip_published else cfg.verify_base_urls()
    base = "" if skip_published else (base_url or "").rstrip("/")
    fetcher = None
    if hosts or base or live_sample > 0:
        docsite = cfg.load_docsite()
        crawl = dict(docsite.get("crawl") or {})
        # The staging and live sites' own politeness, where docsite.yaml gives one;
        # the crawler's floor otherwise. Threads overlap the waiting, not the rate.
        own = dict(docsite.get("verify") or {})
        if own.get("rate_limit_per_second") is not None:
            crawl["rate_limit_per_second"] = own["rate_limit_per_second"]
        for key in ("refusal_rounds", "refusal_wait_seconds", "refusal_max_wait_seconds"):  # Phase 85
            if own.get(key) is not None:
                crawl[key] = own[key]
        workers = workers or int(own.get("max_concurrent_requests") or DEFAULT_WORKERS)
        fetcher = Fetcher(cfg.cache_dir / "verify", crawl, refresh=refresh, workers=workers)
    manager = _catalog_manager(ctx)
    state = cfg.state_store()
    status_of = {(r["slug"], r["version"]): r.get("_verify_status", "") for r in manager.status_rows()}
    findings = FindingsRun("verify", store=state)
    from docushift import repairs as repair_register

    repair_states = {key: row["state"] for key, row in state.repair_rows().items()}
    verifier = Verifier(cfg, manager.load(), state, target_dir, findings, fetcher=fetcher, base_url=base,
                        live_sample=live_sample, triaged=triaged, base_urls=hosts, repair_states=repair_states,
                        redirect_sample=redirect_sample, seed=seed, refresh_rebuilt=refresh_rebuilt,
                        changed_only=changed_only)
    folders = verifier.selection(product, version, bu=bu, family=family, latest_only=latest_only,
                                 statuses=status_of, wanted=tuple(statuses), limit=limit,
                                 locale=cfg.locale if ctx.parent.params.get("locale") else None)
    if not folders:
        console.print(f"[yellow]No published version folders match this selection in {target_dir}.[/yellow]")
        raise click.exceptions.Exit(1)
    if dry_run:
        table = Table(title=f"Would verify ({len(folders)})")
        for column in ("Product", "Version"):
            table.add_column(column)
        for folder in folders:
            table.add_row(folder.slug, folder.segment)
        console.print(table)
        return

    findings.start()
    # Phase 66: each language against its own conversion. A folder in another locale
    # than this run's gets that locale's config, state and findings -- what
    # `docushift --locale ja-jp verify` builds -- so its output map is its own and
    # its result never lands in `state.db` under the English version's key.
    runs = {slugify(cfg.locale): (cfg, state, findings, verifier)}

    def run_for(locale: str):
        key = slugify(locale)
        if key not in runs:
            own = ConfigManager(root_dir=cfg.root_dir, locale=key)
            own_state = own.state_store()
            own_findings = FindingsRun("verify", store=own_state)
            own_findings.start()
            runs[key] = (own, own_state, own_findings, Verifier(
                own, verifier.catalog, own_state, target_dir, own_findings, fetcher=fetcher, base_url=base,
                live_sample=live_sample, triaged=triaged, base_urls=hosts,
                repair_states={k: row["state"] for k, row in own_state.repair_rows().items()},
                redirect_sample=redirect_sample, seed=seed, refresh_rebuilt=refresh_rebuilt,
                changed_only=changed_only))
        return runs[key]

    where = base or ", ".join(f"{b}: {h}" for b, h in sorted(hosts.items())) or "local only"
    console.print(f"Verifying {len(folders)} version(s) ({where}); {len(triaged)} triage entr(ies); "
                  f"redirect sample {redirect_sample}, seed {seed}...")
    day = datetime.date.today().isoformat()
    for folder in folders:
        run_cfg, run_state, run_findings, run_verifier = run_for(folder.locale)
        result = run_verifier.version(folder)
        run_findings.flush()
        if result.skipped:
            console.print(f"  [dim]-[/dim] {folder.relative.as_posix()}: skipped, {result.skipped}")
            continue
        prod = verifier.catalog.products[folder.slug]
        path = report.write_version(cfg.root_dir / "reports", prod.bu, result, day,
                                    locale="" if run_cfg.is_primary_locale() else run_cfg.locale)
        # Phase 58: link targets staging serves under another id, or not at all, kept
        # in one list across products (the primary language's pages only, for now).
        if "+staging" in result.scope and run_cfg.is_primary_locale():
            anchors.write_list(cfg.root_dir / "reports", prod.bu, folder.slug, result.version,
                               result.anchor_targets, result.staging_urls, day)
        run_state.record_verify({
            "slug": folder.slug, "version": result.version, "run_id": run_findings.run_id,
            "at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            "scope": result.scope, "target": str(folder.path), "commit_id": result.commit,
            "pages": len(result.rows), "errors": result.errors, "warnings": result.warnings,
            "explained": result.explained, "outcome": result.outcome,
            "codes": json.dumps(dict(result.codes), sort_keys=True),
            "report": path.relative_to(cfg.root_dir).as_posix(),
        })
        # Phase 59: a clean staging check confirms each repair this version had fixed.
        if "+staging" in result.scope:
            for repair in repair_register.registered():
                if repair.confirm and not result.codes.get(repair.confirm) and run_state.confirm_repair(
                        folder.slug, result.version, repair.id,
                        datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")):
                    console.print(f"    {repair.id} confirmed on staging")
        marker = {"lost": "[red]x[/red]", "issues": "[yellow]![/yellow]", "logged": "[magenta]~[/magenta]"}.get(
            result.outcome, "[green]ok[/green]")
        console.print(f"  {marker} {folder.relative.as_posix()}: {result.outcome}, {len(result.rows)} old page(s), "
                      f"{result.errors} lost, {result.warnings} warning(s), {result.explained} explained")
        if result.fetch_note:
            console.print(f"    staging: {result.fetch_note}")

    _refresh_status(manager)
    index_rows = _verify_index(manager, state)
    _, index_html = report.write_index(cfg.root_dir / "reports", index_rows)
    _write_issues(cfg, manager, state, triaged, repair_states)
    recorded = [f for _, _, run_findings, _ in runs.values() for f in run_findings.recorded]
    totals: Counter = Counter()
    for finding in recorded:
        totals[finding.code] += finding.count
    table = Table(title="verify")
    table.add_column("Finding")
    table.add_column("Count", justify="right")
    for code, count in sorted(totals.items()):
        table.add_row(code, str(count))
    console.print(table)
    if fetcher is not None:
        console.print(f"[dim]{fetcher.requests} request(s) made on {fetcher.workers} thread(s); "
                      f"the rest came from cache/verify/.[/dim]")
    console.print(f"Index: {escape(str(index_html))}")
    _print_progress(index_rows, {verifier.catalog.products[f.slug].bu for f in folders})
    errors = sum(1 for f in recorded if f.severity is Severity.ERROR and "[triage:" not in f.message)
    for _, run_state, run_findings, _ in runs.values():
        run_findings.finish(exit_code=1 if errors else 0)
        if run_state is not state:
            run_state.close()
    if errors:
        raise click.exceptions.Exit(1)


def _write_issues(cfg, manager: CatalogManager, state, triaged, repair_states) -> None:
    """Phase 77: `reports/verify/ISSUES.*` from every version's latest findings."""
    from docushift.verify import issues

    family_of = {slug: p.family for slug, p in manager.load().products.items()}
    current = {(r["slug"], r["version"]) for r in manager.status_rows()
               if r.get("_verify_status") not in ("", "not-verified", "stale")}
    rows = issues.build(state, triaged, repair_states, family_of, current)
    _, html = issues.write(cfg.root_dir / "reports", rows)
    unlogged = sum(1 for r in rows if r["kind"] == "unlogged")
    console.print(f"Issues: {len(rows)} kind(s), {unlogged} not logged in Jira yet: {escape(str(html))}")


def _print_progress(index_rows, bus) -> None:
    """Phase 77: verified / left / outcomes for each BU the wave touched."""
    from docushift.verify import report

    table = Table(title="verify progress")
    columns = ("bu", "published", "verified", "left", *report.OUTCOMES)
    for column in columns:
        table.add_column(column, justify="left" if column == "bu" else "right")
    for row in report.progress(index_rows):
        if row["family"] == "(all)" and row["bu"] in bus:
            table.add_row(*(row[c] for c in columns))
    console.print(table)


def _verify_retriage(ctx, cfg, triaged) -> None:
    """`verify --retriage` (Phase 77): statuses and reports from stored findings, no request."""
    from docushift.verify import issues, report

    manager = _catalog_manager(ctx)
    state = cfg.state_store()
    repair_states = {key: row["state"] for key, row in state.repair_rows().items()}
    changed = issues.retriage(state, triaged, repair_states)
    for slug, version, old, new in changed:
        console.print(f"  {slug} {version}: {old} -> {new}")
    console.print(f"{len(changed)} version(s) changed status; {len(triaged)} triage entr(ies).")
    _refresh_status(manager)
    index_rows = _verify_index(manager, state)
    _, index_html = report.write_index(cfg.root_dir / "reports", index_rows)
    _write_issues(cfg, manager, state, triaged, repair_states)
    console.print(f"Index: {escape(str(index_html))}")
    _print_progress(index_rows, {r["bu"] for r in index_rows})


def _verify_index(manager: CatalogManager, state) -> list[dict[str, str]]:
    """One row per published version: its `_verify_status` and, if verified, its latest result."""
    catalog = manager.load()
    latest = state.verify_latest()
    rows = []
    for status in manager.status_rows():
        if not status.get("_verify_status"):
            continue  # never published: nothing to verify
        key = (status["slug"], status["version"])
        product = catalog.products.get(status["slug"])
        found = latest.get(key) or {}
        codes = json.loads(found.get("codes") or "{}")
        rows.append({
            "bu": product.bu if product else "", "family": product.family if product else "",
            "slug": key[0], "version": key[1], "verify_status": status["_verify_status"],
            "verify_date": status.get("_verify_date", ""), "scope": found.get("scope", ""),
            "pages": str(found.get("pages", "")), "errors": str(found.get("errors", "")),
            "warnings": str(found.get("warnings", "")), "explained": str(found.get("explained", "")),
            "findings": " ".join(f"{c}={n}" for c, n in sorted(codes.items())),
            "commit": found.get("commit_id", ""), "report": found.get("report", ""),
        })
    return rows


@main.group("repair")
def repair_group() -> None:
    """Generic text fixes for versions already published, tracked per version (Phase 59).

    A repair is registered once (`src/docushift/repairs/`): how to find the problem,
    how to rewrite it, and the `verify` finding that confirms it on staging. `census`
    measures every published version, `apply` fixes them in waves, and versions.csv's
    `_repairs_pending` says what each version still needs.
    """


def _repair_or_fail(repair_id: str):
    from docushift import repairs

    found = repairs.get(repair_id)
    if found is None:
        known = ", ".join(r.id for r in repairs.registered())
        raise click.ClickException(f"No repair {repair_id!r}; registered: {known}.")
    return found


def _repairs_index(cfg: ConfigManager, manager: CatalogManager) -> Path:
    from docushift import repairs
    from docushift.repairs import report as repair_report

    _, html = repair_report.write_index(cfg.root_dir / "reports", repairs.registered(),
                                        manager.state.repair_rows(), manager.load())
    return html


@repair_group.command("list")
@click.pass_context
def repair_list(ctx: click.Context) -> None:
    """The register: each repair, its ticket, and how many versions are in each state."""
    from docushift import repairs

    manager = _catalog_manager(ctx)
    rows = manager.state.repair_rows()
    table = Table(title="Repairs")
    for column in ("ID", "Fixes", "Ticket", "needed", "left", "fixed", "confirmed", "none"):
        table.add_column(column, justify="right" if column in ("needed", "left", "fixed", "confirmed", "none")
                         else "left")
    for repair in repairs.registered():
        mine = [r for (_, _, rid), r in rows.items() if rid == repair.id]
        states = Counter(r["state"] for r in mine)
        left = sum(r["remaining"] for r in mine if r["state"] == "needed")
        table.add_row(repair.id, repair.title, repair.ticket, str(states["needed"]), f"{left:,}",
                      str(states["fixed"]), str(states["confirmed"]), str(states["none"]))
    console.print(table)
    if not rows:
        console.print("[dim]No census yet: `docushift repair census --target-dir ...`.[/dim]")


@repair_group.command("census")
@click.option("--target-dir", type=DIR_PATH, required=True, help="Folder holding the published repos.")
@click.option("--repair", "repair_id", default=None,
              help="One repair; default every registered one that is not optional.")
@click.option("--product", "product", default=None, help="Restrict to one product: catalog slug or published folder.")
@click.option("--ref", default=None,
              help="Repo-scope repairs (R004): the git ref to read; default the index (the next commit).")
@click.pass_context
def repair_census(ctx: click.Context, target_dir: Path, repair_id: str | None, product: str | None,
                  ref: str | None) -> None:
    """Count every repair in every published version (read-only; `git grep` per repo)."""
    import datetime

    from docushift import repairs
    from docushift.repairs import run
    from docushift.verify.driver import _number

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    manager = _catalog_manager(ctx)
    catalog = manager.load()
    chosen = ([_repair_or_fail(repair_id)] if repair_id
              else [repair for repair in repairs.registered() if not repair.optional])
    versions = run.published_versions(target_dir, cfg.publish_name(product) if product else None,
                                      cfg.catalog_slug)
    at = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    table = Table(title=f"Census of {len(versions)} published version(s) in {target_dir}")
    for column in ("Repair", "needed", "left", "fixed", "confirmed", "none", "not catalogued"):
        table.add_column(column, justify="left" if column == "Repair" else "right")
    recorded = manager.state.repair_rows()
    for repair in chosen:
        # Versions recorded as no longer needing it are counted exactly (`run.census`).
        exact = {(slug, segment) for (slug, segment) in versions
                 if (row := recorded.get((slug, _number(catalog.products.get(slug), segment) or "", repair.id)))
                 and row["state"] != "needed"}
        counts = (run.census_repo(target_dir, repair, versions, ref) if repair.scope == "repo"
                  else run.census(target_dir, repair, versions, exact))
        states: Counter = Counter()
        left = unknown = 0
        for (slug, segment), count in counts.items():
            number = _number(catalog.products.get(slug), segment)
            if number is None:
                unknown += 1
                continue
            folder = versions[(slug, segment)][0]
            states[manager.state.record_census(slug, number, repair.id, count, at,
                                               target=str(folder.path))] += 1
            left += count
        table.add_row(repair.id, str(states["needed"]), f"{left:,}", str(states["fixed"]),
                      str(states["confirmed"]), str(states["none"]), str(unknown))
    console.print(table)
    _refresh_status(manager)
    console.print(f"Index: {escape(str(_repairs_index(cfg, manager)))}")


@repair_group.command("apply")
@click.argument("repair_id")
@click.option("--target-dir", type=DIR_PATH, required=True, help="Folder holding the published repos.")
@click.option("--product", "product", default=None, help="Restrict to one product: catalog slug or published folder.")
@click.option("--version", default=None, help="Restrict to one version (10.4.0 or 10-4-0).")
@click.option("--bu", default=None, help="Restrict to one business unit.")
@click.option("--family", default=None, help="Restrict to one family.")
@click.option("--max", "limit", type=int, default=0, help="At most this many versions in this wave.")
@click.option("--dry-run", is_flag=True, help="Count what would change; write nothing.")
@click.pass_context
def repair_apply(ctx: click.Context, repair_id: str, target_dir: Path, product, version, bu, family,
                 limit: int, dry_run: bool) -> None:
    """Fix one repair in the versions that need it: published repo, output/ and reframed/ together.

    Only versions the last census found `needed`, and only when that census is newer
    than the version's last sync (otherwise run `repair census` first). Never commits:
    review with `git diff`, then commit and push. Writes
    `reports/repairs/apply-<ID>-<date>.csv`.
    """
    import datetime

    from docushift.repairs import run
    from docushift.utils.csvio import write_rows
    from docushift.utils.slug import version_segment
    from docushift.verify.driver import _number

    repair = _repair_or_fail(repair_id)
    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)
    manager = _catalog_manager(ctx)
    catalog = manager.load()
    status = manager.state.repair_rows()
    events = manager.state.stage_events()
    wanted_segment = version_segment(version) if version else None
    versions = run.published_versions(target_dir, cfg.publish_name(product) if product else None,
                                      cfg.catalog_slug)

    selected, refused = [], []
    for (slug, segment), folders in sorted(versions.items()):
        prod = catalog.products.get(slug)
        number = _number(prod, segment)
        if prod is None or number is None or (wanted_segment and segment != wanted_segment):
            continue
        if (bu and prod.bu != bu) or (family and prod.family != family):
            continue
        row = status.get((slug, number, repair.id))
        if row is None or row["state"] != "needed":
            continue
        placed = events.get((slug, number), {}).get(("sync", "ok"))
        if placed and placed[0] > row["checked_at"]:
            refused.append(f"{slug} {number}: synced after the last census")
            continue
        selected.append((prod, number, folders))
    if limit > 0:
        selected = selected[:limit]
    for line in refused:
        console.print(f"[yellow]skipped[/yellow] {escape(line)} -- run `repair census` first")
    if not selected:
        console.print(f"[yellow]No version needs {repair.id} in this selection.[/yellow]")
        raise click.exceptions.Exit(1 if refused else 0)

    at = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    table = Table(title=f"{repair.id} {'(dry run) ' if dry_run else ''}over {len(selected)} version(s)")
    for column in ("Product", "Version", "files", "fixed (repo)", "fixed (local)", "left"):
        table.add_column(column, justify="left" if column in ("Product", "Version") else "right")
    if repair.scope == "repo":
        _repair_apply_repo(cfg, manager, repair, target_dir, selected, at, dry_run)
        return
    report_rows, failed = [], []
    for prod, number, folders in selected:
        done = run.Applied()
        for folder in folders:
            run.apply_tree(folder.path, repair, dry_run, published=True, into=done)
        for local in (cfg.output_path(prod.bu, prod.family, prod.slug, number),
                      cfg.reframed_path(prod.bu, prod.family, prod.slug, number)):
            if local.is_dir():
                run.apply_tree(local, repair, dry_run, published=False, into=done)
        left = sum(run.count_tree(folder.path, repair) for folder in folders)
        if not dry_run:
            manager.state.record_census(prod.slug, number, repair.id, left, at,
                                        target=str(folders[0].path), fixed=done.published_fixed)
        failed.extend(done.failed)
        for row in done.rows:
            report_rows.append({"slug": prod.slug, "version": number, **row})
        table.add_row(prod.slug, number, str(done.files), f"{done.published_fixed:,}",
                      f"{done.fixed - done.published_fixed:,}", str(left))
    console.print(table)
    if not dry_run:
        report = cfg.root_dir / "reports" / "repairs" / f"apply-{repair.id}-{at[:10]}.csv"
        # One file per repair per (UTC) day, so a second run that day -- one product
        # after another -- adds its rows rather than replacing the first run's.
        if report.is_file():
            import csv

            with report.open(encoding="utf-8-sig", newline="") as handle:
                report_rows = [*csv.DictReader(handle), *report_rows]
        write_rows(report, ["slug", "version", "tree", "published", "files_changed", "fixed"], report_rows)
        _refresh_status(manager)
        console.print(f"Report: {escape(str(report))}\nIndex: {escape(str(_repairs_index(cfg, manager)))}")
        console.print("[dim]Nothing is committed: review with `git diff` in each repo, then commit and push.[/dim]")
    for line in failed:
        console.print(f"[red]failed:[/red] {escape(line)}")
    if failed:
        raise click.exceptions.Exit(1)


def _repair_apply_repo(cfg: ConfigManager, manager: CatalogManager, repair, target_dir: Path,
                       selected: list, at: str, dry_run: bool) -> None:
    """`repair apply` for a repo-scope repair (Phase 83, R004): the git index, not text.

    Per version, `apply_repo` over its published folders in each repo, then its
    targets counted again from the index (`validation.committed`, R004's census),
    so `left` is what the next commit would serve.
    `output/` and `reframed/` are not touched: they already spell the disk's case.
    Writes `reports/repairs/apply-<ID>-<date>.csv`, one row per rename or respelled link.
    """
    from collections import defaultdict

    from docushift.utils.csvio import write_rows
    from docushift.validation import committed

    table = Table(title=f"{repair.id} {'(dry run) ' if dry_run else ''}over {len(selected)} version(s)")
    for column in ("Product", "Version", "renamed", "links respelled", "left"):
        table.add_column(column, justify="left" if column in ("Product", "Version") else "right")
    report_rows, failed = [], []
    for prod, number, folders in selected:
        by_repo: dict[Path, list[Path]] = defaultdict(list)
        for folder in folders:
            by_repo[target_dir / folder.tree].append(folder.path)
        renamed = respelled = 0
        for repo, paths in sorted(by_repo.items()):
            done = repair.apply_repo(repo, paths, dry_run)
            failed.extend(done.failed)
            renamed += len(done.renamed)
            respelled += len(done.rewritten)
            for old, new in done.renamed:
                report_rows.append({"slug": prod.slug, "version": number, "repo": repo.name,
                                    "action": "renamed", "file": old, "line": "", "before": old, "after": new})
            for row in done.rewritten:
                report_rows.append({"slug": prod.slug, "version": number, "repo": repo.name,
                                    "action": "respelled", **row})
        # The version's own folders only: a whole-repo census per version would grep
        # the repo once per version.
        left = 0 if dry_run else sum(
            len(committed.case_rows(target_dir / folder.tree, None,
                                    [folder.path.relative_to(target_dir / folder.tree).as_posix()]))
            for folder in folders)
        if not dry_run:
            manager.state.record_census(prod.slug, number, repair.id, left, at,
                                        target=str(folders[0].path), fixed=renamed + respelled)
        table.add_row(prod.slug, number, str(renamed), str(respelled), "-" if dry_run else str(left))
    console.print(table)
    if not dry_run:
        report = cfg.root_dir / "reports" / "repairs" / f"apply-{repair.id}-{at[:10]}.csv"
        if report.is_file():
            import csv

            with report.open(encoding="utf-8-sig", newline="") as handle:
                report_rows = [*csv.DictReader(handle), *report_rows]
        write_rows(report, ["slug", "version", "repo", "action", "file", "line", "before", "after"], report_rows)
        _refresh_status(manager)
        console.print(f"Report: {escape(str(report))}\nIndex: {escape(str(_repairs_index(cfg, manager)))}")
        console.print("[dim]Staged, not committed: review with `git diff --cached --stat -M` in each repo, "
                      "then commit and push.[/dim]")
    for line in failed:
        console.print(f"[red]failed:[/red] {escape(line)}")
    if failed:
        raise click.exceptions.Exit(1)


@main.command("fix-callouts")
@click.argument("paths", nargs=-1, required=True,
                type=click.Path(exists=True, file_okay=False, path_type=Path))
@click.option("--dry-run", is_flag=True, help="Count what would change; write nothing.")
@click.pass_context
def fix_callouts(ctx: click.Context, paths: tuple[Path, ...], dry_run: bool) -> None:
    """Rewrite `> [!NOTE]` notes as `> **Note:**` in Markdown already written (Phase 56).

    AEM does not render GitHub alerts, so a published note lost its label. This
    applies the converter's current rule to any folder of `.md` files -- the
    published repos, and `output/` and `reframed/` too, or the next `sync` copies
    the old notes back -- with no re-conversion. It also drops a blank line found
    directly after a label. Only those lines change; line endings are kept, code
    samples are left alone, and a second run changes nothing.

    Edits files only: committing and pushing a repo stays with the user. Writes
    `reports/fix-callouts-<date>.csv` unless `--dry-run`. Exits 1 if a file could
    not be read or written.
    """
    import datetime
    import os

    from docushift.transforms import callouts
    from docushift.utils.csvio import write_rows

    cfg: ConfigManager = ctx.obj["config"]
    _require_long_paths(cfg)

    rows: list[dict[str, str]] = []
    failed: list[str] = []
    table = Table(title="fix-callouts" + (" (dry run)" if dry_run else ""))
    for column in ("folder", "files changed", "labels rewritten", "blank lines removed",
                   "table-first notes"):
        table.add_column(column, justify="left" if column == "folder" else "right")

    for root in paths:
        files = markers = blanks = tables = read = 0
        console.print(f"Reading {escape(str(root))}")
        for current, dirs, names in os.walk(root):
            # `.git` holds no page and is the largest folder in a repo.
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(names):
                if not name.lower().endswith(".md"):
                    continue
                path = Path(current) / name
                read += 1
                # One family's converted tree alone is 87,208 pages (Statistica), and
                # the walk is disk-bound: say it is moving.
                if read % 10000 == 0:
                    console.print(f"  {read:,} files read, {files:,} to change")
                try:
                    fixed = callouts.fix_markdown(path.read_bytes().decode("utf-8"))
                    if fixed.changed and not dry_run:
                        path.write_bytes(fixed.text.encode("utf-8"))
                except (OSError, UnicodeDecodeError) as exc:
                    failed.append(f"{path}: {exc}")
                    continue
                if not fixed.changed and not fixed.tables:
                    continue
                files += fixed.changed
                markers += fixed.markers + fixed.folded
                blanks += fixed.blanks
                tables += fixed.tables
                if fixed.tables:
                    console.print(f"[yellow]table-first note, blank line kept:[/yellow] {escape(str(path))}")
                rows.append({
                    "folder": str(root), "file": str(path.relative_to(root)),
                    "labels_rewritten": str(fixed.markers + fixed.folded), "blank_lines_removed": str(fixed.blanks),
                    "table_first_notes": str(fixed.tables),
                    "written": "yes" if fixed.changed and not dry_run else "no",
                })
        table.add_row(escape(str(root)), str(files), str(markers), str(blanks), str(tables))

    console.print(table)
    if not dry_run:
        report = cfg.root_dir / "reports" / f"fix-callouts-{datetime.date.today().isoformat()}.csv"
        write_rows(report, ["folder", "file", "labels_rewritten", "blank_lines_removed",
                            "table_first_notes", "written"], rows)
        console.print(f"Report: {escape(str(report))}")
    for line in failed:
        console.print(f"[red]failed:[/red] {escape(line)}")
    if failed:
        ctx.exit(1)


@main.command()
@click.pass_context
def doctor(ctx: click.Context) -> None:
    """Verify the installation: resolved paths and which project artifacts exist."""
    cfg: ConfigManager = ctx.obj["config"]

    table = Table(title=f"DocuShift {__version__}")
    table.add_column("Artifact")
    table.add_column("Path")
    table.add_column("Present")

    for label, path in [
        ("root", cfg.root_dir),
        ("config", cfg.config_dir),
        ("taxonomy.yaml", cfg.taxonomy_path),
        ("docsite.yaml", cfg.docsite_path),
        ("publishing.yaml", cfg.publishing_path),
        ("aem_templates", cfg.aem_templates_dir),
        ("cache", cfg.cache_dir),
        ("families", cfg.families_dir),
        ("output", cfg.output_dir),
        (cfg.state_db_path.name, cfg.state_db_path),
    ]:
        present = "[green]yes[/green]" if path.exists() else "[yellow]no[/yellow]"
        table.add_row(label, str(path), present)

    console.print(table)

    workspaces = sorted(p.name for p in cfg.families_dir.glob("*") if p.is_dir())
    publishing = cfg.load_publishing()
    # The suffix and the resources line are shown because they are what a workspace
    # name no longer tells you: `families/en-us-tib-messaging/` is not the name of
    # anything that gets published, and a locale change silently drops a whole tree.
    primary = cfg.publishes_resources()
    stem = f"{cfg.locale}-<bu>-<family>" if primary else f"{publishing['localized_prefix']}-<bu>-<family>"
    console.print(
        f"\nlocale: [bold]{cfg.locale}[/bold]  |  publishes to: [bold]{stem}-{publishing['docs_suffix']}[/bold]"
        + ("" if primary else " [dim](localized -- no -resources tree)[/dim]")
    )
    console.print("family workspaces: " + (", ".join(workspaces) if workspaces else "[dim]none yet[/dim]"))

    from docushift.utils.longpath import LONG_PATHS_OFF, long_paths_enabled

    if long_paths_enabled(cfg.cache_dir):
        console.print("long paths: [green]on[/green]")
    else:
        console.print("long paths: [red]off[/red] -- extract, convert, reframe, sync and validate will refuse to run.")
        console.print(LONG_PATHS_OFF, markup=False)


if __name__ == "__main__":
    main()
