# Composable Modularized Software Platform (CMSP)

Use [the CMSP repository](https://github.com/MrWizard94-Compile/Composable-Modularized-Software-Platform) at the [qualified revision](../../docs/REPRODUCE.md). The graph viewer accepts a checkout path followed by the Aether CLI. The [read-only inspector](../../docs/platform/README.md) accepts a checkout path and output directory.

Use integrations/cmsp, experiments/independent/cmsp_inspect.mjs and launch({cmsp, cli}). Earlier CGP commands and imports forward to the same implementation. Conflicting checkout arguments fail before loading a provider. The pinned desktop still expects CGP_DESKTOP_* and the CI job retains cgp-consumer for branch-rule compatibility. No receipt or model migration is required.

Run `node integrations/cmsp/compat.mjs ../Composable-Modularized-Software-Platform /path/to/aether` with Node 24. The test compares both launch paths, static assets and imports. Preserve the aliases while historical reproduction commands rely on them. To roll back the viewer use OPB 4400e9a with the same pinned checkout.

## Regression coverage

The graph viewer runs in the capability probes, the checkpoint inspection in independent training, and the 48-selection browser and Electron replay in the G1 inspector. Run all three against the same OPB commit. The [CPU regression](../../probes/aether/REGRESSION.md) covers the underlying Python evidence separately. Browser playback must leave the worker journals unchanged.
