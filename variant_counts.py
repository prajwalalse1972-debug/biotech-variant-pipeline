#!/usr/bin/env python3
"""Count variants per gene in the PostgreSQL variant database and plot them.

Pipeline:  query (genes LEFT JOIN variants, GROUP BY gene)  ->  CSV  ->  labelled bar chart

Usage:
    python variant_counts.py                          # top 20 genes, writes outputs/
    python variant_counts.py --top 10                 # only the 10 genes with the most variants
    python variant_counts.py --genes TP53,BRCA1,KRAS  # only the genes you name
    python variant_counts.py --help

The CSV always lists every gene that passes the filters; --top only limits the chart
and the terminal table. The database connection comes from DATABASE_URL (read from
.env next to this script, or from the environment), or from --dsn.
"""

import argparse
import csv
import os
import sys
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import matplotlib

matplotlib.use("Agg")  # render to files only; no display needed

import matplotlib.pyplot as plt  # noqa: E402
import psycopg2  # noqa: E402
from dotenv import load_dotenv  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402
from psycopg2 import errors as pg_errors  # noqa: E402
from psycopg2.extensions import parse_dsn  # noqa: E402

PROJECT_DIR = Path(__file__).resolve().parent
DEFAULT_OUT = PROJECT_DIR / "outputs" / "variant_counts_by_gene.png"
DEFAULT_TITLE = "Variants per gene"
DEFAULT_TOP = 20

# LEFT JOIN keeps genes that have no variants; COUNT(v.variant_id) counts them
# as 0 (COUNT(*) would wrongly count the empty joined row as 1).
COUNTS_SQL = """
    SELECT g.symbol, COUNT(v.variant_id) AS n_variants
    FROM genes AS g
    LEFT JOIN variants AS v ON v.gene_id = g.gene_id
    GROUP BY g.symbol
    ORDER BY n_variants DESC, g.symbol
"""

# One series, so one hue. Text uses neutral inks, never the bar colour.
BAR_COLOR = "#257de0"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID_COLOR = "#e3e3e3"
AXIS_COLOR = "#bdbdbd"

GeneCount = Tuple[str, int]


def describe_dsn(dsn: str) -> str:
    """host:port/dbname for messages, never including the password."""
    try:
        parts = parse_dsn(dsn)
    except psycopg2.ProgrammingError:
        return "(unparseable connection string)"
    host = parts.get("host", "localhost")
    port = parts.get("port", "5432")
    dbname = parts.get("dbname", "?")
    return "{}:{}/{}".format(host, port, dbname)


def fetch_counts(dsn: str) -> List[GeneCount]:
    """Return [(gene_symbol, variant_count), ...], highest count first."""
    conn = psycopg2.connect(dsn, connect_timeout=5)
    try:
        with conn.cursor() as cur:
            cur.execute(COUNTS_SQL)
            return [(symbol, int(n)) for symbol, n in cur.fetchall()]
    finally:
        conn.close()


def select_genes(rows: Sequence[GeneCount], names: str) -> Tuple[List[GeneCount], List[str]]:
    """Keep only the named genes (case-insensitive). Names not in the database come back
    in the second list and are added with a count of 0."""
    wanted = list(dict.fromkeys(n.strip() for n in names.split(",") if n.strip()))
    by_symbol = {symbol.upper(): (symbol, n) for symbol, n in rows}
    chosen = [by_symbol[w.upper()] for w in wanted if w.upper() in by_symbol]
    missing = [w for w in wanted if w.upper() not in by_symbol]
    chosen += [(w.upper(), 0) for w in missing]
    chosen.sort(key=lambda r: (-r[1], r[0]))
    return chosen, missing


def write_csv(rows: Sequence[GeneCount], path: Path) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["gene", "variant_count"])
        writer.writerows(rows)


def print_table(rows: Sequence[GeneCount]) -> None:
    width = max(len("Gene"), max(len(g) for g, _ in rows))
    print("{:<{w}}  {:>8}".format("Gene", "Variants", w=width))
    print("-" * (width + 10))
    for gene, n in rows:
        print("{:<{w}}  {:>8,}".format(gene, n, w=width))
    print("-" * (width + 10))
    print("{:<{w}}  {:>8,}".format("Total", sum(n for _, n in rows), w=width))


