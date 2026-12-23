import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { load } from "../../web/spruce.js";

const spruce = await load(new Uint8Array(readFileSync("build/spruce.wasm")));

assert.deepEqual(spruce.run('print "🐟"; [1, "a"]'), {
  output: "🐟\n", value: '[1, "a"]', type: "list", steps: 5, diagnostics: [],
});
const [unknown] = spruce.check('"🐟"; frae').diagnostics;
assert.equal(unknown.message, "unknown name 'frae'");
assert.equal('"🐟"; frae'.slice(unknown.range.start.character, unknown.range.end.character), "frae");
assert.equal(spruce.run("fn half(n) { n / 0 }\nhalf(2)").diagnostics[0].trace[0].name, "half");
assert.equal(spruce.run("for i in range(3000) { print i; }").output.split("\n").length, 3001);

const shop = readFileSync("examples/shop.spr", "utf8");
const { lines, answer } = spruce.record(shop);
assert.equal(answer.diagnostics[0].message, 'missing key "jam"');
const stockAt = (moves) => spruce.revisit(shop, moves).frames[0].variables.findIndex(({ name }) => name === "stock");
const changes = [lines.length];
while (changes.length < 4) changes.push(spruce.lastChange(shop, changes.at(-1) - 1, 0, stockAt(changes.at(-1) - 1)));
assert.deepEqual(changes.slice(1).map((moves) => lines[moves - 1] + 1), [5, 6, 5]);

const started = performance.now();
for (const endless of ["while true {}", "let xs = range(60000); while true { to_json(xs); }"]) {
  assert.equal(spruce.run(endless, 200_000).diagnostics[0].message, "instruction limit reached");
}
assert.ok(performance.now() - started < 5000);
console.log("Node ran, checked, stopped and replayed Spruce programs through WebAssembly");
