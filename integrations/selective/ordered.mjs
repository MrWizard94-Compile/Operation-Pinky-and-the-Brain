import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import { replayOrdered } from "./src/foundations/event-replay.ts";

const traces = JSON.parse(readFileSync(0, "utf8"));
let updates = 0;
for (const trace of traces) {
  const [packet, history, terminal] = trace.map(hex => Buffer.from(hex, "hex"));
  const log = replayOrdered(packet, history, terminal);
  updates += log.length;
  assert.throws(() => replayOrdered(packet.subarray(0,-4), history, terminal));
  const duplicate = Buffer.from(packet);
  duplicate[5] = duplicate[1];
  assert.throws(() => replayOrdered(duplicate, history, terminal));
  // Corrupt a superseded value, leaving the terminal projection unchanged.
  const i = log.findIndex((e, idx) => log.slice(idx+1).some(next => next.key === e.key));
  assert.ok(i >= 0);
  history[2+3*i] ^= 1;
  assert.throws(() => replayOrdered(packet, history, terminal), /History mismatch/);
}
assert.equal(updates, 10240);
console.log(JSON.stringify({updates, refused: 3*traces.length}));