def plot_counts(rows: Sequence[GeneCount], out_png: Path, title: str, subtitle: str) -> None:
    """Draw a sorted, value-labelled bar chart and save it as PNG (300 dpi) and SVG."""
    genes = [g for g, _ in rows]
    counts = [n for _, n in rows]
    x = range(len(rows))
    many = len(rows) > 12

    width = min(max(6.5, 0.55 * len(rows) + 2.5), 16)
    fig, ax = plt.subplots(figsize=(width, 4.8))

    bars = ax.bar(x, counts, width=0.62, color=BAR_COLOR, zorder=2)
    ax.bar_label(bars, labels=["{:,}".format(n) for n in counts],
                 padding=3, fontsize=8.5 if many else 9, color=TEXT_PRIMARY)

    # Gene symbols are italicised by HGNC convention.
    ax.set_xticks(list(x))
    ax.set_xticklabels(genes, fontstyle="italic", fontsize=10, color=TEXT_PRIMARY,
                       rotation=45 if many else 0, ha="right" if many else "center",
                       rotation_mode="anchor" if many else "default")
    ax.set_xlabel("Gene", fontsize=10, color=TEXT_SECONDARY, labelpad=8)
    ax.set_ylabel("Number of variants", fontsize=10, color=TEXT_SECONDARY, labelpad=8)

    # Whole-number y ticks with headroom for the value labels.
    top = max(counts) if counts else 0
    ax.set_ylim(0, top * 1.12 if top else 1)
    ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _pos: "{:,}".format(int(v))))

    # Recessive frame: hairline horizontal grid, baseline only.
    ax.yaxis.grid(True, color=GRID_COLOR, linewidth=0.8)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(AXIS_COLOR)
    ax.tick_params(axis="y", length=0, colors=TEXT_SECONDARY, labelsize=9)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_xlim(-0.6, len(rows) - 0.4)

    ax.set_title(title, loc="left", fontsize=13, fontweight="semibold",
                 color=TEXT_PRIMARY, pad=24)
    ax.text(0, 1.035, subtitle, transform=ax.transAxes, fontsize=9.5,
            color=TEXT_SECONDARY, va="bottom")

    fig.tight_layout()
    fig.savefig(out_png, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(out_png.with_suffix(".svg"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def positive_int(value: str) -> int:
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError("must be 1 or more")
    return n


def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Plot the number of variants per gene from the database.")
    p.add_argument("--dsn", default=None,
                   help="PostgreSQL connection URL (default: DATABASE_URL from .env or the environment)")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT,
                   help="output PNG path; an .svg and .csv with the same name are written next to it "
                        "(default: outputs/variant_counts_by_gene.png)")
    p.add_argument("--top", type=positive_int, default=DEFAULT_TOP, metavar="N",
                   help="chart the N genes with the most variants (default: %(default)s); "
                        "the CSV always lists every gene")
    p.add_argument("--genes", default=None, metavar="LIST",
                   help="only these genes, comma-separated, e.g. TP53,BRCA1,KRAS")
    p.add_argument("--exclude-empty", action="store_true",
                   help="leave out genes that have zero variants")
    p.add_argument("--title", default=DEFAULT_TITLE, help="chart title (default: %(default)s)")
    return p.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    load_dotenv(PROJECT_DIR / ".env")  # real environment variables take precedence
    args = parse_args(argv)

    dsn = args.dsn or os.environ.get("DATABASE_URL", "")
    if not dsn:
        print("error: no database connection given.\n"
              "  Copy .env.example to .env (it sets DATABASE_URL), or pass --dsn.",
              file=sys.stderr)
        return 2

    where = describe_dsn(dsn)
    try:
        all_rows = fetch_counts(dsn)
    except psycopg2.OperationalError as exc:
        print("error: could not connect to the database at {}.\n"
              "  Is it running? Start it with:  docker compose up -d\n"
              "  Details: {}".format(where, str(exc).strip()), file=sys.stderr)
        return 1
    except pg_errors.UndefinedTable as exc:
        print("error: the database at {} has no genes/variants tables.\n"
              "  Expected the schema in db/init/01_schema.sql.\n"
              "  Details: {}".format(where, str(exc).strip()), file=sys.stderr)
        return 1

    total_variants = sum(n for _, n in all_rows)
    rows = all_rows
    missing: List[str] = []
    if args.genes:
        rows, missing = select_genes(all_rows, args.genes)
    if args.exclude_empty:
        rows = [r for r in rows if r[1] > 0]
    if not rows:
        print("error: no genes to plot (the database is empty, or no gene matched the filters).",
              file=sys.stderr)
        return 1

    shown = rows[:args.top]
    print_table(shown)
    if len(rows) > len(shown):
        print("... and {:,} more genes in the CSV (use --top to chart more)".format(len(rows) - len(shown)))
    if missing:
        print("Not in the database, shown as 0: " + ", ".join(missing))
    print("Database: {:,} variants across {:,} genes".format(total_variants, len(all_rows)))

    out_png = args.out if args.out.suffix.lower() == ".png" else args.out.with_suffix(".png")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    csv_path = out_png.with_suffix(".csv")
    write_csv(rows, csv_path)

    dbname = parse_dsn(dsn).get("dbname", "database")
    if args.genes:
        subtitle = "{} selected genes  ·  {:,} variants  ·  database: {}".format(
            len(shown), sum(n for _, n in shown), dbname)
    elif len(shown) < len(all_rows):
        subtitle = "Top {} of {:,} genes  ·  {:,} variants in total  ·  database: {}".format(
            len(shown), len(all_rows), total_variants, dbname)
    else:
        subtitle = "{:,} variants across {} genes  ·  database: {}".format(
            total_variants, len(all_rows), dbname)
    plot_counts(shown, out_png, args.title, subtitle)

    print("\nWrote:\n  {}\n  {}\n  {}".format(out_png, out_png.with_suffix(".svg"), csv_path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
