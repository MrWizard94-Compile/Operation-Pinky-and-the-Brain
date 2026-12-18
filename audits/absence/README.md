# Deletion and recall audit · 18 December 2026

[Study](../../docs/ABSENCE-TRIAL.md) · [Revisions](revisions.json) · [Partial verification](workflow.json)

Run `python -B audits/absence/recount.py` from OPB. The registered neural trial failed both lengths. In the separate paired platform diagnostic the hybrid made 21 mistakes and the neural system made 629. The first smoke seed was perfect for both. Excluding that seed gives 4,587/4,608 hybrid and 3,979/4,608 neural. An independent rerun of the entire Linux integration reproduced the archive byte for byte. The additional information used for hybrid decisions was exact membership, derived from the same events. There was no comparison of managed versus unmanaged performance.

Linux passed 135 tests and 12 archive replays. Windows CPU regression passed at both registration and result commits. Aether passed 16 local C99 VM tests. SEF ran 47 durable tests with one platform skip and passed all five hosted workflows. CMSP passed three targeted playback tests and all three hosted workflows. The [Aether matrix](https://github.com/MrWizard94-Compile/Aether/actions/runs/50315429482) and [OPB capability probes](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/50316072143) were pending at audit time.

All four trees matched reviewed contents and had zero open PRs at inspection. Structural gate-integrity screens passed. The Aether adoption scan reproduced the same 60 [historical references](../selective/aether-adoption.log) byte for byte. Other adoption scans passed. Historical findings remain open.

Keeper.diff applies with git apply --unidiff-zero against frozen Constitution 0b9c52ee9026bee33aa4a01c5e61c6c2723455d6. It rejects a nonempty published change inventory with identical baseline and final revisions. Source validation passed and 224 tests ran with one skip. The change awaits review and reconciliation with earlier proposals. Canonical law is unchanged.
