-- ---------------------------------------------------------------------------
-- SYNTHETIC SAMPLE DATA, for development and testing only.
-- Gene names and approximate GRCh38 coordinates are real; every variant row is
-- randomly generated. This is NOT patient data and NOT taken from ClinVar.
-- ---------------------------------------------------------------------------

INSERT INTO genes (symbol, full_name, chromosome, start_pos, end_pos) VALUES
    ('TP53',   'tumor protein p53',                                   'chr17',   7668402,   7687550),
    ('BRCA1',  'BRCA1 DNA repair associated',                         'chr17',  43044295,  43125483),
    ('BRCA2',  'BRCA2 DNA repair associated',                         'chr13',  32315474,  32400266),
    ('KRAS',   'KRAS proto-oncogene, GTPase',                         'chr12',  25205246,  25250929),
    ('EGFR',   'epidermal growth factor receptor',                    'chr7',   55019017,  55211628),
    ('PIK3CA', 'phosphatidylinositol-4,5-bisphosphate 3-kinase catalytic subunit alpha',
                                                                      'chr3',  179148114, 179240093),
    ('PTEN',   'phosphatase and tensin homolog',                      'chr10',  87863113,  87971930),
    ('APC',    'APC regulator of WNT signaling pathway',              'chr5',  112707498, 112846239),
    ('CFTR',   'CF transmembrane conductance regulator',              'chr7',  117287120, 117715971),
    ('MYC',    'MYC proto-oncogene, bHLH transcription factor',       'chr8',  127735434, 127742951);

-- Fixed seed, so every fresh database gets identical rows.
SELECT setseed(0.42);

-- Number of variants generated per gene. MYC is left out on purpose so the
-- pipeline is tested on a gene with zero variants (it must still appear as 0).
WITH targets (symbol, n_variants) AS (
    VALUES ('TP53', 48), ('BRCA1', 37), ('BRCA2', 33), ('APC', 29), ('PIK3CA', 26),
           ('KRAS', 21), ('EGFR', 18), ('PTEN', 15), ('CFTR', 12)
),
draws AS (
    SELECT g.gene_id,
           g.chromosome,
           g.start_pos + floor(random() * (g.end_pos - g.start_pos + 1))::int AS pos,
           random()                       AS r_type,
           random()                       AS r_cons,
           random()                       AS r_sig,
           floor(random() * 4)::int       AS b,       -- reference base index 0-3
           1 + floor(random() * 3)::int   AS shift    -- 1-3, so alt base != ref base
    FROM targets t
    JOIN genes g ON g.symbol = t.symbol
    CROSS JOIN generate_series(1, t.n_variants) AS s (i)
),
typed AS (
    SELECT d.*,
           (ARRAY['A', 'C', 'G', 'T'])[b + 1]                 AS base_ref,
           (ARRAY['A', 'C', 'G', 'T'])[(b + shift) % 4 + 1]   AS base_other,
           CASE WHEN r_type < 0.80 THEN 'SNV'
                WHEN r_type < 0.90 THEN 'insertion'
                ELSE 'deletion' END                           AS variant_type
    FROM draws d
)
INSERT INTO variants (gene_id, chrom, pos, ref, alt, variant_type, consequence, clinical_significance)
SELECT gene_id,
       chromosome,
       pos,
       CASE variant_type WHEN 'deletion'  THEN base_ref || base_other ELSE base_ref END,
       CASE variant_type WHEN 'SNV'       THEN base_other
                         WHEN 'insertion' THEN base_ref || base_other
                         ELSE base_ref END,
       variant_type,
       CASE WHEN variant_type = 'SNV' THEN
                CASE WHEN r_cons < 0.55 THEN 'missense'
                     WHEN r_cons < 0.80 THEN 'synonymous'
                     WHEN r_cons < 0.90 THEN 'nonsense'
                     ELSE 'splice_site' END
            ELSE
                CASE WHEN r_cons < 0.85 THEN 'frameshift' ELSE 'splice_site' END
       END,
       CASE WHEN r_sig < 0.20 THEN 'pathogenic'
            WHEN r_sig < 0.35 THEN 'likely_pathogenic'
            WHEN r_sig < 0.75 THEN 'uncertain_significance'
            WHEN r_sig < 0.90 THEN 'likely_benign'
            ELSE 'benign' END
FROM typed;
