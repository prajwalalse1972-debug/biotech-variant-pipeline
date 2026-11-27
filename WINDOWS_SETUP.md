# Windows Setup Guide: Biotech Variant Pipeline

This guide takes a Windows 10 or 11 PC from nothing to the variant chart in about 30 to 45 minutes, most of it spent installing Docker Desktop. Every command goes into **PowerShell**, one line at a time.

## Before you start

You need a 64-bit Windows PC with administrator rights, an internet connection, and access to the project's code, which is in a private GitHub repository.

The PC needs:

- Windows 10 (version 22H2) or Windows 11, 64-bit
- 8 GB of RAM or more, and about 10 GB of free disk space
- Hardware virtualisation turned on (it usually is; [Troubleshooting](#troubleshooting) covers the fix if Docker complains)
- An administrator account, to install programs

To get the code, agree on one of these two options with the project owner:

| Option | You need | The owner does |
| --- | --- | --- |
| **A. GitHub access** (recommended) | A free GitHub account | Opens the repository on GitHub, goes to **Settings → Collaborators → Add people**, and adds your username. You accept the invitation GitHub emails you. |
| **B. ZIP file** | Nothing extra | Opens the repository on GitHub, clicks **Code → Download ZIP**, and sends you the file by USB, email or cloud drive. |

Option A lets you fetch future updates with one command. Option B skips installing Git and the GitHub CLI, but every update needs a new ZIP.

## Step 1: Install the tools

Four programs are needed. With option B (ZIP file), skip Git and the GitHub CLI.

1. Open PowerShell: press the Windows key, type **PowerShell**, and open **Windows PowerShell** (or **Terminal**).
2. Install the programs by running these commands one at a time. If asked to accept the source agreements, type **Y** and press Enter.

    ```powershell
    winget install --id Git.Git -e
    winget install --id GitHub.cli -e
    winget install --id Python.Python.3.12 -e
    winget install --id Docker.DockerDesktop -e
    ```

3. Restart the PC after the Docker Desktop installer finishes. It sets up WSL 2, the Linux layer Docker runs on.
4. Open **Docker Desktop** from the Start menu and accept its service agreement. Signing in to Docker is optional and can be skipped. Wait until it shows **Engine running**.
5. Open a **new** PowerShell window and check that each tool replies with a version number:

    ```powershell
    git --version
    gh --version
    py --version
    docker --version
    ```

If `winget` is not recognised, install **App Installer** from the Microsoft Store, or download each program from its website: git-scm.com, cli.github.com, python.org (tick **Add python.exe to PATH** in the installer) and docker.com.

## Step 2: Download the project

The project goes in your Documents folder, and every later command runs inside the project folder.

### Option A: from GitHub

1. Sign in to GitHub. At the prompts choose **GitHub.com**, **HTTPS**, **Yes**, then **Login with a web browser**. Copy the one-time code it shows, paste it into the page that opens, and approve.

    ```powershell
    gh auth login
    ```

2. Download the project and move into its folder:

    ```powershell
    cd $HOME\Documents
    gh repo clone prajwalalse1972-debug/biotech-variant-pipeline
    cd biotech-variant-pipeline
    ```

### Option B: from a ZIP file

1. Save the ZIP in Documents, right-click it, and choose **Extract All**.
2. Move into the extracted folder (GitHub names it `biotech-variant-pipeline-main`):

    ```powershell
    cd $HOME\Documents\biotech-variant-pipeline-main
    ```

To check you are in the right place, run `dir`. It should list `README.md`, `docker-compose.yml` and `variant_counts.py`. If it shows only another folder with the same name, `cd` into that one too.

## Step 3: Start the database

The database runs inside Docker, so nothing else needs installing.

1. Make sure Docker Desktop is open and shows **Engine running**.
2. Create the settings file from its template. It works as-is.

    ```powershell
    copy .env.example .env
    ```

3. Start the database:

    ```powershell
    docker compose up -d --wait
    ```

    The first start downloads PostgreSQL (about 100 MB) and loads 65,172 real ClinVar variants, which takes a few seconds. It's ready when the last line says **Container biotech-variant-pipeline-db-1 Healthy**.

## Step 4: Run the pipeline

The project gets its own Python environment, so nothing else on the PC is affected.

1. Create the environment:

    ```powershell
    py -m venv .venv
    ```

2. Install the three packages the project needs:

    ```powershell
    .\.venv\Scripts\python -m pip install -r requirements.txt
    ```

3. Run the pipeline:

    ```powershell
    .\.venv\Scripts\python variant_counts.py
    ```

    It prints the 20 genes with the most variants (TTN first, with 2,765), then **Database: 65,172 variants across 2,328 genes**, then the three files it wrote.

4. Open the chart:

    ```powershell
    start outputs\variant_counts_by_gene.png
    ```

The `outputs` folder now holds the chart as a PNG and an SVG, plus a CSV of the counts that opens in Excel. To try the options, add them to the run command, for example `.\.venv\Scripts\python variant_counts.py --top 5` for the five genes with the most variants, or `--genes TP53,BRCA1,BRCA2` for only the genes you name.

## Everyday use

After the first setup, running it again takes two commands. Open Docker Desktop, then open PowerShell and move into the project folder, for example `cd $HOME\Documents\biotech-variant-pipeline`.

| Task | Command |
| --- | --- |
| Start the database | `docker compose up -d --wait` |
| Run the pipeline | `.\.venv\Scripts\python variant_counts.py` |
| Get the latest code (option A only) | `git pull` |
| Stop the database, keeping its data | `docker compose stop` |
| Wipe the database and reload the data | `docker compose down -v`, then start it again |
| Remove everything | `docker compose down -v`, then delete the project folder |

If `git pull` brings a changed `requirements.txt`, run the install command from Step 4 again.

## Troubleshooting

Most problems come from a program that isn't running yet, or a PowerShell window opened before an install finished.

| What you see | Fix |
| --- | --- |
| `winget` is not recognised | Install App Installer from the Microsoft Store, or use the website installers listed in Step 1. |
| `git`, `gh`, `py` or `docker` is not recognised right after installing | Close PowerShell and open a new window so it finds the new programs. |
| Docker Desktop says virtualisation is not enabled | Restart into the PC's BIOS/UEFI settings, turn on Intel VT-x or AMD-V (SVM), and restart. |
| Docker Desktop asks you to install or update WSL | Open PowerShell as administrator, run `wsl --install` (or `wsl --update`), then restart the PC. |
| `error during connect` or `The system cannot find the file specified` from a docker command | Docker Desktop isn't running yet. Open it and wait for **Engine running**. |
| `port is already allocated` when starting the database | Another program is using port 5432. Run `notepad .env`, change `POSTGRES_PORT=5432` to `POSTGRES_PORT=5433`, save, and start the database again. |
| `could not connect to the database … Is it running?` | Start the database with `docker compose up -d --wait`. |
| `no database connection given` | The settings file is missing. Run `copy .env.example .env`. |
| `gh repo clone` says the repository was not found | Accept the invitation GitHub emailed you, and check that `gh auth status` shows your own account. |
| `pip install` fails while building psycopg2 | Your Python is too new for the available packages. Install Python 3.12 (Step 1), run `Remove-Item -Recurse -Force .venv`, then repeat Step 4 starting with `py -3.12 -m venv .venv`. |

If something else goes wrong, send the project owner a screenshot of the full PowerShell window, including the command you typed.
