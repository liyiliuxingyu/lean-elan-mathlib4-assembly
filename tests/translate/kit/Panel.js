/* SPDX-License-Identifier: Apache-2.0 */
"use strict";
const el=id=>document.getElementById(id);
const data=JSON.parse(el("data").textContent);
const samples=data.samples;
const fmt=n=>String(n).replace("-","−");
const par=n=>n<0?"("+fmt(n)+")":String(n);
const tag=n=>"0x"+(2*(n>>>0)+1).toString(16).padStart(9,"0").toUpperCase();
const word=n=>"0x"+(n>>>0).toString(16).padStart(8,"0").toUpperCase();
const output=(a,x,y)=>"a = "+a+", x = "+x+", (x-a)^2 = "+y;
const text=(id,value)=>{el(id).textContent=value};
let system="coff", selected=0, pair=samples[0], domain, ok=true;
function graph(a,x,y) {
  const svg=el("curve");
  const compact=svg.clientWidth<430;
  const W=compact?380:610,H=compact?242:320;
  const left=compact?67:71,right=W-14,top=19,base=H-39;
  const f=compact?16:14, ink="#506a84", blue="#1466d8",orange="#cc4e11";
  const margin=Math.max(4,Math.ceil(Math.max(Math.abs(a),Math.abs(x),Math.abs(a-x))*.17));
  const lo=Math.min(0,a,x)-margin, hi=Math.max(0,a,x)+margin;
  domain={lo,hi,W,left,right};
  const maxY=Math.max(16,Math.round(Math.max(y*1.22,(hi-lo)**2*.18)));
  const X=u=>left+(u-lo)*(right-left)/(hi-lo);
  const Y=v=>base-(base-top)*v/maxY;
  const line=(x1,y1,x2,y2,color,width=1,dash="")=>
    '<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+dash+'"/>';
  const label=(u,v,value,anchor="middle",color=ink)=>
    '<text x="'+u+'" y="'+v+'" text-anchor="'+anchor+'" fill="'+color+'" font-size="'+f+'">'+value+'</text>';
  const dot=(u,v,r,c)=>'<circle cx="'+u+'" cy="'+v+'" r="'+r+'" fill="'+c+'" stroke="white" stroke-width="2"/>';
  function step(delta) {
    const order=10**Math.floor(Math.log10(delta));
    return Math.max(1,Math.ceil([1,2,5,10].find(k=>order*k>=delta)*order));
  }
  function short(n) {
    if(n>=1000000000)return (n/1e9)+"G";
    if(n>=1000000)return (n/1e6)+"M";
    if(n>=10000)return (n/1e3)+"k";
    return fmt(n);
  }
  let s='<defs><clipPath id="clip"><rect x="'+left+'" y="'+(top-2)+'" width="'+(right-left)+'" height="'+(base-top+5)+'"/></clipPath></defs>';
  const ds=step((hi-lo)/(compact?((hi-lo)>10000?3:5):8));
  const dt=step(maxY/4);
  for(let i=0;i<=maxY;i+=dt){
    s+=line(left,Y(i),right,Y(i),i?"#e3ecf3":"#9eb0c3");
    if(i)s+=label(left-8,Y(i)+4,short(i),"end");
  }
  for(let i=Math.ceil(lo/ds)*ds;i<=hi;i+=ds) {
    s+=line(X(i),top,X(i),base,i?"#e3ecf3":"#9eb0c3");
    if(X(i)<right-10&&X(i)>left+5)s+=label(X(i),base+22,fmt(i));
  }
  s+='<g clip-path="url(#clip)">';
  for(const [c,color,width,dash] of [[0,"#879db3",2.5,"6 6"],[a,blue,3.4,""]]) {
    const middle=(lo-c)*(hi-c);
    const d="M "+X(lo)+" "+Y((lo-c)**2)+" Q "+X((lo+hi)/2)+" "+Y(middle)+" "+X(hi)+" "+Y((hi-c)**2);
    s+='<path d="'+d+'" fill="none" stroke="'+color+'" stroke-width="'+width+'" stroke-dasharray="'+dash+'"/>';
  }
  s+=line(X(x),base,X(x),Y(y),orange,1.5,"4 4")+"</g>";
  s+=dot(X(a),base,5.8,blue)+dot(X(x),Y(y),6.4,orange);
  let value="("+fmt(x)+", "+y+")",width=(value.length*.58+1)*f;
  let px=X(x);
  if(px+width+12<right)px+=width/2+10;
  else if(px-width-12>left)px-=width/2+10;
  px=Math.max(left+width/2,Math.min(right-width/2,px));
  let py=Math.max(16,Math.min(base-18,Y(y)-(Math.abs(px-X(x))<=width/2?23:1)));
  s+='<rect x="'+(px-width/2)+'" y="'+(py-13)+'" width="'+width+'" height="26" rx="6" fill="#fff0e3"/>';
  s+=label(px,py+5,value,"middle","#983707");
  svg.setAttribute("viewBox","0 0 "+W+" "+H);
  svg.setAttribute("aria-label","顶点 ("+a+", 0)，取值点 "+value);
  svg.innerHTML=s;
  text("motion",a?"顶点向"+(a<0?"左":"右")+"移动 "+Math.abs(a)+" 个单位":"顶点在原点，两条曲线重合");
}
function instruction(a,x,y) {
  const mode=el("path").value;
  const win=system==="coff", lean=mode==="Shift", record=data[system][mode];
  const caller=record.caller,target=record.translate;
  el("win").setAttribute("aria-pressed",String(win));
  el("elf").setAttribute("aria-pressed",String(!win));
  const path=lean?(win?".\\Program.exe":"./bin/Shift"):(win?".\\Windows\\"+mode+".exe":"./Linux/"+mode);
  const extra=lean?(win?"在完整版 Test-Translate.cmd 生成的 Fields 目录中运行。":"在 Linux 完整包的根目录运行，需匹配的 musl 环境。"):"在 LeanAsm-Translate 解压目录中运行。";
  text("location",win?"PE32+ · RVA":lean?"ELF64 · PIE":"ELF64 · VA");
  text("cmd",path+" "+a+" "+x);
  text("out",output(a,x,y));
  text("where",extra+" 页面按公式预览，实测标记来自随包记录。");
  const values=[["平移量 a",a],["取值点 x",x],["减法 x − a",x-a],["平方结果",y]];
  el("regs").innerHTML=values.map(([k,v])=>"<div><span>"+k+"</span><strong>"+fmt(v)+"</strong><code>"+tag(v)+"</code></div>").join("");
  const block=(id,head,lines)=>{
    const dest=el(id);
    const strong=document.createElement("strong");
    strong.textContent=head;dest.replaceChildren(strong);
    for(const value of lines){
      const code=document.createElement("code");
      code.textContent=value;dest.append(code);
    }
  };
  block("callers",caller.name,caller.sites.map(s=>s.pc+"  ·  "+s.machine.toUpperCase().match(/../g).join(" ")));
  block("target","lp_mathlib_translate___redArg",[target.address+"  ·  "+target.length+" 字节","lean_apply_2 → lean_apply_1"]);
  text("explain","每个 CALL 的目标地址等于下一条指令地址加上有符号的 32 位位移。"+
      (lean?"完整程序中有两个静态调用位置。每组输入按分支经过其中一处。":"入口从对象中取出减法回调，先求差，再把差传给平方回调。"));
  text("details",["Lean 小整数编码为 2 × uint32(n) + 1。十六进制列从左到右列出原始 32 位值和带标记的值。",
    ...values.map(([k,v])=>k+"    "+word(v)+" → "+tag(v)),
    "",...caller.sites.map(s=>s.pc+" + 5 + "+(parseInt(s.destination,16)-parseInt(s.pc,16)-5)+" = "+s.destination),
    ...Object.entries(target.destinations).map(([k,v])=>k+"  "+v),
    "","调用者目标文件 SHA-256",caller.object,"链接后平移函数 SHA-256",target.sha256,"程序 SHA-256",record.image].join("\n"));
  text("asmHeading",win?"Windows · COFF · x64":"Linux · ELF · x86-64");
  text("asm",data[system].asm);
}
function render(){
  const [a,x,y]=pair;
  graph(a,x,y);
  const bound=Math.max(Math.abs(a),Math.abs(x));
  const span=bound<=20?20:bound<=100?100:bound<=1000?1000:23170;
  for(const [k,val] of [["ra",a],["rx",x]]){
    const r=el(k);r.min=-span;r.max=span;r.value=val;
  }
  text("expr","("+fmt(x)+" − "+par(a)+")² =");
  text("y",String(y));
  text("verified",selected>=0?"已核对六条运行路径 · 第 "+(selected+1)+" 行":"公式预览 · 未收录这组输入");
  el("verified").className=selected>=0?"hit":"";
  el("row").value=selected<0?"":selected+1;
  for(const button of document.querySelectorAll("[data-sample]"))button.setAttribute("aria-pressed",String(+button.dataset.sample===selected));
  instruction(a,x,y);
  text("copy","复制命令");
}
function invalid(message){
  ok=!message;
  el("bad").hidden=ok;text("bad",message);
  el("copy").disabled=!ok;
  el("machine").hidden=!ok;
  el("verified").className="";
  if(!ok){
    text("verified","请修正输入，图中保留上一次有效值");
    text("expr","");text("y","—");
  }
}
function edit(){
  let values=[];
  for(const k of ["a","x"]){
    const s=el(k).value;
    const good=/^-?[0-9]+$/.test(s)&&Math.abs(Number(s))<=23170;
    el(k).setAttribute("aria-invalid",String(!good));
    if(good)values.push(Number(s)||0);
  }
  if(values.length!==2)return invalid("请输入 −23170 到 23170 之间的整数。");
  invalid("");
  const [a,x]=values;
  pair=[a,x,(x-a)**2];
  selected=samples.findIndex(p=>p[0]===a&&p[1]===x);
  render();
}
function jump(i){
  selected=i;pair=samples[i];
  el("a").value=pair[0];el("x").value=pair[1];
  for(const k of ["a","x","row"])el(k).removeAttribute("aria-invalid");
  invalid("");render();
}
for(const k of ["a","x"]){
  el(k).oninput=edit;
  el("r"+k).oninput=e=>{el(k).value=e.target.value;edit()};
}
el("curve").onclick=e=>{
  if(!ok)return;
  const r=el("curve").getBoundingClientRect(),d=domain;
  const p=(e.clientX-r.left)*d.W/r.width;
  if(p<d.left||p>d.right)return;
  el("x").value=Math.max(-23170,Math.min(23170,Math.round(d.lo+(p-d.left)/(d.right-d.left)*(d.hi-d.lo))));
  edit();
};
el("row").onchange=e=>{
  const s=e.target.value,n=Number(s);
  if(/^\d+$/.test(s)&&n>=1&&n<=samples.length)jump(n-1);
  else e.target.value=selected>=0?selected+1:"";
};
el("prev").onclick=()=>jump(selected<=0?samples.length-1:selected-1);
el("next").onclick=()=>jump((selected+1)%samples.length);
el("reset").onclick=()=>jump(0);
for(const b of document.querySelectorAll("[data-sample]"))b.onclick=()=>jump(+b.dataset.sample);
for(const [k,v] of [["win","coff"],["elf","elf"]])el(k).onclick=()=>{system=v;render()};
el("path").onchange=render;
el("copy").onclick=async()=>{
  try{await navigator.clipboard.writeText(el("cmd").textContent);text("copy","已复制")}
  catch(err){
    const r=document.createRange();r.selectNodeContents(el("cmd"));
    const s=window.getSelection();s.removeAllRanges();s.addRange(r);text("copy","按 Ctrl+C");
  }
};
window.addEventListener("resize",()=>graph(...pair));
text("lean",data.lean);text("source",data.c);
jump(0);
