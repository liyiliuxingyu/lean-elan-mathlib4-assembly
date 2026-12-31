LeanAsm 160  ·  Lean 生成的 C  →  目标文件  →  汇编  →  目标文件

先解压到可写目录。在 Windows x64 上打开 Pick.cmd，按回车查看编号 3620。
打开 Index.html 可以按模块、符号、编号或函数形态搜索。无需联网。
Windows 7 SP1 x64 请运行 Win7-Test.cmd。它使用系统自带的 cmd、fc 和 findstr，
以及本包提供的程序。每次在新的 Check-数字-数字 目录写报告和对照文件。
完成后请看 Report.txt 中的八条 PASS。完整测试建议留出 100 MiB。
Windows 7 在本项目中只做静态检查，尚无该系统的实机或虚拟机运行记录。
Linux x86-64 解压后在本目录执行 sh Linux.sh。若解压工具去除了执行权限，
先执行 chmod +x Linux/lean-* Linux/Direct 。Linux 也会生成独立目录和八条 PASS。

以下命令从 17,556 个函数中提取第 926 号，生成两个平台的可重定位目标文件。
命令在本包根目录运行。输出必须使用尚不存在的文件名。
Windows\lean-c-leaf.exe --pick 926 Library.bin Input.c
Windows\lean-c-leaf.exe --coff Input.c Win.o
Windows\lean-c-leaf.exe --recover Win.o Win.s
Windows\lean-c-leaf.exe --assemble Win.s WinAgain.o
fc.exe /b Win.o WinAgain.o
Windows\lean-c-leaf.exe --elf Input.c Linux.o
Windows\lean-c-leaf.exe --recover Linux.o Linux.s
Windows\lean-c-leaf.exe --assemble Linux.s LinuxAgain.o
fc.exe /b Linux.o LinuxAgain.o

Linux 下把程序名换成 ./Linux/lean-c-leaf ，把最后的比较命令换成 cmp。
--asm-coff 和 --asm-elf 可从 C 直接写汇编。--recover 实际读取 .o。
.s 使用 Intel 语法，能由目标平台的 GNU as --64 组装。GNU as 会重新分配节、
符号和填充。本工具的 --assemble 只处理规范文本，复原原 .o 的每个字节。

Windows/Direct.exe 直接执行本项目生成的 17,556 个函数。
Windows/Assembled.exe 执行从目标文件恢复的汇编，经 GNU as 组装并链接。
Windows/Clang.exe 和 Windows/GCC.exe 执行原 C，使用配套 Lean 4.39 头文件。
四个程序各进行 245,232 次检查，使用受控的对象布局、标记值和引用计数。
Linux/Direct 是同一批函数的静态 ELF 测试。零退出码表示内部断言和计数通过。

版本为 Lean 4.39.0-nightly-2026-12-19，输入是已核对的 517,741 个 C 函数中的
17,556 个，分布在 2,876 个模块，包含 13,936 个 Mathlib 函数。
本工具用手写 x86-64 汇编实现。支持单个 LEAN_EXPORT lean_object* 定义、
最多 64 个对象参数、直接返回、lean_box 非负 31 位整数、最多 32 层
lean_ctor_get 和末尾的一次 lean_inc 或 lean_inc_ref 。它假定输入由该版 Lean
生成，调用方保证对象类型、构造器字段数、所有权及运行时布局正确。
不能把任意 C、任意二进制、完整 Lean 模块或 .olean 交给这个编译器。
测试程序没有执行 Lean 原始证明或构建完整运行库。还原汇编不能找回证明和注释。

Library.tsv 中的编号从 0 开始。Library.bin 存放原始函数定义，每条记录是
4 字节小端长度及对应内容。C 目录下为相同内容按 512 条一组切分的 35 个批次。
Batches.txt 每行依次记录批号、C、COFF、COFF 汇编、ELF 和 ELF 汇编的 SHA-256。
Windows/Leaf.field64 和 Linux/Leaf.field64 是编译器对象本身的可逆字段表示。
Source/lean4 中为编译器的汇编源码。版权和许可说明见 LICENSE 与 LICENSES。
