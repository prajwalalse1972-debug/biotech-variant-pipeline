# Biotech variant pipeline

Queries a PostgreSQL variant database for the **number of variants per gene** and draws a labelled bar chart with matplotlib.

```
genes ──┐
        ├─ LEFT JOIN + GROUP BY gene ─→ outputs/variant_counts_by_gene.csv
variants┘                             └→ outputs/variant_counts_by_gene.png / .svg
```

![Variants per gene](outputs/variant_counts_by_gene.png)

> **Sample data:** the local database is filled with **synthetic** variants (real gene names and GRCh38 coordinates, randomly generated variants) for development and testing. It is not patient data and is not from ClinVar. To use real data, point `DATABASE_URL` at your own server (see below).

## What you need

- **Docker Desktop**, to run the local PostgreSQL database
- **Python 3.9 or newer**
- **Git**, plus the **GitHub CLI** (`gh`) to clone this private repo

## Quick start: macOS / Linux

```bash
cp .env.example .env                  # local DB settings (works as-is)
docker compose up -d --wait           # start Postgres; first start loads the sample data
python3 -m venv .venv                 # skip if .venv already exists
.venv/bin/pip install -r requirements.txt
.venv/bin/python variant_counts.py
```

## Quick start: Windows (PowerShell)

1. Install the tools (one time):
   ```powershell
   winget install Git.Git
   winget install GitHub.cli
   winget install Python.Python.3.12
   winget install Docker.DockerDesktop
   ```
   Then open **Docker Desktop** once and let it finish starting (it uses WSL 2). Open a **new** PowerShell window afterwards so the new commands are on your PATH.

2. Sign in to GitHub with the account that owns this repo, then clone it:
   ```powershell
   gh auth login                 # GitHub.com → HTTPS → Yes (authenticate Git) → web browser
   gh repo clone prajwalalse1972-debug/biotech-variant-pipeline
   cd biotech-variant-pipeline
   ```

3. Set up and run:
   ```powershell
   copy .env.example .env
   docker compose up -d --wait
   py -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   .venv\Scripts\python variant_counts.py
   ```

If PowerShell blocks scripts, you don't need to "activate" the venv. The commands above call `.venv\Scripts\python` directly.

## Options

```
python variant_counts.py                    # all genes
python variant_counts.py --top 5            # only the 5 genes with the most variants
python variant_counts.py --exclude-empty    # drop genes with 0 variants
python variant_counts.py --title "Somatic variants per gene (cohort A)"
python variant_counts.py --out figures/fig2.png   # also writes figures/fig2.svg and fig2.csv
python variant_counts.py --dsn postgresql://user:pass@host:5432/dbname
```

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

The database is **not** copied between devices. Each machine rebuilds it from `db/init/*.sql` on the first `docker compose up`, so both devices end up with identical data. `.env` and `.venv` stay local to each machine; recreate them with the setup steps above.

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
| wipe and reload the sample data | `docker compose down -v` then `docker compose up -d --wait` |

## Troubleshooting

- **"could not connect to the database … Is it running?"**: start Docker Desktop, then run `docker compose up -d --wait`.
- **"port is already allocated"** when starting: another Postgres is using 5432. In `.env`, set `POSTGRES_PORT=5433`, then run `docker compose up -d --wait` again. `DATABASE_URL` picks up the new port automatically.
- **"no database connection given"**: you haven't created `.env` yet. Run `cp .env.example .env` (Windows: `copy .env.example .env`).
- **Changed the SQL in `db/init/` but nothing happened**: the init scripts only run when the database volume is first created. Run `docker compose down -v` and start again.

## Project layout

```
variant_counts.py      pipeline: query → CSV → chart
db/init/01_schema.sql  table definitions
db/init/02_seed.sql    synthetic sample data
docker-compose.yml     local PostgreSQL 16
.env.example           local settings template (copy to .env)
requirements.txt       Python packages
outputs/               generated chart and CSV
```
