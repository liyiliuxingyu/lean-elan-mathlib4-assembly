// SPDX-License-Identifier: Apache-2.0
// Run the checked-in offline viewer against fixture data. No network or browser required.
"use strict";
const vm = require("node:vm");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const html = fs.readFileSync(path.join(__dirname,"../../tools/index.html"),"utf8");
const code = html.split("<script>")[1].split("</script>")[0];
const ui = new Map();
class Element {
  constructor() {
    this.style = {};
    this.value = "";
    this.attributes = {};
    this.children = [];
    this._text = "";
  }
  set textContent(t) { this._text=String(t); this.children=[]; }
  get textContent() { return this._text; }
  setAttribute(k,v) { this.attributes[k]=String(v); }
  appendChild(v) { this.children.push(v); }
  add(v) { this.children.push(v); }
}
for (const m of html.matchAll(/\bid="([^"]+)"/g)) ui.set(m[1],new Element());
const node = id => {assert.ok(ui.has(id),id);return ui.get(id);};
const rows = Array.from({length:70},(_,n)=>{
  const mod = "Init.Fixture.N"+String(n).padStart(3,"0");
  const symbol = "l_foo" + String(n).padStart(3,"0");
  return [mod,n<60?"lean4":"small",90-n,120+n,250,3*n,"initialize_"+n,
          "asm "+n,"dump "+n,symbol,symbol+"\ninitialize_"+n];
});
const data = {build:{platform:"windows",configuration:{toolchain:"fixture",target:"x86_64"},
                     public_functions:140,counts:{lean4:60,small:10}},modules:rows};
const scope = {document:{getElementById:node,createElement:()=>new Element()},
               Option:class {constructor(text,value){this.text=text;this.value=value;}},data};
vm.runInNewContext(code.replace("/* EXPORT_DATA */null","data"),scope,{timeout:3000});
assert.equal(node("results").children.length,32);
assert.equal(node("page").textContent,"1 / 3");
node("next").onclick();
node("next").onclick();
assert.equal(node("results").children.length,6);
assert.equal(node("next").disabled,true);
node("prev").onclick();
node("results").children[3].onclick();
assert.equal(node("module").textContent,"Init.Fixture.N035");
node("objTab").onclick();
assert.equal(node("sample").textContent,"dump 35");
node("srcTab").onclick();
assert.equal(node("sample").textContent,"asm 35");
node("q").value="Init\\Fixture/N067.disasm.txt";
node("q").oninput();
assert.equal(node("links").children.length,5);
assert.equal(node("links").children[4].href,"Init/Fixture/N067.disasm.txt");
node("q").value="l_FOO057";
node("q").oninput();
assert.equal(node("functions").textContent,"l_foo057");
assert.equal(node("matches").open,true);
node("package").value="small";
node("package").onchange();
assert.equal(node("sample").hidden,true);
assert.equal(node("links").children.length,0);
node("q").value="";
node("q").oninput();
node("order").value="5";
node("order").onchange();
assert.equal(node("results").children[0].textContent,"Init.Fixture.N069");
assert.equal(node("results").children.length,10);
console.log("PASS: pagination, selection, previews, links, paths, symbol search, packages and sort");
