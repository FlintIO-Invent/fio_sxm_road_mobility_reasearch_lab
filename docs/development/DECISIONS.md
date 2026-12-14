# Development decisions

Record choices that should survive a session. Include the decision, its reason and any consequence that affects later work. Link supporting evidence and note a superseding decision when a choice changes. Task progress belongs in the [checkpoint](STATUS.md).

| Decision | Reason and consequence | Reference |
|---|---|---|
| Use one active task checkpoint and one current roadmap. | A resumed session can find the next action without reconstructing prior phases. Historical reports keep their context and evidence. | [Workflow](WORKFLOW.md) · [Roadmap](ROADMAP.md) |
| Select verification by scope and risk and reuse applicable evidence. | Focused checks shorten iteration while scientific and security contracts keep their required acceptance checks. Record why prior evidence still applies. | [Execution modes](WORKFLOW.md#execution-modes) · [Verification](WORKFLOW.md#verification) |
| Retain bidirectional routing. Reuse exact routes for repeated pairs at the same costs, and reuse initial loading when BPR alpha is zero. | Grouped routing changed exact distances or tied paths. The adopted reuse preserves row order, cost validity and iteration diagnostics. | [Routing decision](../implementation/phase-2f/03-routing-optimization.md) · [Solver decision](../implementation/phase-2f/04-demand-and-solver-optimization.md) |
| Reuse verified graph and OD content within an artifact operation. | A single operation can avoid duplicate decoding. Independent reads verify bytes again, preserving replacement detection and the existing trust boundary. | [Artifact decision](../implementation/phase-2f/06-artifact-and-presentation-efficiency.md) |
| Treat Gate 2 as a separately authorized task. | Phase 2F is ready for owner review. Carry forward the bounded full-bypass outcome, unresolved shutdown trigger and distinct-pair performance findings. | [Phase 2F acceptance summary](../implementation/phase-2f/11-implementation-summary.md) |
