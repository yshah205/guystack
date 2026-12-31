# Guystack

[Product requirements](PRODUCT.md) · [Release plan](ROADMAP.md)
Personal development workflows for T3 Code. Version 0.7 runs locally with Git and Python 3.9+. No model runner, hooks or automatic updates.

## Review a branch

Open a thread in the target repository. Paste this request, replacing main with your intended base.

> Read ~/Projects/guystack/skills/guystack/SKILL.md and use Guystack to review my current branch against main. Keep it read-only. Show verified regressions first, then untested risks and any local changes outside the review.

For a local summary from the target repo, run:

    python3 ~/Projects/guystack/skills/guystack/scripts/evidence.py main

Use --line src/example.py 12 to inspect a line at HEAD. Paths start at the repository root. The helper reads local refs only. Check that your base is current. It does not run tests or judge correctness. Use only with trusted local Git configuration.

## Customize

Edit [the skill](skills/guystack/SKILL.md) to change behavior. Try Scout for tracing a feature, Sweep for a repository-wide rule, Cover for test gaps, or Build for a fix. Default to one agent and no model fallback. Quota rules are agent instructions and cannot enforce account billing caps. Keep credentials out of this repo.

Run `python3 -B -m unittest -v test_scope test_evidence` here before committing changes. Review any future upstream diff manually and record adopted changes and their source in [the audit](AUDIT.md).

## Goal-driven development

Give the skill a goal and an observable result. It selects the relevant checks. No slash command or plugin installation is required.

> Read ~/Projects/guystack/skills/guystack/SKILL.md and use Guystack to fix duplicate export rows on retry. Show counts before and after, including a separate valid export.

> Use Guystack to explain why this format changed. Trace the decision to a commit and identify callers that still need the old format. Read only.

See the [verification guide](skills/guystack/references/verification.md) for real-app checks and a runnable self-test. Version 0.2 adapts selected pstack workflows while keeping model selection manual.

## Review scope in 0.3

The summary separates committed changes from conflicts, staged edits, unstaged edits and untracked files. Each category shows up to 30 paths. One file may appear twice. Renames appear as deletion and addition. Ignored files are excluded. Only use trusted repositories, since Git status can use local filters. Review paths for sensitive names before sharing.

Run `python3 check_links.py` to compare common local skill paths with this checkout. A shared file does not establish that a host loaded it. See [evaluation](EVALUATION.md) for the difference between CLI checks and measuring actual review quality.

## 0.4 • local CLI

Run the executable from this checkout or link it into your PATH. Use in trusted Git projects. No provider calls, package installs or application code execution are needed. Git operations may use the project's configured filters.

- `guystack doctor` checks local executable paths only.
- `guystack context` inventories tracked source, manifests, directories and project notes.
- `guystack impact src/example.py` reports potential direct and transitive importers using tracked paths and current worktree contents. Python AST and approximate JS/TS relative import matching cover common cases. Sibling and src layouts are heuristics. Comments, aliases, re-exports, dynamic imports and runtime configuration can cause inaccurate results. Skips linked, unreadable and large files over 1 MB.
- `guystack init` creates six editable Markdown notes under .guystack in the target Git root. Existing notes are preserved. No automatic learning, commit or upload.
- `guystack review main` summarizes committed and local scope against a named base.
- `guystack benchmark` rescores stored results offline. Run `python3 -B -m unittest discover -v` to test the CLI itself.

The optional detailed skill still requires explicit invocation. The CLI is independent of skill discovery and never activates global rules.

## 0.5 • external repair pilot

Run `guystack benchmark` to replay the saved evaluations, including [six QuixBugs repairs](benchmark/repair/README.md). No provider calls. Only run from a trusted Guystack checkout. The repair runner executes bundled Python in subprocesses and is not a security sandbox.

## 0.7 • persistent development policy

[Policy](POLICY.md) is copied into existing user instructions alongside the spending rules. The CLI never routes model calls. A file check cannot verify a host loaded its instructions, enforce quotas or guarantee successful delegation.

Run from the checkout:

    python3 activation.py status
    python3 activation.py install codex claude gemini
    python3 activation.py remove codex claude gemini

Remove before editing or upgrading the policy, then reinstall. The updater refuses mismatched managed blocks. Changes are atomic per file. After a change, start a fresh session and ask the model to identify its loaded development policy version without using tools. Grok and Cursor are intentionally outside the active rollout. Do not install over conflicting rules.

## Usage check

`python3 -B usage.py [claude codex gemini]` reports each provider's billing
route and usage windows without calling a model. It exits 0 only when every
named provider is eligible. Claude's route comes from `claude auth status`
and its windows from the `/usage` screen, opened in the empty folder
`~/.guystack/usage-probe`, which is trusted on first use. Codex's windows come from
the newest rate-limit event in `~/.codex/sessions`, so they go stale between
Codex turns. Antigravity keeps no local usage data, so Gemini always reports
blocked. An API-key or cloud-billing override blocks the provider. The
thresholds and freshness rules are those in `quota.py`.

## Handoff note

`python3 -B handoff.py write --provider NAME < note.json` saves a note for the
current folder in `~/.guystack/handoffs`, outside the repository. The JSON
needs `goal` and `next`. `planned`, `built`, `verified`, `running` and `risks`
are optional lists. The script adds the time, Git branch, HEAD, changed paths
and the provider's usage check. `python3 -B handoff.py show` prints the note
and warns when HEAD, the branch or the working-tree diff has changed since it
was written. The previous note is kept as `.prev.md`.
