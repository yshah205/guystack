# Upstream assessment

Static review of [ostack f4fdc38](https://github.com/omaribrahim6/ostack/tree/f4fdc38e4091f7ec8f253af03d3c1f989a9734b6). Scope covers skill instructions and helper risks. No assurance about the external npx installer, evaluation suite, dependencies or future revisions. No upstream code was executed.

Adapted the four workflows under MIT. LICENSE and NOTICE.md retain upstream credits. Paths in the credits refer to upstream. Guystack has its own implementation.

| Upstream behavior | Local decision |
| --- | --- |
| Reproduce, minimize, verify and review by risk | Keep. Separate untested concerns from confirmed failures. |
| Model config accepts shell commands and review starts multiple agents | Omit. This could consume additional quota or run arbitrary commands. |
| cover/scripts/gaps.mjs writes temporary mutations to source and spawns a shell | Omit. An interruption could leave edits behind. |
| tests-fail-on-main shares dependency directories with a worktree | Omit. A test could affect the original environment. |
| check-quotes.mjs checks lexical paths before reading from disk | Replace. A symlink could point outside the checkout. Git blob reads return the recorded link text. |
| Automatic skill installation and broad triggers | Omit. Use an explicit path and request. |

No remote configured by default. Keep upstream updates separate from personal changes.
