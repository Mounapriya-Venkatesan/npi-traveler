# NPI Traveler: build procedures, lab readiness and build-record audit

A Python tool for the paperwork side of hardware production and new-product
introduction (NPI). It covers the work around each build: the procedure, the
technician's traveler, whether the lab is ready, whether the build was done
right, and what to fix next.

> **Data notice.** Everything in `data/` is **synthetic**: the procedures, the
> harness product, the people, the tools, the dates and every measurement were
> invented for this example. It is not any company's real procedure or product.

## What it does

| Function | What it checks or produces |
|---|---|
| **Procedures** (`data/procedures/*.yaml`) | Build and repair procedures with numbered steps, tools, required certification, ESD flag, measurement limits, inspector buy-offs and engineering hold points. Bad procedures are rejected (unknown keys, ESD flag not true/false, min above max, duplicate steps, unknown tools or certifications). |
| **Traveler** | A printable work instruction for the technician, with a sign-off blank and recording field for every step. |
| **Readiness gate** | GO / NO-GO before a shift. Checks: are the tools in service, in calibration and not overdue for maintenance? Is the technician certified for every step? Is today's ESD check logged? |
| **Build-record audit** | Checks each completed record: all steps done in order, ESD check logged, tools in calibration *on the build date*, operator certified *on the build date*, inspector buy-offs present, and every measurement inside limits. |
| **Nonconformance reports (NCRs)** | One NCR per out-of-limit measurement, numbered, with the disposition left open for review. |
| **Lab report** | First-pass rate, issue Pareto, NCR Pareto by step, readiness for the next shift, calibration and preventive maintenance due in 30 days, and training-matrix gaps. |

## The seeded problems

`data/make_records.py` writes 24 harness builds and 4 connector repairs (seed 7).
Normal measurements are random but inside limits. These problems are deliberate:

| Build | Problem |
|---|---|
| HX-0003, HX-0011, HX-0022 | Fastener torque out of limits |
| HX-0007, HX-0016 | Isolation resistance below 100 MΩ |
| HX-0013 | Contact resistance 14.2 mΩ (limit 10) |
| HX-0005, HX-0015 | Technician not certified for soldering |
| HX-0020 | Technician's ESD certification had expired |
| HX-0021, HX-0023 | Spare torque wrench used after its calibration expired |
| HX-0009 | No ESD check logged |
| HX-0012 | No inspector buy-off on the solder joint |
| HX-0017 | Contact-resistance step skipped |
| Repair of HX-0007 | Crimp pull force 42 N (limit 50) |
| Repair of HX-0013 | Pull tester used while overdue for preventive maintenance |

## Results from an actual run

```
$ python3 -m npitools report --out sample_output
28 records audited: 12 first-pass, 16 issues, 7 NCRs -> sample_output/lab_report.md
$ python3 -m pytest -q tests
29 passed
```

- **Detection:** every seeded problem was found and nothing else was flagged. That's 16 issues and 7 NCRs, a 43% first-pass rate.
- **Biggest problem area:** out-of-limit measurements (44% of issues). Fastener torque at step S030 alone caused 3 of the 7 NCRs, so the torque step is the first place to look for a process fix.
- **Readiness for 2026-12-11:** only one technician-procedure pair is GO.
  - T02 lacks soldering and connector-rework certifications.
  - T03's ESD certification has expired.
  - The pull tester is overdue for preventive maintenance, which blocks every repair.
- **Maintenance:** 2 items are overdue and 3 are due within 30 days.

See `sample_output/lab_report.md` and the two travelers in `sample_output/`.

## Run it

```bash
python3 -m pip install -r requirements.txt
python3 data/make_records.py                         # regenerate the synthetic records
python3 -m npitools report --out reports             # audit everything, write report and travelers
python3 -m npitools traveler data/procedures/PRC-1001_harness_build.yaml --serial HX-0100
python3 -m npitools readiness data/procedures/PRC-1001_harness_build.yaml T01 --date 2026-12-11
python3 -m pytest -q tests
```

Exit codes: 0 clean or GO; 1 issues found or NO-GO; 2 bad data.

## Limits

- **Simplified inputs.** Records are YAML files rather than data from a manufacturing execution system.
- **No real review step.** Engineering hold points and NCR dispositions are text fields, not a review workflow.
- **Simplified measurements.** Limits are simple minimum/maximum ranges.

## Layout

```
npitools/model.py      load and validate procedures, equipment, personnel, records
npitools/rules.py      readiness gate, build audit, NCRs, maintenance and training checks
npitools/report.py     traveler and lab report (Markdown)
npitools/__main__.py   command line
data/                  synthetic procedures, equipment, personnel, records, generator
tests/                 pytest suite (29 tests)
sample_output/         report and travelers from a real run
```
