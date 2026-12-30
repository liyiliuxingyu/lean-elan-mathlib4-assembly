// SPDX-License-Identifier: Apache-2.0
"use strict";
const get = id => document.getElementById(id);
const text = (id, value) => { get(id).textContent = value; };
const node = (tag, value) => {
  const el = document.createElement(tag);
  if (value !== undefined) el.textContent = value;
  return el;
};
const fmt = n => n.toLocaleString("en-US");
const chunks = [], pending = [], count = 9;
const labels = ["尚未支持", "严格通过", "条件通过"];
const notes = ["汇编检查器未能完整验证这条证明。", "通过默认汇编检查。", "显式接受 propext 后通过，退出码为 4。"];
const kinds = {s:"定理记录",t:"定理",d:"定义",o:"不透明定义",r:"递归器",i:"归纳类型",q:"商类型",c:"构造子",a:"公理"};
let hits = [], position = 0, browsing = false, os = "windows";
let record = null, generation = 0, selection = 0, timer = 0;
const currentRoute = () => record.routes[record.ix];
const rowAt = i => chunks[Math.floor(i/meta.chunk)][i%meta.chunk];
const slot = id => Math.floor(id/meta.chunk);
window.receive = (i, data) => { chunks[i] = data; };
function part(i) {
  if (chunks[i]) return Promise.resolve(chunks[i]);
  if (pending[i]) return pending[i];
  pending[i] = new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.onload = () => {
      s.remove();
      if (chunks[i]) resolve(chunks[i]);
      else reject(Error("数据不完整  "+i));
    };
    s.onerror = () => reject(Error("无法读取  "+s.src.split("/").pop()));
    s.src = "Data/Part"+i+".js";
    document.head.append(s);
  });
  return pending[i];
}
function failed(e) {
  text("summary", "读取失败");
  text("note", String(e)+"。请将压缩包完整解压后再打开 Index.html。");
  console.error(e);
}
function refresh() {
  get("rows").replaceChildren();
  const first = position*count, last = Math.min(first+count, hits.length);
  for (const id of hits.slice(first,last)) {
    const [m, nm, state, , paths] = rowAt(id);
    const item = node("button"), box = node("div");
    item.className = "item";
    item.dataset.n = id;
    item.setAttribute("aria-current", record && record.id === id ? "true" : "false");
    const module = meta.modules[m][0];
    box.append(node("b",nm),node("small",module));
    const badge = node("span",paths.length);
    badge.className = "badge";
    item.title = nm+"\n"+module+"\n"+labels[state]+" · "+paths.length+" 项公理";
    item.append(box,badge);
    item.onclick = () => openRow(id,0,0,true).catch(failed);
    get("rows").append(item);
  }
  if (!hits.length) {
    const p = node("p","没有匹配的记录。试试缩短关键词，或取消筛选。");
    p.className = "nothing";
    get("rows").append(p);
  }
  text("summary", browsing ? fmt(hits.length)+" 条记录" : "示例 · 公理数");
  text("reset", browsing ? "返回示例" : "查看全部");
  get("pages").hidden = hits.length <= count;
  text("page",(position+1)+" / "+fmt(Math.ceil(hits.length/count)));
  get("back").disabled = first === 0;
  get("more").disabled = last >= hits.length;
  get("rows").scrollTop = 0;
}
async function search(all) {
  const epoch = ++generation;
  const q = get("search").value.trim().toLowerCase();
  const lib = get("lib").value, f = get("filter").value;
  const free = !q && !lib && !f && !all;
  const next = [];
  if (free) {
    await Promise.all(meta.examples.map(i => part(slot(i))));
    next.push(...meta.examples);
  } else {
    text("summary","正在读取本地索引…");
    const valid = meta.modules.map(m => !lib || meta.libs[m[2]] === lib);
    const byName = meta.modules.map(m => !q || m[0].toLowerCase().includes(q));
    const byAx = f.startsWith("a") ? Number(f.slice(1)) : -1;
    const pages = Math.ceil(meta.total/meta.chunk);
    for (let p = 0; p < pages; p++) {
      const block = await part(p);
      if (epoch !== generation) return;
      for (let j = 0; j < block.length; j++) {
        const [m,n,st,,paths] = block[j], id = p*meta.chunk+j;
        if (!valid[m] || !(byName[m] || n.toLowerCase().includes(q))) continue;
        if (byAx >= 0 && !paths.some(k => steps[k][4] === byAx)) continue;
        if (f === "empty" && paths.length) continue;
        if (f === "one" && !(paths.length === 1 && steps[paths[0]][4] === 2)) continue;
        if (f === "many" && !paths.some(k => steps[k][4] >= 3)) continue;
        if (f === "different" && !meta.variants[id]) continue;
        if (f.startsWith("s") && st !== Number(f.slice(1))) continue;
        next.push(id);
      }
      if ((p+1)%18 === 0) {
        text("summary","已查 "+fmt(Math.min(meta.total,(p+1)*meta.chunk))+" 条");
        await new Promise(r => setTimeout(r,0));
      }
    }
  }
  if (epoch !== generation) return;
  hits = next;
  position = 0;
  browsing = !free;
  refresh();
  if (hits.length && browsing && (!record || !hits.includes(record.id))) await openRow(hits[0]);
}
function query(all=false) {
  clearTimeout(timer);
  return search(all).catch(failed);
}
function reset(filter="",all=false) {
  get("search").value = "";
  get("filter").value = filter;
  get("lib").value = "";
  return query(all);
}
function excerpt(links) {
  return links.length ? links.map(k => meta.labels[steps[k][4]]).join("、") : "无可达公理";
}
function renderChain() {
  const {name, row, group, routes} = record;
  get("chain").hidden = !routes.length;
  get("empty").hidden = !!routes.length;
  get("list").replaceChildren();
  if (!routes.length) return;
  const path = [[name,"s",meta.lengths[group]+row]];
  let k = currentRoute();
  while (k >= 0) {
    if (path.length > 1024 || !steps[k]) throw Error("路径索引错误");
    const [name,tag,num,parent] = steps[k];
    path.push([name,tag,num]);
    k = parent;
  }
  if (path[path.length-1][1] !== "a") throw Error("缺少终点");
  text("distance","最短路径 · "+(path.length-1)+" 次引用");
  for (const [i, [name,tag,id]] of path.entries()) {
    const item = node("li");
    const badge = node("small",kinds[tag]);
    badge.append(node("span","#"+id));
    item.append(node("i",i),node("code",name),badge);
    get("list").append(item);
  }
}
function commands() {
  if (!record) return;
  const win = os === "windows", {group,row,routes} = record;
  const tool = win ? "Windows\\lean-axioms.exe" : "./Linux/lean-axioms";
  const file = (win ? "Graphs\\" : "Graphs/")+group+".bin";
  const cmd = routes.length ? "--path "+row+" "+meta.labels[steps[currentRoute()][4]] : "--show "+row;
  text("cmd",tool+" "+cmd+" "+file);
  text("hint",win ? "在解压目录打开命令提示符。程序直接读取图文件，无需安装 Lean。" :
    "在解压目录运行。若执行权限未保留，先运行 chmod +x Linux/lean-axioms。");
  for (const id of ["windows","linux"]) get(id).setAttribute("aria-pressed",String(id===os));
  text("copy","复制");
}
async function openRow(id,variant=0,ix=0,focus=false,remember=true) {
  if (!Number.isSafeInteger(id) || id < 0 || id >= meta.total) id = meta.examples[0];
  const ticket = ++selection;
  await part(slot(id));
  if (selection !== ticket) return;
  const [m,name,state,home,links] = rowAt(id);
  const [mod,main,library] = meta.modules[m];
  const contexts = [[main,home,links],...(meta.variants[id] || [])];
  if (!contexts[variant]) variant = 0;
  const [g,row,routes] = contexts[variant], group = meta.groups[g];
  if (!Number.isSafeInteger(ix) || ix<0 || ix>=routes.length) ix=0;
  record = {id,name,group,row,routes,ix,variant};
  text("library",meta.libs[library]);
  text("where",group+" · ID "+row);
  text("name",name);
  text("module",mod);
  text("state",labels[state]);
  get("state").dataset.state = String(state);
  text("note",variant ? "此状态来自原检查。当前只切换公理依赖的导入环境。" : notes[state]);
  get("contrast").hidden = contexts.length===1;
  get("group").replaceChildren();
  if (contexts.length>1) {
    contexts.forEach(([i,,v],j) => get("group").add(new Option(meta.groups[i]+" · "+v.length+" 项"+(j?"":"（清单）"),String(j))));
    get("group").value=String(variant);
    const other = variant ? contexts[0] : contexts[1];
    text("change","在 "+meta.groups[other[0]]+" 组中，结果为「"+excerpt(other[2])+"」。切换后可查看同一模块和定理的另一组结果。");
  }
  text("title","可达公理 · "+routes.length);
  text("sub",routes.length>1 ? "选择一项查看路径" : routes.length ? "根据直接引用计算" : "");
  get("tabs").replaceChildren();
  get("tabs").hidden = !routes.length;
  if (routes.length>5) {
    const choice=node("select");
    choice.setAttribute("aria-label","选择公理");
    choice.id="pick";
    routes.forEach((k,j)=>choice.add(new Option(meta.labels[steps[k][4]],String(j))));
    choice.value=String(ix);
    choice.onchange=()=>openRow(id,variant,Number(choice.value)).catch(failed);
    get("tabs").append(choice);
  } else routes.forEach((k,j) => {
    const button=node("button",meta.labels[steps[k][4]]);
    button.setAttribute("aria-pressed",String(j===ix));
    button.onclick=()=>openRow(id,variant,j).catch(failed);
    get("tabs").append(button);
  });
  renderChain();
  commands();
  for (const el of get("rows").querySelectorAll("button")) el.setAttribute("aria-current",String(Number(el.dataset.n)===id));
  const hash="#"+[id,variant,ix].join(".");
  if (remember && location.hash!==hash) location.hash=hash;
  if (focus && innerWidth <= 760) {
    get("detail").scrollIntoView({block:"start"});
    get("name").focus({preventScroll:true});
  }
}
function readHash() {
  const args = /^#(\d+)\.(\d+)\.(\d+)$/.exec(location.hash);
  const nums = args ? args.slice(1).map(Number) : [meta.examples[0],0,0];
  if (record && [record.id,record.variant,record.ix].join(".") === nums.join(".")) return;
  return openRow(...nums,false,false).catch(failed);
}
async function boot() {
  if (!window.meta || !window.steps) throw Error("缺少 Data/Meta.js 或 Data/Paths.js");
  text("walks",fmt(meta.primary));
  text("total",fmt(meta.total));
  for (const k of meta.libs) get("lib").add(new Option(k,k));
  meta.labels.forEach((k,i)=>get("axes").append(new Option(k,"a"+i)));
  get("lib").onchange=get("filter").onchange=()=>query();
  get("search").oninput=()=>{
    clearTimeout(timer); generation++;
    timer=setTimeout(()=>query(),135);
  };
  get("reset").onclick=()=>reset("",!browsing);
  get("vary").onclick=()=>reset("different");
  get("more").onclick=()=>{ if ((position+1)*count<hits.length) {position++;refresh();} };
  get("back").onclick=()=>{ if (position) {position--;refresh();} };
  get("group").onchange=()=>openRow(record.id,Number(get("group").value)).catch(failed);
  get("linux").onclick=()=>{os="linux";commands();};
  get("windows").onclick=()=>{os="windows";commands();};
  get("copy").onclick=async()=>{
    try {
      await navigator.clipboard.writeText(get("cmd").textContent);
      text("copy","已复制");
    } catch {
      const range=document.createRange();
      range.selectNodeContents(get("cmd"));
      const sel=getSelection();
      sel.removeAllRanges();
      sel.addRange(range);
      text("copy","已选中");
    }
  };
  window.addEventListener("hashchange",readHash);
  await Promise.all([readHash(),search(false)]);
}
const ready=boot().catch(failed);
