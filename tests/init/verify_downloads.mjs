// SPDX-License-Identifier: Apache-2.0
// Test the extraction function from a locally built and trusted page.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { strict as assert } from "node:assert";
import { runInNewContext } from "node:vm";
const [html, inputs, outputs] = process.argv.slice(2);
const doc = readFileSync(html, "utf8");
const json = doc.split('<script type="application/json" id="data">')[1].split("</script>")[0];
const script = doc.split("<script>\n(function(){")[1].split("function download(")[0];
const {load,detail,expand,db,init}=runInNewContext(script + "\n({load,detail,expand,db,init(a){mods=a[0];rows=a[1];foreign=a[2];batches=a[3]}})", {
    atob,TextDecoder,Response,Blob,DecompressionStream,crypto,window:{crypto},
    document:{getElementById:key=>{assert.equal(key,"data");return {textContent:json}}}
},{timeout:25000,contextCodeGeneration:{strings:false,wasm:false}});
const meta=JSON.parse(new TextDecoder().decode(await expand(db[0])));
init(meta);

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
let count=0,bytes=0,refs=0;
assert.equal(meta[1].length,33860);
for(let n=0;n<68;n++){
    const batch=await load(n);
    const s=String(n).padStart(3,"0");
    const c=frames(join(inputs,"C"+s+".batch"));
    for(let t=0;t<2;t++){
        const stem=(t?"elf":"coff")+s;
        const o=frames(join(outputs,stem+".obj"));
        const a=frames(join(outputs,stem+".asm"));
        assert(batch.length===c.length&&o.length===c.length&&a.length===c.length);
        for (let j=0;j<c.length;j++){
            let i=meta[3][n]+j, row=meta[1][i];
            assert(row[5]===n&&row[6]===j);
            assert(c[j].equals(Buffer.from(batch[j][0])));
            assert(c[j].includes(" "+row[1]+"("));
            assert(a[j].equals(Buffer.from(batch[j][2+2*t])));
            assert(o[j].equals(Buffer.from(batch[j][1+2*t])));
            const v=detail(row,t,batch[j][1+2*t]);
            assert(o[j].subarray(v.start,v.start+v.length).equals(Buffer.from(v.code)));
            for (let k=0;k<row[4].length;k++){
                const at=v.lead+k*v.step+(t?4:5);
                assert(v.code[at]===232&&v.code[at+5]===128&&v.code[at+9]===15);
            }
            bytes+=v.length;refs+=v.count;count++;
        }
    }
}
assert.equal(bytes,18258405);
assert.equal(refs,821200);
assert.equal(count,67720);
console.log("PASS",count,"C, object, assembly triples,",bytes,"code bytes,",refs,"text relocations");
