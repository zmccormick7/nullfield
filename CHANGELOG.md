# Changelog

## 0.1.0

First release.

- Projects, studies, entries, and search in a notebook of plain Markdown and JSON files.
- Preregistration: plan freezes and amendments, with the results that were visible at each.
- Evaluation-data ledger: named samples, recorded uses, and refusal of holdout reuse and
  of evaluations without a frozen plan.
- Recorded runs: command, Git state, input and output fingerprints, kept outputs, logs,
  and detached runs with `run wait` and `run stop`.
- Corrections: entries supersede earlier ones, and entries resting on superseded evidence
  are reported.
- Issues: an `issue` entry names a bad commit, file, run, or entry, and every run and
  finding that depends on it is reported as questioned until the issue is resolved.
- A quant research skill for Claude Code and Codex, installed with `nullfield skills install`.

If you installed the skill from the repository before this release, it was named
`research`. It now installs as `nullfield`. Delete the old `research` skill directory, or
keep the name with `nullfield skills install --name research --force`.
