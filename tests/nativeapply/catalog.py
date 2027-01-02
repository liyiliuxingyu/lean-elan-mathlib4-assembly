#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Enrich the existing offline catalog with the exact native callback fixtures."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tests/apply"))
from apply_catalog import bundle, save, digest, require
from trace_apply import model


def extra(i,plan):
    nodes, _, literals, _, program=model(plan)
    calls=[[result,args] for op,result,args in program if op=="apply"]
    require(calls and all(1<=len(args)-1<=16 for result,args in calls),i)
    return [len(nodes)-len(literals),calls]


def template():
    kit=Path(__file__).parent/"kit"
    html=(ROOT/"tests/apply/kit/Index.html.in").read_text("utf8")
    def edit(old,new):
        nonlocal html
        require(html.count(old)==1,("template marker",old))
        html=html.replace(old,new)
    edit("167 &nbsp;","168 &nbsp;")
    edit("闭包与对象","独立运行时")
    edit("追踪闭包调用 ·","追踪汇编回调 ·")
    edit("追踪闭包调用","追踪汇编回调")
    edit("沿着一条 Lean 调用链，查看参数如何入栈、字段如何保留，以及链接器如何填入目标地址。",
         "选一个 Lean 函数，查看闭包参数如何进入回调，再用本机程序复验。")
    edit("真实 Lean 运行时已验证","独立汇编运行时已验证")
    edit("Windows 和 Linux 均在真实 Lean 运行时中用构造的闭包与字段复验，覆盖独占与共享引用。",
         "两个平台均使用独立汇编运行时，按同一批构造的闭包与字段复验。")
    edit("PIE 地址","虚拟地址")
    edit("ELF · +0x","ELF · VA 0x")
    edit("ELF PIE +0x","ELF VA 0x")
    edit("PIE +0x","VA 0x")
    edit("验证程序入口位于","该函数在验证程序中的入口位于")
    edit("LeanAsm-Apply 目录。输出文件名须为新名称。Windows 也可双击 Pick.cmd，输入 \"+id+\" 生成两种目标文件。",
         "LeanAsm-Boxed 目录。前两行分别运行原始目标文件和重新汇编后的程序。后续命令单独提取该函数，输出文件名须为新名称。")
    edit("可在自测包中用 Pick.cmd 选择函数。","可在包内运行 Object 程序并传入编号。")
    edit("可用包内 Pick.cmd 选择编号。","可改用包内的命令行程序。")
    edit('let cmd=[folder+',r'let cmd=[el("execute").textContent,(platform?"./Linux/Listing ":".\\Windows\\Listing.exe ")+id,"",folder+')
    edit("</style>",(kit/"Panel.css").read_text("utf8")+"\n</style>")
    edit('<div id="pathnote"></div></div>','<div id="pathnote"></div></div>\n'+(kit/"Panel.html.in").read_text("utf8"))
    edit("function explain(id,v){",(kit/"Panel.js").read_text("utf8")+"\nfunction explain(id,v){")
    edit("  const step=v.steps.filter(x=>x<=i).length-1;", """  const step=v.steps.filter(x=>x<=i).length-1;
  const last=r[3].slice(0,step+1).filter(x=>x[0]==="apply").length-1;
  nativeStep(id,Math.max(0,last));""")
    return html.encode()


def build(inputs,objects,windows,linux,out):
    data=bundle(inputs,objects,windows,linux,extra=extra)
    save(out,template().replace(b"@CATALOG@",data))
    print("PASS",len(data),digest(data),out.stat().st_size,digest(out.read_bytes()))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("inputs","objects","windows","linux","out"):
        p.add_argument(key,type=Path)
    build(**vars(p.parse_args()))
