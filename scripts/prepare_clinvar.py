#!/usr/bin/env python3
"""Turn the Kaggle ClinVar extract into the CSV the database loads on first start.

Source: Kaggle dataset "Genetic Variant Classifications" (kevinarvai/clinvar-conflicting),
licence CC0 (public domain), built from the ClinVar GRCh37 VCF downloaded on 2018-04-07.
https://www.kaggle.com/datasets/kevinarvai/clinvar-conflicting

Only needed to rebuild db/init/data/clinvar_variants.csv, which is already in the repo.

1. Download (no Kaggle account needed for this public dataset):
       curl -L -o data/raw/clinvar-conflicting.zip \\
           https://www.kaggle.com/api/v1/datasets/download/kevinarvai/clinvar-conflicting
       unzip data/raw/clinvar-conflicting.zip -d data/raw
2. Convert:
       python scripts/prepare_clinvar.py data/raw/clinvar_conflicting.csv db/init/data/clinvar_variants.csv
"""

import argparse
import collections
import csv
import sys
from pathlib import Path

# ClinVar's CLNVC values -> the variant_type values the schema allows.
VARIANT_TYPES = {
    "single_nucleotide_variant": "SNV",
    "Deletion": "deletion",
    "Duplication": "duplication",
    "Insertion": "insertion",
    "Indel": "indel",
    "Inversion": "inversion",
    "Microsatellite": "microsatellite",
}

# The dataset's CLASS column: do ClinVar submitters agree on the variant's classification?
SIGNIFICANCE = {"0": "consistent", "1": "conflicting"}

REQUIRED = ["CHROM", "POS", "REF", "ALT", "CLNVC", "Consequence", "SYMBOL", "CLASS"]
OUT_COLUMNS = ["symbol", "chrom", "pos", "ref", "alt", "variant_type", "consequence", "clinical_significance"]


def ucsc_chrom(chrom: str) -> str:
    """'17' -> 'chr17', 'MT' -> 'chrM' (UCSC style, as the schema uses)."""
    return "chrM" if chrom == "MT" else "chr" + chrom


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Convert the Kaggle ClinVar CSV for loading into PostgreSQL.")
    p.add_argument("source", type=Path, help="clinvar_conflicting.csv from the Kaggle download")
    p.add_argument("dest", type=Path, help="output CSV, e.g. db/init/data/clinvar_variants.csv")
    args = p.parse_args(argv)

    kept = 0
    skipped = collections.Counter()
    args.dest.parent.mkdir(parents=True, exist_ok=True)

    with args.source.open(newline="", encoding="utf-8") as fin, \
            args.dest.open("w", newline="", encoding="utf-8") as fout:
        reader = csv.DictReader(fin)
        missing = [c for c in REQUIRED if c not in (reader.fieldnames or [])]
        if missing:
            print("error: the source file is missing columns: " + ", ".join(missing), file=sys.stderr)
            return 1

        writer = csv.writer(fout, lineterminator="\n")
        writer.writerow(OUT_COLUMNS)
        for row in reader:
            symbol = row["SYMBOL"].strip()
            ref, alt = row["REF"].strip(), row["ALT"].strip()
            vtype = VARIANT_TYPES.get(row["CLNVC"].strip())
            if not symbol:
                skipped["no gene symbol"] += 1
                continue
            if not ref or not alt:
                skipped["missing allele"] += 1
                continue
            if vtype is None:
                skipped["unknown variant type " + row["CLNVC"]] += 1
                continue
            writer.writerow([
                symbol,
                ucsc_chrom(row["CHROM"].strip()),
                int(row["POS"]),
                ref,
                alt,
                vtype,
                row["Consequence"].split("&")[0].strip(),  # most severe Sequence Ontology term
                SIGNIFICANCE.get(row["CLASS"].strip(), ""),
            ])
            kept += 1

    print("Wrote {:,} variants to {}".format(kept, args.dest))
    for reason, n in skipped.most_common():
        print("Skipped {:,} rows: {}".format(n, reason))
    return 0


if __name__ == "__main__":
    sys.exit(main())
