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
const {initIndex,decode,block} = runInNewContext(script + "\n({initIndex,decode,block})", {
    atob,TextDecoder,Response,Blob,DecompressionStream,crypto,document: {getElementById: key => {
        assert.equal(key, "data");
        return {textContent: json};
    }}
}, {timeout: 25000, contextCodeGeneration:{strings:false,wasm:false}});
await initIndex();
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
let count = 0, steps = 0, fixups = 0, bytes = 0;
for (let n = 0; n < 112; n++) {
    const s = String(n).padStart(3,"0");
    const batch = await block(n);
    const c = frames(join(inputs,"C"+s+".batch"));
    for (let t = 0; t < 2; t++) {
        const name = (t ? "elf" : "coff") + s;
        const obj = frames(join(outputs, name+".obj"));
        const gas = frames(join(outputs, name+".asm"));
        assert.equal(obj.length, c.length);
        assert.equal(gas.length, c.length);
        for (let j = 0; j < c.length; j++) {
            const row = decode(n*512+j,t,batch);
            fixups+=row.refs.length;bytes+=row.n;
            assert(c[j].equals(Buffer.from(row.c,"ascii")));
            assert(obj[j].equals(Buffer.from(row.bytes)));
            assert(gas[j].equals(Buffer.from(row.asm,"ascii")));
            let pos = row.start;
            for(const [relative, hex, instruction] of row.ops) {
                assert.equal(pos, relative + row.start);
                assert(instruction.length>0);
                const slice = Buffer.from(hex.split(" ").join(""),"hex");
                assert(obj[j].subarray(pos, pos + slice.length).equals(slice));
                pos += slice.length;
                steps++;
            }
            assert.equal(pos, row.start+row.n);
            count++;
        }
    }
    if((n+1)%10===0)console.log("PASS",n+1,count,steps,fixups);
}
assert.equal(count,114500);
assert.equal(fixups,410682);
assert.equal(bytes,12733509+13465732);
console.log("PASS",fixups,"relocations",bytes,"code bytes");
console.log("PASS",count,"C, object and assembly triples and",steps,"displayed instructions");
