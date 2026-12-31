# Mexico inflation analysis

How much did Mexican consumer prices change, and which months saw the largest increases? In the supplied INEGI snapshot, annual inflation peaked at **8.70% in September 2022** and ended December 2025 at **3.69%**. Prices were still rising year over year at the end of the sample. The largest monthly rise was 1.145% in November 2021. The largest monthly fall was 1.014% in April 2020.

![Annual change in Mexico's national consumer price index from January 2019 through December 2025](results/inflation.png)

[Monthly data](results/inflation.csv) · [Metrics](results/summary.json) · [Chronological classifications](results/chronological.csv) · [Historical reproduction](results/historical.csv)

## Reproduce the analysis

Use CPython 3.12 and a new virtual environment. On Windows PowerShell, run these commands in the extracted project or clone.

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    .\.venv\Scripts\python.exe analysis.py --out run
    .\.venv\Scripts\python.exe verify.py

On Linux or macOS, use the following commands.

    python3.12 -m venv .venv
    .venv/bin/python -m pip install -r requirements.txt
    .venv/bin/python analysis.py --out run
    .venv/bin/python verify.py

The analysis runs offline after installation. The default output folder is results. The tests run the CLI in a temporary directory, independently recompute changes and check saved metrics and row-level outputs. They require the original files and saved results to remain present. Use a fresh clone to check the committed evidence.

## Source and transformations

Fuente: INEGI, Índice Nacional de Precios al Consumidor y sus Componentes. [INPC program](https://www.inegi.org.mx/programas/inpc/2018/) · [INEGI terms of free use](https://www.inegi.org.mx/inegi/terminos.html).

The unmodified [CSV](original/datos.csv) records a consultation on 12 March 2026 at 16:46:14. The file contains 96 consecutive monthly observations from January 2018 through December 2025. Its metadata lists a longer available history than the selected extract. The second half of July 2018 equals 100. The series titles identify the 2024 basket and weights update. All calculations and interpretations are independent academic work. INEGI does not endorse this analysis.

The export includes 16 monthly index series, 865541, 865542 and 865548 through 865561. The script validates the exact input, reads the original Latin-1 metadata and orders dates by their Spanish month labels. For headline series 865541, each rate equals 100 times the ratio of current to previous index minus 100. The monthly comparison uses one previous month and the annual comparison uses twelve. The first month has no monthly change and the first twelve have no annual change. These remain empty, leaving 95 monthly and 84 annual comparisons.

INEGI permits reuse and redistribution subject to its terms. Retain the original metadata and attribution, distinguish derived analysis and avoid implying official endorsement. No blanket software license is assigned by this repository.

## A classification exercise, with two different evaluations

The label is 1 when the monthly headline change strictly exceeds a reference median. The logistic model uses monthly changes in core prices, merchandise, services, non-core prices, agricultural products and energy, plus calendar month. The predictors describe the **same month** and are components of the index. These results cannot establish advance forecasting ability or causation.

| Evaluation | Reference median | Training / test | Logistic accuracy | Training majority baseline |
|---|---:|---:|---:|---:|
| Original stratified random split | 0.38485% | 71 / 24 | 22/24 (91.7%) | 12/24 (50.0%) |
| Chronological holdout | 0.48201% | 71 / 24 | 24/24 (100%) | 20/24 (83.3%) |

The first row reproduces the original assignment with seed 42. It uses the full-sample median, including test months, and mixes dates. Keep it only as a historical audit. The original script temporarily labels the first missing rate as low, then excludes it before fitting. The revised analysis excludes it before defining either target.

The second row uses February 2018 through December 2023 for training and January 2024 through December 2025 for evaluation. The median, scaler, model and majority class use only training data. The majority rule predicts class 0 throughout. Only four holdout months exceeded the threshold. The definitions and test sets differ, so the two percentages cannot be read as an improvement. Both are small, retrospective samples. The snapshot does not describe release-time data vintages. Confusion matrices use actual rows and predicted columns, ordered 0 then 1.

## Original academic work and audit

[Original code](original/CODIGO.txt) and the supplied CSV are byte-for-byte copies. The new [analysis](analysis.py) isolates the reproducible results. The original treemap mixes parent and child indexes, so it is unsuitable for interpreting expenditure shares. The new chart compares rates over time instead. Academic PDFs are excluded from distribution for privacy. There is no API, database or hosted service in this project.

To reproduce the original script separately in the same Linux environment, run the following from the project root.

    .venv/bin/python -m pip install -r requirements-original.txt
    cd original
    MPLBACKEND=Agg ../.venv/bin/python CODIGO.txt

The original script prints its results and uses interactive plot calls. The noninteractive backend suppresses windows. Linux tests reproduced 22 correct classifications and a confusion matrix with rows [11, 1] and [1, 11]. Windows and macOS remain untested.

## Client summary

**EN** I turn public price indexes into traceable monthly and annual comparisons and check model claims against simple benchmarks.

**ES** Convierto índices públicos de precios en comparaciones mensuales y anuales verificables y contrasto las métricas de los modelos con reglas sencillas.
