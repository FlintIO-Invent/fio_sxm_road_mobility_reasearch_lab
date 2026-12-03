# Run lifecycle and publication

ARCH-01 previously allowed a directory to become discoverable before its results were ready. Each invocation of any of the four experiment commands now reserves a private stage and writes there through `RunPublication`.

```mermaid
stateDiagram-v2
    [*] --> Staged
    Staged --> Running
    Running --> Validating
    Validating --> Published: One local directory rename
    Staged --> Failed: Setup exception
    Running --> Failed: Execution or write exception
    Validating --> Failed: Contract or rename exception
    Running --> Abandoned: Abrupt exit
    Validating --> Abandoned: Abrupt exit before rename
    Published --> [*]
    Failed --> [*]
    Abandoned --> [*]
```

The run ID is `<experiment>__<UTC timestamp with microseconds>Z_<random UUID4>`. It is stable from reservation onward. The private directory is reserved with exclusive `mkdir`. The canonical destination is checked at reservation and before publishing. Cooperative writers holding the same ID cannot share a stage. A populated published directory is never replaced. Timestamps use explicit UTC offsets. The failure journal records the last transition and any caught exception without changing analytical solver status.

The work tree is `processed/runs/.staging/<run_id>/artifacts/`. After result files have been written, the publisher inventories and hashes the required files, writes the final manifest in the private tree, and uses the same validator as discovery. Successful validation moves the entire artifact directory to `processed/runs/<run_id>/` with one same-filesystem rename. There are no writes into the published tree after rename. The private lifecycle journal can record the publication afterward. If the process stops in that interval, the sealed destination remains authoritative.

This is atomic visibility for simultaneous readers of a local filesystem providing atomic directory rename. It does not guarantee durability across storage failure or power loss, and no distributed filesystem or object-store semantics were tested. Owner edits after publication are detected by validation, but the local filesystem still permits owner edits. The stage and destination belong to the same configured data root. Hard links or unrelated concurrent external edits are outside the cooperative-writer contract.

## Recovery

The reader's normal discovery excludes private stages. `unpublished()` lists failed and unfinished stages, including a process abruptly stopped with its last known state. A stage is never promoted by age or by the presence of a manifest. Restart with a new identity. Inspect the recorded PID, state and paths before archiving an abandoned stage. PID reuse is possible, so age or PID alone is insufficient to confirm abandonment. No automatic cleanup deletes research or diagnostics. A private journal can be retained for a published run independently of its artifacts.

Tests paused a publication at the rename boundary while another thread discovered runs. Only the prior publication was visible until the rename. Write failures, missing and corrupt artifacts, ID collisions and abrupt exits were also exercised. [Publisher](../../../src/sxm_mobility/experiments/publication.py) · [Regression tests](../../../tests/test_artifact_repository.py)
