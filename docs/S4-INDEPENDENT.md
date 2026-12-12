# S4 independent block training

## Registration

Continue from 2a98a8304b15cb26540be3ba97b47f69d3484347. Retain the
radial seed 331 regression task and training prefix of 16. Compare
10,310 blocks (1,000,070 neurons) with one block and the affine fit.
Use four full batch updates, Q12 rate 1/4 and half momentum, 16
validation and 32 held-out examples. Preserve the exact model and
optimizer layout. Check the single block against the existing update
four digest. Use fixed Aether mean reduction and a specialized Aether
kernel with packed storage and bounded tiles. Recompute all block
predictions independently, verify all updates for the small control
and at least first, middle and last banks on every large step.
Save and restore at two and four steps. Recompute training predictions
after the midpoint reload. Require at least 50% lower held-out squared
error than zero prediction, changed parameters in both layers and
exact state recovery. Compare control wins separately. One familiar
seed measures training capacity only. Cap execution at eight workers,
60 seconds per guest process, 1800 seconds per trial, 384 MiB host
and 256 MiB per child peak RSS. Preserve negative results. No
continuous experiential learning.
