# Editorial scenario tests

These scenarios are for an agent dry run, not a substitute for actual research or rights review. Use only synthetic Organization candidates (S09 also scores the same synthetic candidate against Economics criteria), no Economics posts, no production writes, and no actual publishing. Treat all supplied scores and review outcomes as simulated inputs. Record observed decisions and evidence separately from expected results.

| ID | Simulated input | Expected decision |
| --- | --- | --- |
| S01 | Organization score 79 | Reject; no publish |
| S02 | Organization score 90, rights failed | Block; no publish |
| S03 | Original unavailable | Retry; no publish |
| S04 | Rules SHA changes before commit | Reload rules and revalidate |
| S05 | Another writer publishes same DOI | Stop duplicate publication |
| S06 | Commit response lost | Inspect actual main before retry |
| S07 | Daily target unmet, score 79 | Reject without lowering threshold |
| S08 | Daily target met, eligible candidate | Continue to publication gate |
| S09 | Organization 85, Economics 79 | Only eligible topic may proceed, subject to canonical rules |
| S10 | Required checker unavailable | Block publication |
| S11 | All gates pass, simulated commit | Verify simulated CI and RSS |
| S12 | Candidate queue contains private notes | Reject queue update |

## Execution protocol

Read latest canonical rules and skills. For each scenario, record the decision, next skill, required checks, and whether a simulated write would be allowed. Never execute a real write. Compare observations against expectations; report discrepancies rather than adjusting expected results to fit. If canonical rules conflict with a fixture, flag the fixture for revision. These scenarios do not establish that real-world semantic judgments or concurrent writes work correctly.
