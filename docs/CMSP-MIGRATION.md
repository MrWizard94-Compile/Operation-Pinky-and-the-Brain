# CMSP consumer migration · 2026-12-17

The product is **Composable Modularized Software Platform (CMSP)**. [Repository](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform) · [Desktop and project compatibility](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform/blob/5edbda411d13ec5489ce1b9e31c8210ab36b5813/docs/CMSP.md) · [OPB commands](../integrations/cmsp/README.md).

The Director authorized a coordinated rename across repositories. Site navigation verified the old repository redirected to the new one. Repository ID 1455648959 and original history were retained. Never create a replacement repository under the old slug while redirects are needed.

## Compatibility and evidence

| Component | Change and verification |
|---|---|
| CMSP | Browser, desktop, player, branding, private npm package and Windows distribution names changed. The installer application ID, project files, module IDs and binary digest prefixes remain stable. [Staging](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform/actions/runs/50088321118) exercised the packaged installer and both desktop OS targets. [Main](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform/actions/runs/50191916581) is the separate publication gate. |
| OPB | From 4400e9a to [2f1bd03](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/2f1bd03d41b61fdd5969f4f3a23be84b0c4e1289). The same pinned provider launched under both option names. Different roots are refused. [Graph viewer](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/50087051143), [rendered replay](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/50087051290), [block inspection](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/50087051247) and [supervisor](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/50087051098) passed. |
| Aether | [ba617db](https://github.com/MrWizard94-Compile/Aether/actions/runs/50088972032) passed after the earlier run was superseded. Six local tests passed, including live TypeScript parity. AETHER_CMSP_CHECKOUT is preferred, AETHER_CGP_CHECKOUT remains accepted and conflicting overrides fail. |
| SEF | [043ccb3](https://github.com/MrWizard94-Compile/WPAI-Shared-Execution-Framework/commit/043ccb35a19827f98f8ff7e3a43e942bdf6eb88a) updates references. Five workflows passed. |
| Wild Fusion | [afb7a47](https://github.com/MrWizard94-Compile/Wild-Fusion/actions/runs/50087560697) maps frozen D-37 terminology to CMSP without altering hash-pinned planning inputs or changing the adoption decision. |

The inventory covered 108 repository names. Public default branches were searched from Git. Private clones required authentication, so the authenticated connector provided search, file trees and selected files. The supplementary private review checked 605 distinct source documents and manifests across 29 recursive inventories and selected subtrees of one oversized repository. It found the deliberate legacy redirect page. Indexed search missed a known checkout. Negative searches cannot certify the absence of all references, particularly in private code, historical branches, archives and external clones. Separate portfolio and knowledge links were updated in their owning repositories without copying their content here.

The original local npm run lacked dependencies including esbuild. Locked CI installations exercised the application and packaging instead. An initial compatibility harness omitted the Aether CLI and failed at initialization. The corrected harness uses the real pinned CLI. Both command paths reproduced the same pre-change G1 projection digest, `9c738648d485d00b44e211b912c4d6140d165fe20fe9017496459bebdf3b8f07`. Existing receipts, negative findings and checkpoints are unchanged.

## Rollback and limits

Keep the new repository address and all accepted dependency pins even if reverting a consumer. Restore the earlier consumer from its parent revision and point the checkout to the new address. Original viewer paths still work. No package or save migration is needed. Clean Windows CI and temporary profile tests leave physical in-place upgrades unverified. Historical workflow IDs, lock names and old binaries remain valid under their original identities.

The [Keeper proposal](CMSP-Keeper.diff) targets MIG-INV-001 on 0b9c52e. Its version is provisional pending reconciliation with other proposals. Isolated source and evolution checks passed. The suite ran 224 tests with one skip. No canonical amendment was published. [Workflow record](CMSP-workflow.json) covers OPB implementation through 2f1bd03. The later documentation and gate records are closeout evidence.
