/* SPDX-License-Identifier: Apache-2.0
 * Interpreter for the closed vocabulary of the generated x86-64 records.
 * No host memory, external calls, machine code execution or dynamic JS.
 */
"use strict";
const word = x => BigInt.asUintN(64, x);
const origin = 0x100008n;
const registers = ["rax","rbx","rcx","rdx","rdi","rsi","r8","r9","r10","r11","rsp","rbp"];
function decode(text) {
  const lines = text.trimEnd().split("\n"), labels = new Map(), code = [];
  let entry = "lean_u64_eval";
  const ops = new Set("push pop mov movabs add sub and neg imul shr cmp jne jae ja jmp call leave ret".split(" "));
  function operand(v) {
    if (!v || registers.includes(v) || v === "cl") return v;
    if (/^[-]?[0-9]+$|^0x[0-9a-f]+$/.test(v)) return BigInt(v);
    if (v === "[rsp]") return {base:"rsp",offset:0n};
    const slot = /^\[rbp-(0x[0-9a-f]+|[0-9]+)\]$/.exec(v);
    if (slot) return {base:"rbp",offset:BigInt(slot[1])};
    throw Error("未知操作数 "+v);
  }
  for (let n=0; n<lines.length; n++) {
    const l=lines[n].trim();
    if (l.endsWith(":")) {
      labels.set(l.slice(0,-1),code.length);
    } else if (l.startsWith(".set lean_u64_eval, ")) {
      entry = l.split(", ")[1];
    } else if (l && !l.startsWith(".")) {
      const [op,a,b,rest] = l.replace("qword ptr ","").split(/,? +/);
      if (!ops.has(op) || rest) throw Error("记录中有不支持的指令");
      const dest = op[0]==="j" || op==="call";
      code.push({n, op, dest, a:dest?a:operand(a), b:operand(b)});
    }
  }
  if (!labels.has(entry)) throw Error("缺少入口");
  for (const ins of code) {
    if (!ins.dest) continue;
    if (!labels.has(ins.a)) throw Error("未知目标");
    ins.a=labels.get(ins.a);
  }
  return {lines, code, entry:labels.get(entry)};
}

function simulate(program, args, win, collect) {
  const m = new Map([[origin,-1n]]), r = {};
  for (const key of registers) r[key]=0n;
  r.rsp=origin;
  args.forEach((x,i)=>r[(win?["rcx","rdx","r8"]:["rdi","rsi","rdx"])[i]]=x);
  const address = a=>r[a.base]-a.offset;
  function read(a) {
    if (typeof a==="bigint") return a;
    if (typeof a==="string") return a==="cl"?r.rcx&255n:r[a];
    const value=m.get(address(a));
    if (value===undefined) throw Error("读取未初始化栈槽");
    return value;
  }
  function write(a,v) {
    if (typeof a==="string") r[a]=word(v);
    else m.set(address(a),word(v));
  }
  function push(v) {r.rsp-=8n; m.set(r.rsp,v)}
  function pop() {
    const v=m.get(r.rsp);
    if (v===undefined) throw Error("调用栈越界");
    r.rsp+=8n; return v;
  }
  let pc=program.entry, n=0, cmp=null;
  const trace=[];
  while (pc!==-1) {
    const ins=program.code[pc];
    if (!ins || ++n>25000) throw Error("超出记录范围");
    const {op,a,b}=ins;
    let branch=null;
    pc++;
    switch (op) {
      case "mov": case "movabs": write(a,read(b)); break;
      case "push": push(read(a)); break;
      case "pop": write(a,pop()); break;
      case "leave": r.rsp=r.rbp; r.rbp=pop(); break;
      case "ret": pc=Number(pop()); break;
      case "call": push(BigInt(pc)); pc=a; break;
      case "jmp": pc=a; break;
      case "add": write(a,read(a)+read(b)); break;
      case "sub": write(a,read(a)-read(b)); break;
      case "and": write(a,read(a)&read(b)); break;
      case "neg": write(a,-read(a)); break;
      case "imul": write(a,read(a)*read(b)); break;
      case "shr": write(a,read(a)>>(read(b)&63n)); break;
      case "cmp": cmp=word(read(a))-word(read(b)); break;
      case "jne": case "ja": case "jae":
        if (cmp===null) throw Error("缺少比较指令");
        branch=op==="jne"?cmp!==0n:op==="ja"?cmp>0n:cmp>=0n;
        if (branch) pc=a;
        break;
    }
    if (op!=="cmp" && !op.startsWith("j")) cmp=null;
    if (r.rsp<origin-65536n || r.rsp>origin+8n || (r.rsp&7n)!==0n) throw Error("栈未对齐");
    if (collect) trace.push({ins,pc,r:{...r},branch,cmp,top:m.get(r.rsp)});
  }
  if (r.rsp!==origin+8n || r.rbp!==0n) throw Error("返回栈不平衡");
  return {value:r.rax,n,trace};
}
