# NPI lab report (synthetic data)

As of 2026-12-11. All units, people, tools and procedures are invented for illustration.

## Summary

- Build and repair records audited: 28
- First-pass rate (no issues of any kind): 43%
- Nonconformance reports raised: 7
- Process issues found: 16

## Issue Pareto

| Issue type | Count | Share |
|---|---|---|
| out_of_limit | 7 | 44% |
| operator_cert | 3 | 19% |
| tool_calibration | 3 | 19% |
| esd_check | 1 | 6% |
| missing_buyoff | 1 | 6% |
| step_order | 1 | 6% |

## Out-of-limit steps (NCR Pareto)

| Procedure step | NCRs |
|---|---|
| PRC-1001 S030 | 3 |
| PRC-1001 S060 | 2 |
| PRC-1001 S070 | 1 |
| PRC-2001 R040 | 1 |

## Nonconformance reports

| NCR | Serial | Step | Measurement | Value | Limits | Disposition |
|---|---|---|---|---|---|---|
| NCR-0001 | HX-0003 | S030 | fastener torque | 0.71 | 0.55–0.65 | OPEN: pending MRB review |
| NCR-0002 | HX-0007 | S060 | isolation resistance | 40.0 | 100–100000 | OPEN: pending MRB review |
| NCR-0003 | HX-0011 | S030 | fastener torque | 0.5 | 0.55–0.65 | OPEN: pending MRB review |
| NCR-0004 | HX-0013 | S070 | contact resistance | 14.2 | 0–10 | OPEN: pending MRB review |
| NCR-0005 | HX-0016 | S060 | isolation resistance | 85.0 | 100–100000 | OPEN: pending MRB review |
| NCR-0006 | HX-0022 | S030 | fastener torque | 0.68 | 0.55–0.65 | OPEN: pending MRB review |
| NCR-0007 | HX-0007 | R040 | crimp pull force | 42.0 | 50–500 | OPEN: pending MRB review |

## All process issues

| Serial | Step | Type | Detail |
|---|---|---|---|
| HX-0003 | S030 | out_of_limit | fastener torque 0.71 N·m outside 0.55-0.65 |
| HX-0005 | S050 | operator_cert | not certified for Soldering (J-STD-001) |
| HX-0007 | S060 | out_of_limit | isolation resistance 40.0 MΩ outside 100-100000 |
| HX-0009 | - | esd_check | no ESD check logged for an ESD-sensitive build |
| HX-0011 | S030 | out_of_limit | fastener torque 0.5 N·m outside 0.55-0.65 |
| HX-0012 | S050 | missing_buyoff | inspection point has no inspector buy-off |
| HX-0013 | S070 | out_of_limit | contact resistance 14.2 mΩ outside 0-10 |
| HX-0015 | S050 | operator_cert | not certified for Soldering (J-STD-001) |
| HX-0016 | S060 | out_of_limit | isolation resistance 85.0 MΩ outside 100-100000 |
| HX-0017 | - | step_order | steps done ['S010', 'S020', 'S030', 'S040', 'S050', 'S060', 'S080']; missing ['S070'] |
| HX-0020 | S020 | operator_cert | ESD certification expired 2026-11-15 |
| HX-0021 | S030 | tool_calibration | tool TW-03 calibration expired 2026-11-30 |
| HX-0022 | S030 | out_of_limit | fastener torque 0.68 N·m outside 0.55-0.65 |
| HX-0023 | S030 | tool_calibration | tool TW-03 calibration expired 2026-11-30 |
| HX-0007 | R040 | out_of_limit | crimp pull force 42.0 N outside 50-500 |
| HX-0013 | R040 | tool_calibration | tool PT-01 preventive maintenance overdue since 2026-11-28 |

## Readiness check for the next shift

| Operator | Procedure | Result | Reasons |
|---|---|---|---|
| T01 | PRC-1001 | GO | - |
| T01 | PRC-2001 | NO-GO | step R040: tool PT-01 preventive maintenance overdue since 2026-11-28 |
| T02 | PRC-1001 | NO-GO | step S050: operator T02 not certified for Soldering (J-STD-001) |
| T02 | PRC-2001 | NO-GO | step R030: operator T02 not certified for Connector rework; step R040: operator T02 not certified for Connector rework; step R040: tool PT-01 preventive maintenance overdue since 2026-11-28; step R050: operator T02 not certified for Connector rework |
| T03 | PRC-1001 | NO-GO | step S020: operator T03 ESD certification expired 2026-11-15 |
| T03 | PRC-2001 | NO-GO | step R020: operator T03 ESD certification expired 2026-11-15; step R040: tool PT-01 preventive maintenance overdue since 2026-11-28 |

## Calibration and preventive maintenance due in 30 days

| Tool | Name | Type | Due | Status |
|---|---|---|---|---|
| PT-01 | Crimp pull tester | preventive maintenance | 2026-11-28 | OVERDUE |
| TW-03 | Torque wrench 0.2-1.2 N·m (spare) | calibration | 2026-11-30 | OVERDUE |
| SI-01 | Soldering station | preventive maintenance | 2026-12-19 | due |
| TW-02 | Torque wrench 0.2-1.2 N·m | calibration | 2026-12-20 | due |
| CR-01 | Contact crimp tool | calibration | 2027-01-05 | due |

## Training matrix gaps (certifications needed: Connector rework, ESD, Electrical test, Mechanical assembly, Soldering (J-STD-001))

| Technician | Name | Certification | Expires | Status |
|---|---|---|---|---|
| T02 | B. Chen | Connector rework | - | MISSING |
| T02 | B. Chen | ESD | 2026-12-28 | expiring |
| T02 | B. Chen | Soldering (J-STD-001) | - | MISSING |
| T03 | C. Okafor | ESD | 2026-11-15 | EXPIRED |
