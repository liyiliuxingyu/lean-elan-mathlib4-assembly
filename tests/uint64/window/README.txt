LeanAsm  |  一个区间，三条编译路径
=====================================

把整个压缩包解压到新目录。先打开 Index.html，选择“跨过零”，再点“下一步”。
网页用实际 Window.s 的函数体演示比较和跳转，需要支持 BigInt 的浏览器。
在 Windows 或 Linux 上运行下面的脚本，会真正生成并运行新程序。

输入参数依次是数值 x、下界 lo、上界 hi，取值范围为 0 至 18446744073709551615。
包含下界，排除上界。lo 大于 hi 时从 lo 走到最大值，再从 0 走到 hi 之前。
两个端点相同时区间为空。程序向标准输出写 1 表示在区间内，0 表示在区间外。
命令行程序的退出码 0 表示执行成功，和打印的结果分开看。

一、直接从 Lean 生成目标文件

Windows x64 双击 Test-Window.cmd，或在命令提示符中运行 Test-Window.cmd --batch。
Linux x86-64 在解压目录运行 sh Test-Window.sh。请让临时目录支持程序执行。
两套脚本都保留新产物，输出目录见首行。解压位置和临时目录可包含空格。

从 Window.lean 生成 First.o，恢复 Window.s，重新组装为 Second.o。
比较目标文件和直接生成的汇编，再链接成独立程序，运行 Cases.tsv 的 32 组输入。
手写编译器只处理项目支持的 UInt64 子集。Windows 的 .o 是 COFF，Linux 的 .o 是 ELF。

也可以手动运行已经生成的程序，在 Windows 命令提示符下试试

  Windows\Window.exe 0 18446744073709551615 1
  Windows\Window.exe 1 18446744073709551615 1

第一条打印 1，第二条打印 0。Linux 可用 ./Linux/Window，若执行权限丢失请先 chmod +x Linux/Window。

二、由 Lean 4.39 生成 C 再生成目标文件

WindowMain.lean 复用同一个函数，另加读取三项参数的入口。
Official 目录有上游 Lean 产生的 Program.c、编译出的 Program.o、可重组的 Program.s 和
只供阅读的 Program.disasm.txt。重组请使用 Program.s。普通 .o 由链接器读取，不能直接当 C 源码输入。

三、从已有 C 重新开始

在现代 Windows x64 上，另备与本包匹配的 LeanAsm 完整版。在命令提示符中执行

  Test-Window-Full.cmd "D:\Tools\LeanAsm" --batch

请将示例路径改成包含 Lean-Builder 子目录的完整包根目录。若放在工作区内的默认位置也可双击。
此脚本调用 LeanAsmBuild.exe 的 --via-object 和 --from-c-via-object，逐字节比较生成的目标文件、
汇编和 EXE，分别运行 32 组输入。直接编译和经 C 编译只比较同一函数的结果。

Windows 7 x64 目标只用 Test-Window.cmd。已做静态检查，仍待 Windows 7 实机验证。
完整工具链的脚本需要现代 Windows。Linux 示例使用 ELF，不运行 Windows 程序。
若改动了源文件，请另存自己的副本。自测会把结果与随包发布的原版比较。

源码与复验方法
https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly
