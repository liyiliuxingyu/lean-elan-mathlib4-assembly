"use strict";
const el=id=>document.getElementById(id);
const all=selector=>Array.from(document.querySelectorAll(selector));
const text=(id,value)=>{el(id).textContent=value;};
const fmt=n=>n.toLocaleString("en-US");
const desc=["严格通过","仅需 propext","暂不支持","旧版误拒"];
const short=["通过","propext","未支持","误拒"];
const color=["ok","ax","wait","reject"];
const limits={
  "ambiguous":"名称不唯一","arguments":"参数个数","axiom":"公理","constructor":"构造器",
  "default-data":"默认值的数据","default-domain":"默认值的类型","environment-limit":"环境容量",
  "expression-limit":"表达式规模","inductive":"归纳类型","kernel":"内核未判定",
  "kernel-limit":"内核预算","literal":"字面量","metadata":"元数据","opaque":"不透明定义",
  "quotient":"商类型","recursor":"递归原理"
};
const total=585804, size=9, stages=[155,157,158,159,164];
const oldRejects=new Set(/* REJECTS */);
const statusBtns=all("[data-status]");
let units=[],unitSearch=[],names=[],lower=[],why=[],where=[],details=[];
const unitId=new Uint16Array(total),state=new Uint8Array(total),stage=new Uint8Array(total),repair=new Uint8Array(total);
const hits=new Uint32Array(total);
let count=0,page=0,picked=386682,mode=-1,win=true,ready=false,debounce;
function build(tag,label,cls=""){
  const node=document.createElement(tag);
  node.textContent=label;
  if(cls) node.className=cls;
  return node;
}
function addOptions(id,values){
  for(const [value,label] of values) el(id).add(new Option(label,value));
}
function command(){
  const cmd=win?"Windows\\lean-proof-scan.exe ":"./Linux/lean-proof-scan ";
  text("command",cmd+picked+" < Review.bin");
  text("copy","复制");
  el("win").setAttribute("aria-pressed",String(win));
  el("elf").setAttribute("aria-pressed",String(!win));
}
function trace(i){
  return stages.map(s=>{
    if(stage[i] && s>=stage[i]) return state[i];
    if(repair[i] && (s===159 || (s===158 && oldRejects.has(i)))) return 3;
    return 2;
  });
}
function detail(){
  const i=picked, st=state[i], mod=units[unitId[i]], first=stage[i];
  text("id","#"+i+"  ·  "+mod[0]);
  text("tag",desc[st]);el("tag").className="chip "+color[st];
  text("theorem",names[i]);text("path",mod[1]);
  const status=[
    "严格模式与允许命题外延性的模式均通过。官方 Lean 的依赖记录为空。",
    "严格模式停在命题外延性公理。允许 propext 后通过，官方 Lean 记录的公理也只有这一项。",
    "汇编检查器在"+(where[i]==="type"?"类型":"证明")+"检查时遇到限制。此记录不对命题的真假作判断。"
  ];
  text("note",repair[i]?"第 159 阶段误拒了这条声明。第 164 阶段修正深度检查后，严格模式通过，官方 Lean 记录无公理依赖。":status[st]);
  el("note").className="note "+color[st];
  const journey=el("journey");
  journey.replaceChildren();
  trace(i).forEach((s,j)=>{
    const box=build("div","","step "+color[s]);
    box.append(build("b",stages[j]),build("span",short[s]));
    journey.append(box);
  });
  const box=el("evidence");
  box.replaceChildren();
  function pair(label,value){box.append(build("dt",label),build("dd",value));}
  pair("严格模式",st===0?"通过":"暂不支持");
  pair("允许 propext",desc[st]);
  if(st!==2){
    pair("官方公理依赖",st===0?"无":"propext");
    pair("首次通过",first===155?"第 155 阶段基线中已通过":"第 "+first+" 阶段");
  }else{
    pair("检查停点",(limits[why[i]]||why[i])+" · "+why[i]);
    pair("相关名称",details[i]==="-"?"未记录":details[i]);
  }
  command();
}
function paint(scroll=false){
  const n=Math.ceil(count/size),start=page*size,stop=Math.min(count,start+size);
  text("matches",fmt(count)+" 条声明");
  text("range",fmt(start+1)+" – "+fmt(stop));
  text("pages",fmt(page+1)+" / "+fmt(n));
  el("prev").disabled=page===0;el("next").disabled=page+1>=n;
  el("rows").replaceChildren();
  el("empty").hidden=!!count;
  el("reader").hidden=!count;
  if(!count) return;
  for(let pos=start;pos<stop;pos++){
    const i=hits[pos],st=state[i];
    const btn=build("button","");
    btn.dataset.id=i;
    btn.setAttribute("aria-current",String(i===picked));
    btn.append(build("span",names[i],"label"),build("span","#"+i+" · "+units[unitId[i]][1],"module"),
               build("span",short[st],"chip "+color[st]));
    btn.title=names[i];
    btn.onclick=()=>{
      picked=i;
      for(const b of el("rows").children) b.setAttribute("aria-current",String(b===btn));
      detail();
      if(matchMedia("(max-width:735px)").matches) el("detail").scrollIntoView({block:"start"});
    };
    el("rows").append(btn);
  }
  detail();
  if(scroll) el("rows").scrollIntoView({block:"nearest"});
}
function jump(delta){page+=delta;picked=hits[page*size];paint(true);}
function query(want=-1){
  if(!ready) return;
  clearTimeout(debounce);
  count=0;let position=-1;
  const words=el("query").value.trim().toLowerCase(), pkg=el("source").value;
  const filter=el("stage").value, code=el("reason").value;
  const number=/^#?\d+$/.test(words)?Number(words.replace("#","")):null;
  const find=number===null && words;
  for(const b of statusBtns) b.setAttribute("aria-pressed",String(+b.dataset.status===mode));
  for(let i=0;i<total;i++){
    if(number!==null && i!==number) continue;
    if(mode>=0 && state[i]!==mode) continue;
    if(filter && (filter==="repair"?!repair[i]:stage[i]!==+filter)) continue;
    if(code && why[i]!==code) continue;
    const u=unitId[i];
    if(pkg && units[u][0]!==pkg) continue;
    if(find && !lower[i].includes(words) && !unitSearch[u].includes(words)) continue;
    if(i===want) position=count;
    hits[count++]=i;
  }
  picked=position<0?hits[0]:want;
  page=position<0?0:Math.floor(position/size);
  paint();
}
function clear(){
  for(const id of ["query","source","stage","reason"]) el(id).value="";
  mode=-1;
}
function preset(example){
  if(!ready) return;
  clear();
  if(example==="repair") el("stage").value="repair";
  else el("query").value="#"+example;
  query(example==="repair"?386682:+example);
}
el("about").onclick=()=>{
  const show=el("help").hidden;
  el("help").hidden=!show;
  el("about").setAttribute("aria-expanded",String(show));
  el("about").querySelector("span").textContent=show?"－":"＋";
};
el("query").oninput=()=>{clearTimeout(debounce);debounce=setTimeout(()=>query(),145);};
for(const id of ["source","stage","reason"]) el(id).onchange=()=>query();
el("reset").onclick=()=>{clear();query(386682);};
el("prev").onclick=()=>jump(-1);el("next").onclick=()=>jump(1);
el("win").onclick=()=>{win=true;command();};
el("elf").onclick=()=>{win=false;command();};
el("copy").onclick=async()=>{
  const output=el("command");
  try{await navigator.clipboard.writeText(output.textContent);text("copy","已复制");}
  catch{
    const r=document.createRange();r.selectNodeContents(output);
    const s=window.getSelection();s.removeAllRanges();s.addRange(r);
    text("copy","已选中");
  }
};
for(const b of statusBtns) b.onclick=()=>{
  if(!ready) return;
  mode=mode===+b.dataset.status?-1:+b.dataset.status;
  if(mode!==2) el("reason").value="";
  query();
};
for(const b of all("[data-example]")) b.onclick=()=>preset(b.dataset.example);
async function decode(){
  if(typeof DecompressionStream==="undefined") throw Error("请使用支持 DecompressionStream 的现代浏览器");
  const binary=atob(el("packed").textContent.trim());
  el("packed").remove();
  const bytes=new Uint8Array(binary.length);
  for(let i=0;i<bytes.length;i++) bytes[i]=binary.charCodeAt(i);
  const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  const data=await new Response(stream).text();
  const end=data.indexOf("\n\n");
  units=data.slice(0,end).split("\n").map(line=>line.split("\t"));
  unitSearch=units.map(row=>row[1].toLowerCase());
  const counts=[0,0,0], limitCounts=new Map();
  let start=end+2, n=0, repaired=0;
  while(start<data.length){
    const offset=data.indexOf("\n",start);
    if(offset<0 || n>=total) throw Error("声明表长度错误");
    const line=data.slice(start,offset).split("\t");
    const i=n++;
    unitId[i]=+line[0];
    names.push(line[1]);lower.push(line[1].toLowerCase());
    state[i]=+line[2];stage[i]=+line[3];repair[i]=+line[4];
    counts[state[i]]++;repaired+=repair[i];
    where.push(line[5]);why.push(line[6]);details.push(line[7]);
    if(state[i]===2) limitCounts.set(line[6],(limitCounts.get(line[6])||0)+1);
    start=offset+1;
  }
  if(units.length!==12120 || n!==total || counts.join("/")!=="38077/31858/515869" || repaired!==7)
    throw Error("汇总数字与数据表不符");
  addOptions("source",[...new Set(units.map(row=>row[0]))].sort().map(s=>[s,s]));
  addOptions("reason",[...limitCounts].sort((a,b)=>b[1]-a[1]).map(([s,n])=>[s,(limits[s]||s)+" · "+fmt(n)]));
  for(const b of all(".filters input,.filters button,.filters select")) b.disabled=false;
  ready=true;query(386682);el("message").hidden=true;
  document.documentElement.dataset.ready="true";
}
const loaded=decode().catch(error=>{
  text("message","无法读取记录。"+error.message+"。也可以运行命令行自测。");
  document.documentElement.dataset.ready="false";
});
