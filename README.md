# Guystack

Personal development workflows for T3 Code. Version 0.1 runs locally with Git and Python 3.9+. No installer, model runner, hooks or automatic updates.

## Review a branch

Open a thread in the target repository. Paste this request, replacing main with your intended base.

> Read ~/Projects/guystack/skills/guystack/SKILL.md and use Guystack to review my current branch against main. Keep it read-only. Show verified regressions first, then untested risks and any local changes outside the review.

For a local summary from the target repo, run:

    python3 ~/Projects/guystack/skills/guystack/scripts/evidence.py main

Use --line src/example.py 12 to inspect a line at HEAD. Paths start at the repository root. The helper reads local refs only. Check that your base is current. It does not run tests or judge correctness. Use only with trusted local Git configuration.

## Customize

Edit [the skill](skills/guystack/SKILL.md) to change behavior. Try Scout for tracing a feature, Sweep for a repository-wide rule, Cover for test gaps, or Build for a fix. Default to one agent and no model fallback. Quota rules are agent instructions and cannot enforce account billing caps. Keep credentials out of this repo.

Run `python3 test_evidence.py` here before committing changes. Review any future upstream diff manually and record adopted changes and their source in [the audit](AUDIT.md).
