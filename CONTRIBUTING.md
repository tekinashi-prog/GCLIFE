# Working on Trendlyzer

Use the public repository listed in pyproject.toml after confirming ownership and visibility. The leader should confirm all five collaborators have accepted access. Each member should use their own account, create a branch and submit a pull request describing their own work. Link any issue, identify the files changed and include a reproducible check. Ask a teammate to review the actual diff. Keep private evaluations outside the repository.

## Suggested tasks to claim

| Area | Review to perform | Evidence to retain |
| --- | --- | --- |
| Coordination | Confirm public links, review changes and rehearse the six-minute demonstration. | Review links and release record |
| Data | Try a second, genuinely monthly dataset and document missing months. | Small reproducible test and expected output |
| Analytics | Check a three-month average and one residual flag by hand. | Calculation and focused test |
| Smoothing | Verify the three methods use the same dates and check the weighted average. | Test results and review |
| Documentation | Run the demo on a fresh machine and clarify confusing steps. | Installation log and README edit |

These are proposed tasks. Assign them at a meeting and record what each person actually completed.

## Before a merge

Run the following in the repository root.

```sh
python -m unittest discover -s tests -v
python demo.py
```

Inspect the generated tables. Update the examples and documentation together if results change. Keep build folders, credentials and local environments out of commits.
