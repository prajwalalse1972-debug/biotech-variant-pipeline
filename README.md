# Biotech variant pipeline

Queries a PostgreSQL database of **real ClinVar variants** for the **number of variants per gene** and draws a labelled bar chart with matplotlib.

```
genes ──┐
        ├─ LEFT JOIN + GROUP BY gene ─→ outputs/variant_counts_by_gene.csv
variants┘                             └→ outputs/variant_counts_by_gene.png / .svg
```

![Variants per gene](outputs/variant_counts_by_gene.png)

## The data

The database holds **65,172 ClinVar variants across 2,328 genes**, loaded automatically the first time the database starts.

| | |
|---|---|
| Source | Kaggle dataset [Genetic Variant Classifications](https://www.kaggle.com/datasets/kevinarvai/clinvar-conflicting) by Kevin Arvai |
| Origin | [ClinVar](https://www.ncbi.nlm.nih.gov/clinvar/) (NCBI), VCF downloaded on 2018-04-07 |
| Genome build | GRCh37 |
| Licence | CC0: Public Domain |
| Coverage | Variants with at least two ClinVar submissions; 16 rows without a gene symbol are left out |

What each variant row holds:

- `chrom`, `pos`, `ref`, `alt`: where the variant is, VCF-style
- `variant_type`: SNV, deletion, duplication, insertion, indel, inversion or microsatellite
- `consequence`: the most severe Sequence Ontology term from VEP, such as `missense_variant`
- `clinical_significance`: `consistent` when ClinVar's submitting labs agree on the classification, `conflicting` when they don't (about 1 in 4 variants)

The repo stores a slimmed copy of the dataset (`db/init/data/clinvar_variants.csv`), so no Kaggle account is needed to run the project. To rebuild it from the original download, see [scripts/prepare_clinvar.py](scripts/prepare_clinvar.py).

## What you need

- **Docker Desktop**, to run the local PostgreSQL database
- **Python 3.9 or newer**
- **Git**, plus the **GitHub CLI** (`gh`) to clone this private repo

## Quick start: macOS / Linux

```bash
cp .env.example .env                  # local DB settings (works as-is)
docker compose up -d --wait           # start Postgres; first start loads the ClinVar data
python3 -m venv .venv                 # skip if .venv already exists
.venv/bin/pip install -r requirements.txt
.venv/bin/python variant_counts.py
```

**Already ran an earlier version with sample data?** The database only loads data the first time it's created, so reload it once: `docker compose down -v`, then `docker compose up -d --wait`.

## Quick start: Windows (PowerShell)

See [WINDOWS_SETUP.md](WINDOWS_SETUP.md) for the full step-by-step guide. In short:

```powershell
copy .env.example .env
docker compose up -d --wait
py -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python variant_counts.py
```

## Options

```
python variant_counts.py                       # the 20 genes with the most variants
python variant_counts.py --top 10              # chart the top 10 instead
python variant_counts.py --genes TP53,BRCA1,BRCA2,KRAS   # only the genes you name
python variant_counts.py --title "ClinVar variants per gene"
python variant_counts.py --out figures/fig2.png   # also writes figures/fig2.svg and fig2.csv
python variant_counts.py --dsn postgresql://user:pass@host:5432/dbname
```

- `--top` limits the chart and the terminal table; the **CSV always lists every gene** that passes the filters.
- `--genes` matches names case-insensitively. A gene that isn't in the database is reported and shown as 0. Add `--exclude-empty` to leave such genes out.

Every run prints the counts table and writes three files:
- **PNG**: 300 dpi, for reports and slides
- **SVG**: vector, for posters or editing
- **CSV**: the numbers behind the chart

## Moving between devices

The project lives in the private GitHub repo `prajwalalse1972-debug/biotech-variant-pipeline`.

```bash
git pull      # before you start work on a device
git add -A && git commit -m "describe the change" && git push   # when you're done
```

The database is **not** copied between devices. Each machine loads the same data from `db/init/` on its first `docker compose up`, so every device ends up with identical data. `.env` and `.venv` stay local to each machine.

## Using your own database

The script expects two tables (see [db/init/01_schema.sql](db/init/01_schema.sql)):

| table | columns used |
|---|---|
| `genes` | `gene_id`, `symbol` |
| `variants` | `gene_id` (foreign key to `genes`) |

Put your server's URL in `.env`:

```
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

If your tables or columns are named differently, edit `COUNTS_SQL` near the top of [variant_counts.py](variant_counts.py).

## Database commands

| task | command |
|---|---|
| start | `docker compose up -d --wait` |
| stop (keeps data) | `docker compose stop` |
| open a SQL prompt | `docker compose exec db psql -U variant_user -d variants` |
| wipe and reload the data | `docker compose down -v` then `docker compose up -d --wait` |

## Troubleshooting

- **"could not connect to the database … Is it running?"**: start Docker Desktop, then run `docker compose up -d --wait`.
- **"port is already allocated"** when starting: another Postgres is using 5432. In `.env`, set `POSTGRES_PORT=5433`, then run `docker compose up -d --wait` again. `DATABASE_URL` picks up the new port automatically.
- **"no database connection given"**: you haven't created `.env` yet. Run `cp .env.example .env` (Windows: `copy .env.example .env`).
- **Still seeing 239 variants, or the SQL in `db/init/` changed but nothing happened**: the init scripts only run when the database volume is first created. Run `docker compose down -v` and start again.

## Project layout

```
variant_counts.py            pipeline: query → CSV → chart
db/init/01_schema.sql        table definitions
db/init/02_load_clinvar.sql  loads the ClinVar data on first start
db/init/data/                the slimmed ClinVar CSV it loads
scripts/prepare_clinvar.py   rebuilds that CSV from the Kaggle download
docker-compose.yml           local PostgreSQL 16
.env.example                 local settings template (copy to .env)
requirements.txt             Python packages
WINDOWS_SETUP.md             step-by-step Windows guide
outputs/                     generated charts and CSVs
```
