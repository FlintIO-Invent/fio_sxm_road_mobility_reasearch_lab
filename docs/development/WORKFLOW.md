# Development workflow

Start with [AGENTS.md](../../AGENTS.md), the [active checkpoint](STATUS.md), and the current task brief. Check Git status for existing work and read the files and evidence that affect the brief. Use the [roadmap](ROADMAP.md) for sequencing and the [decision log](DECISIONS.md) when a previous choice affects the task. The approved brief sets the scope.

## Execution modes

| Mode | Use when | Verification |
|---|---|---|
| A · Quick Change | A small, low-risk edit with a clear outcome, such as a documentation correction or a localized code change | Review the diff and check the affected links, commands or behavior. Run a focused test for a behavioral change and apply the acceptance checks relevant to the final diff. |
| B · Focused Implementation | A bounded feature, fix or investigation with interacting files or a defined acceptance checklist | Run focused tests while implementing. At the acceptance milestone, verify the affected entry points and contracts and run the applicable engineering checks. |
| C · Major Development Phase | A phased effort, cross-system change, or material change to scientific, artifact, security or dependency contracts | Record work packages and acceptance criteria in the checkpoint or task brief. Save evidence at milestones. Run the required contract regressions, reproducibility checks and end-to-end verification before phase acceptance. |

Choose the mode by scope and risk, and record it in the checkpoint. If new findings increase risk, increase verification depth and keep implementation within the approved scope.

## Work efficiently

- Use targeted searches and line ranges. Read relevant failure excerpts and summaries, and keep lengthy logs and raw benchmark output in evidence files.
- Recover completed work and prior decisions before investigating or running tests. Reuse evidence when the tested behavior, relevant source, lock, configuration, inputs and verification conditions still apply. Record what the evidence covers and rerun the affected check when its basis has changed or is uncertain.
- Run the smallest relevant checks during iteration. Save broad suites, replays and benchmarks for acceptance milestones or when they answer a specific open question. Resume from the last verified result after an interruption.
- Keep progress updates concise. Report material results, changes in scope or risk, and blockers that affect the next action.

## Verification

For documentation-only changes, review the rendered structure, links, instructions and diff. For Python implementation acceptance, cover Ruff lint and formatting, mypy, the fast pytest suite, and the local smoke check using the existing commands. Run focused regressions for affected behavior. [Development commands](../../README.md#development-and-verification) · [CI workflow](../../.github/workflows/ci.yml)

Preserve the scientific and security checks required by [AGENTS.md](../../AGENTS.md) in every mode. Graph or research contract changes require the full suite with the geo extra and pinned offline replay. Mathematical changes require controlled regression against the affected invariants. For artifact or security changes, verify the affected trust boundary and failure paths. Approved dependency changes require locked compatibility verification. Approval gates continue to apply.

## Checkpoint and handoff

Update [STATUS.md](STATUS.md) at the start, after each significant work package and before expensive verification. Update it again when verification finishes or the session pauses. Keep the latest checkpoint usable on its own with AGENTS.md and the task brief.

Record the current task and mode, completed work packages, remaining tasks, changed files, verification status, evidence locations, important decisions, blockers and the exact next action. For a long-running check, record its command, evidence location and how to recover the result. For a completed task, state the review or authorization needed for any further work.

## Reporting

Default to one concise implementation report per task. For a small change, the final response can serve as the report. Include the outcome, relevant changes, verification, evidence links and unresolved limitations. Link to existing machine-readable evidence and historical reports. Add separate reports when the brief or distinct evidence needs justify them. Record durable choices in [DECISIONS.md](DECISIONS.md) and progress in [STATUS.md](STATUS.md).
