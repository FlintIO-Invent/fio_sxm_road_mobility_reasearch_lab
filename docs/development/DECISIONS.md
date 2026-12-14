# Development decisions

Record choices that should survive a session. Include the decision, its reason and any consequence that affects later work. Link supporting evidence and note a superseding decision when a choice changes. Task progress belongs in the [checkpoint](STATUS.md).

| Decision | Reason and consequence | Reference |
|---|---|---|
| Use one active task checkpoint and one current roadmap. | A resumed session can find the next action without reconstructing prior phases. Historical reports keep their context and evidence. | [Workflow](WORKFLOW.md) · [Roadmap](ROADMAP.md) |
| Select verification by scope and risk and reuse applicable evidence. | Focused checks shorten iteration while scientific and security contracts keep their required acceptance checks. Record why prior evidence still applies. | [Execution modes](WORKFLOW.md#execution-modes) · [Verification](WORKFLOW.md#verification) |
| Use exact same-pair reuse in the solver and retain the validated bidirectional routing strategy. | Grouped routing changed exact distances or equal-cost routes. Future optimization needs evidence against those contracts. | [Phase 2F routing decision](../implementation/phase-2f/03-routing-optimization.md) |
| Treat Gate 2 as a separately authorized task. | Phase 2F provides a verified handoff and records open limitations for the technical reassessment. | [Phase 2F handoff](../implementation/phase-2f/11-implementation-summary.md) |
