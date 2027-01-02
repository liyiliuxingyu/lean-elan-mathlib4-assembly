function nativeStep(id,index){
 const row=rows[id],extra=row[11],calls=extra[1],record=calls[index],args=record[1];
 const n=args.length-1,total=n+1,indirect=total>16;
 const regs=platform?["RDI","RSI","RDX","RCX","R8","R9"]:["RCX","RDX","R8","R9"];
 const key=k=>k<32?"参数 "+(k+1):"值 "+(k-31);
 const where=j=>indirect?"["+regs[0]+"+"+(8*j)+"]":j<regs.length?regs[j]:"[rsp+"+(8*(platform?j-5:j+1))+"]";
 text("nativeId",(index+1)+" / "+calls.length+"   asm_cb"+n);
 text("nativeABI",indirect?regs[0]+" → 指针数组":(platform?"System V":"Win64")+" · "+total+" 个位置");
 const flow=el("flow");flow.textContent="";
 function item(src,dest){
  const tag=document.createElement("span"),strong=document.createElement("b");
  tag.textContent=src;strong.textContent=dest;tag.appendChild(strong);flow.appendChild(tag)
 }
 item("捕获标记 · "+(2*args[0]+1),where(0));
 args.forEach(function(k,j){if(j)item(key(k),where(j))});
 item("返回 · "+key(record[0]),"RAX");
 text("nativeNote","测试闭包来自"+key(args[0])+"。运行时在回调前释放旧闭包的持有权，首个位置传入捕获的槽号 "+args[0]+"，其余 "+n+" 个位置按顺序传递实参。"+
  (indirect?"总数超过 16，改传连续指针数组。":"此处的栈偏移从进入回调时的 RSP 开始计算。")+
  "测试先执行独占路径，再额外持有每个堆对象执行共享路径。");
 text("execute",(platform?"./Linux/Object ":".\\Windows\\Object.exe ")+id);
 text("expected",calls.length*2+" 次回调 · "+extra[0]*2+" 个输入对象");
}
