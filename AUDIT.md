# Upstream assessment

Static review of [ostack f4fdc38](https://github.com/omaribrahim6/ostack/tree/f4fdc38e4091f7ec8f253af03d3c1f989a9734b6). Scope covers skill instructions and helper risks. No assurance about the external npx installer, evaluation suite, dependencies or future revisions. No upstream code was executed.

Adapted the four workflows under MIT. licenses/ostack.txt and NOTICE.md retain upstream credits. Paths in the credits refer to upstream. Guystack has its own implementation.

| Upstream behavior | Local decision |
| --- | --- |
| Reproduce, minimize, verify and review by risk | Keep. Separate untested concerns from confirmed failures. |
| Model config accepts shell commands and review starts multiple agents | Omit. This could consume additional quota or run arbitrary commands. |
| cover/scripts/gaps.mjs writes temporary mutations to source and spawns a shell | Omit. An interruption could leave edits behind. |
| tests-fail-on-main shares dependency directories with a worktree | Omit. A test could affect the original environment. |
| check-quotes.mjs checks lexical paths before reading from disk | Replace. A symlink could point outside the checkout. Git blob reads return the recorded link text. |
| Automatic skill installation and broad triggers | Omit. Use an explicit path and request. |

No remote configured by default. Keep upstream updates separate from personal changes.

## Local pstack 0.15.51

Reviewed the installed plugin manifest, license, poteto-mode instructions, selected companion guidance, Grok pstack rule and Cursor model overrides as input. The local poteto-mode SKILL.md SHA-256 was `9bc98a59e5c963fd03e969c0e6efcf1a29039286d131930ff4d2c605df1aa042`. This identifies the inspected file without authenticating the publisher. No full plugin or executable audit was performed.

Adopted goal-driven task selection, rationale tracing, change impact checks, small regression tests, comment review, repeat-error prevention and reproducible verification. Kept only the MIT license verbatim. No runtime dependency on pstack.

- The always-applied model overrides include high-effort panels. No model presets, fan-out, fallback or cloud execution were imported.
- Skip transcript discovery and ambient history collection. Use relevant repository history for design questions.
- Skip automatic installation, script execution, commits and publishing. No watch scripts, external plugins or slash command registration.
- Existing Grok and Cursor rules still apply independently inside their respective hosts. Guystack cannot disable them or enforce billing limits.
