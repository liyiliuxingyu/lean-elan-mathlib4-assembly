"use strict";
const $ = id => document.getElementById(id);
const kinds = {t:"定理", d:"定义", i:"归纳类型", a:"公理", o:"不透明定义",
               c:"构造函数", r:"递归器", q:"商原语"};
const all = declarations.map((_,i) => i);
const byName = new Map(declarations.map((r,i) => [r[0],i]));
const popular = ["funext","Quot.sound","Nat.add_zero","Nat.add","Nat","List","propext",
                 "Classical.choice","Bool.not","Eq.refl","Eq.rec","System.Platform.getNumBits"].map(n => byName.get(n));
const roots = [...popular, ...all.filter(i => !popular.includes(i)).sort((a,b) => {
    const x = declarations[a][0], y = declarations[b][0];
    return (x > y) - (x < y);
})];
const incoming = all.map(() => [[],[]]);
declarations.forEach((r,i) => {
    for (const k of [0,1]) r[3+k].forEach(j => incoming[j][k].push(i));
});
const stack = [], perPage = 12;
let hits, page = 0, selected = popular[0], reverse = false, windows = true;
function node(tag, cls, content) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (content !== undefined) n.textContent = content;
    return n;
}
function press(id, active) {
    $(id).setAttribute("aria-pressed", String(active));
}
function search() {
    const q = $("search").value.toLowerCase().trim();
    const m = $("scope").value, k = $("kind").value;
    hits = roots.filter(i => {
        const [key,mod,tag] = declarations[i];
        return (!k || k === tag) && (!m || m === mod) &&
            (key.toLowerCase().includes(q) || mod.toLowerCase().includes(q));
    });
    if (q) hits.sort((i,j) => rank(i)-rank(j));
    function rank(i) {
        const key = declarations[i][0].toLowerCase();
        return key === q ? 0 : key.startsWith(q) ? 1 : 2;
    }
    $("summary").textContent = !m && !k && !q ? "常用示例 · 共 4,504 条" : "匹配 "+hits.length+" 条";
    page = 0;
    showPage();
}
function showPage() {
    const end = Math.max(1,Math.ceil(hits.length/perPage));
    $("pnum").textContent = hits.length ? (page+1)+" / "+end : "0 / 0";
    $("prev").disabled = !page;
    $("next").disabled = page+1 >= end;
    const list = $("names");
    list.replaceChildren();
    if (!hits.length) list.append(node("p","","没有匹配项，请修改关键词或筛选条件。"));
    hits.slice(page*perPage,(page+1)*perPage).forEach(i => {
        const [key,mod,tag] = declarations[i], b = node("button","node");
        b.title = mod+" · "+key;
        b.setAttribute("aria-current",String(i === selected));
        b.append(node("code","",key),node("span","",kinds[tag]));
        b.onclick = () => openItem(i);
        list.append(b);
    });
    list.scrollTop = 0;
}
function openItem(i) {
    if (selected !== i) stack.push([selected,reverse]);
    selected = i;
    reverse = false;
    draw(true);
}
function link(i) {
    const [key,mod,tag] = declarations[i];
    const b = node("button","",key);
    b.title = mod+" · "+kinds[tag];
    b.onclick = () => openItem(i);
    return b;
}
function part(label, ids, empty) {
    const group = node("section","part"), header = node("div","groupHead");
    header.append(node("span","",label),node("span","count",ids.length));
    group.append(header);
    if (!ids.length) group.append(node("p","",empty));
    const list = node("div","linkrow");
    let pos = 0;
    const more = node("button","more","再显示 30 条");
    function extend() {
        const stop = Math.min(ids.length,pos+30);
        for (;pos<stop;pos++) list.append(link(ids[pos]));
        if (pos < ids.length) list.append(more);
        else more.remove();
    }
    more.onclick = extend;
    if (ids.length) { extend(); group.append(list); }
    $("edges").append(group);
}
function paths(to) {
    const parent = new Map([[selected,-1]]), q = [selected];
    for (let k=0;k<q.length;k++) {
        const v = q[k], r = declarations[v];
        for (const w of [...r[3],...r[4]]) {
            if (!parent.has(w)) { parent.set(w,v); q.push(w); }
        }
    }
    return to.map(j => {
        const path = [];
        for (;j!==-1;j=parent.get(j)) {
            if (!parent.has(j)) throw Error("missing axiom");
            path.push(j);
        }
        return path.reverse();
    });
}
function commands() {
    press("win",windows); press("linux",!windows);
    const [key,mod] = declarations[selected], sep = windows ? "\\" : "/";
    const file = "Modules"+sep+mod.replaceAll(".",sep)+".olean";
    const arg = windows ? '"'+key+'"' : "'"+key.replaceAll("'","'\\''")+"'";
    $("example").textContent = (windows ? "Windows\\lean-edges.exe" : "./Linux/lean-edges")+" --refs "+file+" "+arg;
    $("tip").textContent = windows ? "在解压目录打开命令提示符。Win7-Test.cmd 可从汇编重建工具并复验。"
        : "在解压目录运行。若解压时未保留执行权限，先执行 chmod +x Linux/lean-edges。";
}
function draw(move) {
    const [key,mod,tag,types,values,idx,axes] = declarations[selected];
    $("back").disabled = !stack.length;
    $("title").textContent = key;
    $("origin").textContent = mod;
    $("meta").replaceChildren(node("span","pill",kinds[tag]),node("span","","声明 "+selected));
    if (idx>=0) $("meta").append(node("span","","定理记录 "+idx));
    $("edges").replaceChildren();
    press("direct",!reverse); press("reverse",reverse);
    if (reverse) {
        const [a,b] = incoming[selected];
        part("类型中引用",a,"样本内没有匹配的声明。");
        part("正文或构造列表中引用",b,"样本内没有匹配的声明。");
    } else if (tag==="q") {
        part("商原语",[],"按 Lean 的公理收集规则，商原语不继续展开。");
    } else {
        part("类型",types,"类型没有直接引用其他常量。");
        if ("itdo".includes(tag)) part(tag==="i" ? "构造函数" : tag==="t" ? "证明正文" : "定义值",
                                     values,"没有直接引用其他常量。");
    }
    $("axbox").hidden = tag!=="t";
    $("routes").replaceChildren();
    if (tag==="t") {
        for (const chain of paths(axes)) {
            const line = node("div","flow");
            line.append(node("code","",key));
            chain.slice(1).forEach(i => line.append(node("span","","→"),link(i)));
            $("routes").append(line);
        }
        $("detail").textContent = axes.length ? "在本次导入环境中，为每条可达公理显示一条最短路径。"
            : "没有可达公理。仅凭这个结果无法判定证明是否有效。";
    }
    commands();
    showPage();
    if (move) {
        $("title").focus({preventScroll:true});
        const top = $("focus").getBoundingClientRect().top;
        if (top < 0 || top > innerHeight*0.4) $("focus").scrollIntoView({block:"start"});
    }
}
for (const name of new Set(declarations.map(r => r[1]))) $("scope").add(new Option(name,name));
for (const [k,name] of Object.entries(kinds)) $("kind").add(new Option(name,k));
$("search").oninput = search;
$("search").onkeydown = e => { if (e.key==="Enter" && hits.length) openItem(hits[0]); };
$("kind").onchange = $("scope").onchange = search;
$("next").onclick = () => { page++; showPage(); };
$("prev").onclick = () => { page--; showPage(); };
$("home").onclick = () => {
    $("kind").value = $("scope").value = $("search").value = "";
    search(); openItem(popular[0]);
};
$("back").onclick = () => { [selected,reverse] = stack.pop(); draw(true); };
$("direct").onclick = () => { reverse = false; draw(false); };
$("reverse").onclick = () => { reverse = true; draw(false); };
$("win").onclick = () => { windows = true; commands(); };
$("linux").onclick = () => { windows = false; commands(); };
search();
draw(false);
