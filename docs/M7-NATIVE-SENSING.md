# M7 native memory and neural sensing

## Preregistered contract

Project baseline `88c11bd421450d6dc921593427a7c4392a1cf77a`, Aether
`a8ce09e46d1bcfec0347fb5538ee69edb408bc80` (0.37.0), Constitution v7.18.0
`0b9c52ee9026bee33aa4a01c5e61c6c2723455d6`.

Can one grant-free Aether guest derive memory and neural admission from raw
inputs and feed its existing corridor loop? The host provides a conventional
field verdict, per-tick cues, an episode's memory rows and geometry/mode.
It also owns M6 publication. Native perception projects the eight input frames
before the existing native tick loop consumes them.

- **S1. Native sensor boundary.** Accept 1–9 fixed-width episodes. Each holds
  at most two binary 32-byte memory keys and signed 32-bit values, and eight
  frames with a 32-byte ternary cue and a field bit. The guest admits memory
  only for a complete cue with one exact key and value zero. It computes
  the published parent's fixed four-input sigmoid with weights
  `(3, -3, 3, -3)`, bias `-1`, scale `10⁸` and threshold `0.9`.
  The guest reuses the M2 distance and M1 sigmoid and passes projected flags
  directly to the existing native corridor.
- **S2. Exact verification.** All 432 projected sensor frames and all 396
  ticks of the 54 original episode/mode cases must agree with the shipped
  reference, and terminal results must agree with the closed-form oracle.
  Verify individually reported flags even when the combined verdict is false.
- **S3. Controls.** Match admission on all 81 ternary neural inputs against
  the model's Python floating-point evaluator. Independently exercise empty
  memory, negative value, and one exact key beside a near key. Validate the
  complete batch before emitting any output. Cover empty, misaligned,
  over-capacity, row count, malformed key/padding, invalid cue, invalid
  field, and an invalid second episode after a valid first episode.
- **S4. Reproducibility.** Execute real pinned seed → AETH → VM with no grants.
  Repeat positive artifacts and byte-compare the retained report. Cap each
  subprocess at 60 s and the full experiment at 120 s and 256 MiB peak child
  RSS on Linux. Retain all five inherited CI jobs.

Scope is the fixed published model and bounded in-memory fixture transport.
The Python host retains conventional field feature extraction, persistent
storage and publication. Stop after the four gates. Rollback uses Git revert.

## Reproduction and local evidence

From the project root, use the CLI built with Rust 1.88.0 from the pinned
Aether source.

```sh
python -B -W error -m unittest discover -s reference -q
python -B -W error reference/native_sensing.py --cli /path/to/aether > native-sensing.jsonl
cmp docs/M7-NATIVE-SENSING-RESULTS.jsonl native-sensing.jsonl
```

The [local results](M7-NATIVE-SENSING-RESULTS.jsonl) matched all 432 input frames
and 396 ticks. The fixed sigmoid agreed with the floating-point reference
on all 81 inputs, including 15 admissions. All three memory controls
matched and all nine malformed requests were refused before any trace.
A second run reproduced identical report bytes in 24.682 s with
17,784 KiB peak child RSS on Linux. All 92 host tests passed. The earlier
bits-only native runner also reproduced its existing report byte for byte.

Each 340-byte episode stores four header bytes (gate, goal, mode, memory
count), two 32-byte key slots, two little-endian signed 32-bit values,
and eight 33-byte cue/field frames. Unused key and value slots are zero.
This transport uses key/value pairs because exact unique admission is
independent of record IDs. The guest emits the three flags per frame
and reuses the established corridor trace format. Detailed position
and outcome traces in the reference are verified against guest output.

## Technical acceptance

[Preregistration](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/09ce9b0ca1655d0cf6710a39abc09db59c1c2518) preceded implementation. The exact
[implementation](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/commit/c0721b8df21e32b9e11e87de9ce9a4f68379bbee) passed all five jobs on [staging](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48964723667) and
[main](https://github.com/MrWizard94-Compile/Operation-Pinky-and-the-Brain/actions/runs/48965119497). The native step reproduced the report and enforced the
120 s and 256 MiB budgets. A separate scratch probe forced neural admission
and the verifier caught the mismatch even though memory still refused the
same input. The [workflow record](M7-NATIVE-SENSING-WORKFLOW-RECORD.json)
contains the evidence and open project-wide governance items.
