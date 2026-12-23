import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const { instance } = await WebAssembly.instantiate(readFileSync("build/spruce.wasm"));
const spruce = instance.exports;
spruce.__wasm_call_ctors?.();

function call(name, code, ...limit) {
  const text = new TextEncoder().encode(code);
  const input = spruce.blood_alloc(text.length + 1, 16) >>> 0;
  new Uint8Array(spruce.memory.buffer, input, text.length).set(text);
  for (let size = 4096; ; ) {
    const output = spruce.blood_alloc(size, 16) >>> 0;
    const length = spruce[name](input, text.length, ...limit, output, size) >>> 0;
    const answer = length <= size && new TextDecoder().decode(new Uint8Array(spruce.memory.buffer, output, length));
    spruce.blood_free(output, size);
    if (answer) {
      spruce.blood_free(input, text.length + 1);
      return JSON.parse(answer);
    }
    size = length;
  }
}

const run = (code, steps = 1_000_000) => call("spruce_run", code, steps);

assert.deepEqual(run('print "🐟"; [1, "a"]'), {
  output: "🐟\n", value: '[1, "a"]', type: "list", steps: 5, diagnostics: [],
});
const [unknown] = call("spruce_check", '"🐟"; frae').diagnostics;
assert.equal(unknown.message, "unknown name 'frae'");
assert.equal('"🐟"; frae'.slice(unknown.range.start.character, unknown.range.end.character), "frae");
assert.equal(run("fn half(n) { n / 0 }\nhalf(2)").diagnostics[0].trace[0].name, "half");
assert.equal(run("for i in range(3000) { print i; }").output.split("\n").length, 3001);

const started = performance.now();
for (const endless of ["while true {}", "let xs = range(60000); while true { to_json(xs); }"]) {
  assert.equal(run(endless, 200_000).diagnostics[0].message, "instruction limit reached");
}
assert.ok(performance.now() - started < 5000);
console.log("Node ran, checked and stopped Spruce programs through WebAssembly");
