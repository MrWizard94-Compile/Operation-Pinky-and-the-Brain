import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { replayLatest } from "./src/foundations/event-replay.ts";

const traces = JSON.parse(readFileSync(0, "utf8"));
let updates = 0;
for (const [events, projection] of traces) {
  const input = Buffer.from(events, "hex");
  const terminal = Buffer.from(projection, "hex");
  const timeline = replayLatest(input, terminal);
  const state = new Map();
  for (const {key, previous, value, index} of timeline) {
    assert.equal(previous, state.get(key) ?? null);
    assert.equal(key, input[3*index]);
    assert.equal(value, input.readUInt16LE(3*index+1));
    state.set(key, value);
  }
  assert.equal(timeline.length*3, input.length);
  updates += timeline.length;
  terminal[2] ^= 1;
  assert.throws(() => replayLatest(input, terminal), /Projection mismatch/);
}
assert.equal(updates, 1024);
console.log(JSON.stringify({updates, refused: traces.length}));
