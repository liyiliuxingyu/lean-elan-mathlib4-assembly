// SPDX-License-Identifier: Apache-2.0
// Test the extraction function from a locally built and trusted page.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { strict as assert } from "node:assert";
import { runInNewContext } from "node:vm";
const [html, inputs, outputs] = process.argv.slice(2);
const doc = readFileSync(html, "utf8");
const json = doc.split('<script id="data" type="application/json">')[1].split("</script>")[0];
const script = doc.split("<script>\n(function(){")[1].split("function anchor(")[0];
const extract = runInNewContext(script + "\nextract", {
    atob, document: {getElementById: key => {
        assert.equal(key, "data");
        return {textContent: json};
    }}
}, {timeout: 5000, contextCodeGeneration: {strings:false, wasm:false}});
function frames(p) {
    const b = readFileSync(p);
    let pos = 0;
    const parts = [];
    while (pos < b.length) {
        const len = b.readUInt32LE(pos);
        pos += 4;
        assert(len && pos + len <= b.length);
        parts.push(b.subarray(pos, pos + len));
        pos += len;
    }
    return parts;
}
let count = 0, steps = 0;
for (let n = 0; n < 35; n++) {
    const s = String(n).padStart(3,"0");
    const c = frames(join(inputs,"C"+s+".batch"));
    for (let t = 0; t < 2; t++) {
        const name = (t ? "elf" : "coff") + s;
        const obj = frames(join(outputs, name+".obj"));
        const gas = frames(join(outputs, name+".asm"));
        assert.equal(obj.length, c.length);
        assert.equal(gas.length, c.length);
        for (let j = 0; j < c.length; j++) {
            const row = extract(n*512+j,t);
            assert(c[j].equals(Buffer.from(row.c,"ascii")));
            assert(obj[j].equals(Buffer.from(row.bytes)));
            assert(gas[j].equals(Buffer.from(row.asm,"ascii")));
            let pos = row.start;
            for(const [relative, hex, instruction] of row.ops) {
                assert.equal(pos, relative + row.start);
                assert(instruction && row.asm.includes(instruction));
                const slice = Buffer.from(hex.split(" ").join(""),"hex");
                assert(obj[j].subarray(pos, pos + slice.length).equals(slice));
                pos += slice.length;
                steps++;
            }
            assert.equal(pos, row.start+row.n);
            count++;
        }
    }
}
assert.equal(count, 35112);
console.log("PASS",count,"C, object and assembly triples and",steps,"displayed instructions");
