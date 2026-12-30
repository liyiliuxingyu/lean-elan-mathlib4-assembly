const $=id=>document.getElementById(id);
const rows=JSON.parse($("payload").textContent);
const labels={
  3:"检测 Mathlib 路径",50:"CastMode 次序",62:"SignType 等值",65:"SignType 小于等于",68:"SignType 比较",
  100:"Bool.xor3",101:"Bool.carry",168:"允许的空白字符",169:"可打印 ASCII",170:"允许的 ASCII",
  171:"Mathlib 允许字符",202:"Char.isAscii",204:"Float 尾零计数",205:"Float32 尾零计数",215:"JSX 文本字符"
};
const notes={
  68:"参数 0、1、2 分别表示零、负、正。返回 0、1、2 分别表示小于、等于、大于。",
  100:"三元异或。三个布尔值中有奇数个 1 时返回 1，否则返回 0。",
  101:"三个布尔值中至少有两个 1 时返回 1。",
  171:"输入单个字符的十进制码点。例如大写 A 是 65。返回 1 表示该字符在允许表中。",
  204:"从 B 开始计数 A 的二进制尾零，结果按 8 位回绕。A 必须非零。",
  205:"对 32 位整数 A 计数尾零并加 B，结果按 8 位回绕。A 必须非零。",
  215:"检查 JSX 文本字符。小于号的十进制码点是 60，在这里返回 0。"
};
const examples={50:[1,2],62:[1,2],65:[1,0],68:[1,0],100:[1,0,1],101:[1,1,0],168:[32],169:[65],170:[97],171:[65],202:[65],204:[16,0],205:[128,0],215:[60]};
const ops={push:"压入栈顶",pop:"取出栈顶",mov:"复制数据",movabs:"载入立即数",and:"按位与",neg:"取相反数",sub:"减法",add:"加法",shr:"逻辑右移",imul:"乘法，保留低 64 位",cmp:"无符号比较",jae:"大于或等于时跳转",ja:"大于时跳转",jne:"不相等时跳转",jmp:"无条件跳转",call:"调用内部函数",ret:"返回",leave:"恢复调用前的栈帧"};
let current=rows[100], mode=0, category="all", position=0, active=null, trace=[], decoded, controls=[];
const num=i=>String(i).padStart(3,"0");
function short(r) {
  return labels[r.i] || r.n.replace(/^lp?_[a-z]+_/,"").replace(/^.*__private_/,"").replace(/^Mathlib_/,"").replace(/___redArg/g,"").replace(/___lam__/g," · λ").split("_00").pop();
}
function list(recenter) {
  const q=$("search").value.trim().toLowerCase(), root=$("matches");
  const results=rows.filter(r=>(category==="all" || category==="math"&&r.m.startsWith("Mathlib.") || category==="other"&&!r.m.startsWith("Mathlib.") || category==="ext"&&!r.d)
    && (!q || (/^\d+$/.test(q)?num(r.i).includes(q):[r.m,r.n,short(r),r.t].join(" ").toLowerCase().includes(q))));
  root.textContent="";
  $("count").textContent=results.length+" / 216";
  for (const b of $("tags").children) b.setAttribute("aria-pressed",String(b.dataset.kind===category));
  let target=null;
  for (const r of results) {
    const item=document.createElement("button");
    item.className="record";
    item.title=r.m+"\n"+r.n;
    for (const [tag,text] of [["i",num(r.i)],["b",short(r)],["span",r.m]]) {
      const el=document.createElement(tag);
      el.textContent=text;
      item.append(el);
    }
    item.setAttribute("aria-current",String(r===current));
    item.dataset.id=String(r.i);
    item.onclick=()=>choose(r.i);
    if (r===current) target=item;
    root.append(item);
  }
  if (!results.length) {
    const p=document.createElement("p");p.id="nomatch";p.textContent="没有匹配项，试试 100 或 Bool。";root.append(p);
  }
  if (target && recenter) {
    const a=target.getBoundingClientRect(),b=root.getBoundingClientRect();
    root.scrollTop+=a.top-b.top-(b.height-a.height)/2;
    root.scrollLeft+=a.left-b.left-(b.width-a.width)/2;
  }
}
function choose(i) {
  if (!Number.isInteger(i) || !rows[i]) return;
  current=rows[i];
  const r=current, path=r.m.split(".").join("/");
  $("crumb").textContent="#"+num(i)+"   /   "+r.m;
  $("title").textContent=short(r);
  $("kind").textContent=r.d?("UInt"+r.r):i===3?"文件系统":"无合法输入";
  $("export").textContent=r.n+"    "+r.t;
  $("summary").textContent=notes[i]||"参数按原始无符号整数接口传入，实际语义见 Lean 源码。";
  $("summary").hidden=!r.d;
  $("lean").href="Lean/"+path+".lean";
  $("c").href="C/"+path+".c";
  $("runnable").hidden=$("asm").hidden=!r.d;
  $("empty").hidden=!!r.d;
  $("inspect").hidden=!r.d;
  $("args").textContent="";controls=[];
  for (const [j,w] of r.w.entries()) {
    const el=document.createElement("label"), input=document.createElement("input");
    el.textContent="ABC"[j]+" · UInt"+w;
    input.className=w===64?"wide":w===32?"medium":"";
    input.autocomplete="off";input.inputMode="numeric";input.maxLength=20;
    input.onkeydown=e=>{if (e.key==="Enter") run()};
    input.oninput=()=>{invalidate("参数已修改，请重新模拟运行。",false)};
    el.append(input);controls.push(input);$("args").append(el);
  }
  if (!r.w.length) $("args").textContent="无参数";
  if (!r.d) {
    $("empty").textContent=i===3?"该项依赖文件系统。单独运行 RootProbe 检测当前目录下的 Mathlib 条目，目录或文件均返回 1。":"这个函数的输入类型没有元素。进入该路径会触发不可达调用，因此只展示签名与源码。";
    $("command").textContent=i===3?"Windows\\RootProbe.exe":"Windows\\Lean216.exe --info "+i;
    $("copy").disabled=false;
  } else example();
  list(true);
  if (location.hash!=="#"+i) location.replace("#"+i);
}
function example() {
  if(!current.d) return;
  const v=examples[current.i]||[7,2,3];
  controls.forEach((el,j)=>el.value=String(v[j]));
  run();
}
function invalidate(msg,error) {
  $("status").textContent=msg;$("status").className=error?"error":"";
  $("value").textContent="—";$("inspect").hidden=true;$("copy").disabled=true;
  $("command").textContent="请选择有效的参数";trace=[];
}
function run() {
  const r=current;
  if (!r.d) return;
  try {
    const args=controls.map((el,j)=>{
      if (!/^[0-9]+$/.test(el.value) || BigInt(el.value)>=(1n<<BigInt(r.w[j])))
        throw Error("参数 "+"ABC"[j]+" 需要 0 至 "+((1n<<BigInt(r.w[j]))-1n)+" 的十进制整数。");
      return BigInt(el.value);
    });
    if ([204,205].includes(r.i) && args[0]===0n) throw Error("尾零计数的首个参数必须非零。");
    const programs=r.d.map(decode);
    const both=programs.map((program,i)=>simulate(program,args,i===0,true));
    if (both[0].value!==both[1].value) throw Error("两端模拟结果有差异，请核查原始汇编。");
    const result=both[mode],value=String(result.value);
    $("inspect").hidden=false;$("status").className="";$("value").textContent=value;
    $("copy").disabled=false;
    $("status").textContent="两端模拟返回值一致   ·   Windows "+both[0].n+" 步    /    Linux "+both[1].n+" 步";
    $("command").textContent=[mode?"./Linux/Lean216":"Windows\\Lean216.exe",r.i,...args].join(" ");
    const path=(mode?"Linux":"Windows")+"/Records/G"+num(r.i)+".s";
    $("asm").href=path;$("file").textContent=path;
    for (const b of $("platform").children) b.setAttribute("aria-pressed",String(Number(b.dataset.os)===mode));
    decoded=programs[mode];trace=result.trace;
    const root=$("lines");root.textContent="";
    const frag=document.createDocumentFragment();
    for (const [i,text] of decoded.lines.entries()) {
      const line=document.createElement("div"),no=document.createElement("span");
      no.textContent=String(i+1);no.className="num";line.append(no);
      line.className="ins";
      if (text.endsWith(":")) line.classList.add("label");
      else if (text.trim().startsWith(".")) line.classList.add("dim");
      const parts=/^(\s*)([a-z]+)(.*)$/.exec(text);
      if (parts) {
        const op=document.createElement("em");op.textContent=parts[2];line.append(parts[1],op,parts[3]);
      } else line.append(text);
      frag.append(line);
    }
    root.append(frag);
    $("slider").max=String(trace.length);
    step(Math.max(0,trace.findIndex(f=>f.branch!==null)));
  } catch (e) {invalidate(e.message,true)}
}
function format(v) {
  if (v===undefined) return "—";
  if (v===-1n) return "外层返回";
  return $("base").value==="16"?"0x"+v.toString(16):v.toString();
}
function step(i) {
  if (!trace.length) return;
  position=Math.min(trace.length-1,Math.max(0,i));
  const f=trace[position], ins=f.ins;
  $("slider").value=String(position+1);
  $("step").textContent=(position+1)+" / "+trace.length;
  $("prev").disabled=$("first").disabled=!position;
  $("next").disabled=$("last").disabled=position===trace.length-1;
  if (active) active.classList.remove("active");
  active=$("lines").children[ins.n];active.classList.add("active");
  const view=$("program");
  view.scrollTop=Math.max(0,active.offsetTop-(view.clientHeight-active.offsetHeight)/2);
  const next=decoded.code[f.pc];
  let explain=ops[ins.op];
  if (ins.op==="cmp") explain+=f.cmp===0n?"，两数相等":f.cmp>0n?"，左侧较大":"，左侧较小";
  if (f.branch!==null) explain+=f.branch?"，已跳转":"，未跳转";
  $("explain").textContent="第 "+(ins.n+1)+" 行  ·  "+explain+(next?"  →  第 "+(next.n+1)+" 行":"  ·  返回 "+format(f.r.rax));
  const regs=$("regs");
  regs.textContent="";
  for (const name of ["rax","rcx","rdx","rdi","rsi","r8","r9","r10","r11","rsp","rbp","栈顶"]) {
    const line=document.createElement("div"), k=document.createElement("i"), v=document.createElement("b");
    k.textContent=name.toUpperCase();v.textContent=format(name==="栈顶"?f.top:f.r[name]);
    if (name==="栈顶") k.className="anchor";
    if (name==="rsp") line.classList.add("split");
    const last=trace[position-1];
    if(last && (name==="栈顶"?last.top!==f.top:last.r[name]!==f.r[name])) line.classList.add("changed");
    line.append(k,v);regs.append(line);
  }
}
$("tags").onclick=e=>{if (e.target.dataset.kind){category=e.target.dataset.kind;list(false)}};
$("search").oninput=()=>{list(false);$("matches").scrollTo(0,0)};
$("search").onkeydown=e=>{if(e.key==="Enter"){const first=$("matches").querySelector("button");if(first)first.click()}};
$("platform").onclick=e=>{if (e.target.dataset.os!==undefined){mode=Number(e.target.dataset.os);run()}};
$("example").onclick=example;$("run").onclick=run;
$("first").onclick=()=>step(0);$("last").onclick=()=>step(trace.length-1);
$("prev").onclick=()=>step(position-1);$("next").onclick=()=>step(position+1);
$("slider").oninput=e=>step(Number(e.target.value)-1);$("base").onchange=()=>step(position);
$("copy").onclick=async()=>{
  let done=false;
  try{await navigator.clipboard.writeText($("command").textContent);done=true}catch(e){
    const sel=window.getSelection();sel.selectAllChildren($("command"));
    try{done=document.execCommand("copy")}catch(e){}
    if(done)sel.removeAllRanges();
  }
  $("copy").textContent=done?"已复制":"请按 Ctrl+C";
  setTimeout(()=>$("copy").textContent="复制命令",1800);
};
const opening=/^#\d{1,3}$/.test(location.hash)?Number(location.hash.slice(1)):100;
choose(rows[opening]?opening:100);
window.addEventListener("hashchange",()=>{const i=Number(location.hash.slice(1));if(i!==current.i && /^#\d{1,3}$/.test(location.hash))choose(i)});
document.body.dataset.viewer="ready";
