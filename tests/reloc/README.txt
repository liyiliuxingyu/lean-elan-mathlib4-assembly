LeanAsm 146　让重定位表也能从汇编重新生成

一　直接试用

把整个 LeanAsm-Reloc 文件夹解压到可写的短路径。每次自测都会创建新目录。
打开 Index.html，在 Windows 或 Linux 下选择 xor3 和 carry。可以切换三个输入位，
也可以保存当前调用方完整的 .s 文件。网页读取实测记录，用 JavaScript 检验位移和加法。
用现代浏览器打开即可，无需安装服务。自测脚本不依赖浏览器。

Windows x64 双击 Win7-Test.cmd。脚本用包里的程序和系统命令核对文件，重建 11 个
工具目标文件以及 5 个 Windows 工具、3 个 Linux 工具，再链接两对示例程序。
实际运行其中两个 Windows 程序。看到五项 PASS 表示通过，脚本本身返回 0。
详细记录在 Reloc-数字-数字 下的 Report.txt、Tools.log、Modules.log、Calls.log 和 Refusals.log。
Windows 7 x64 目前做了静态检查并附自测。没有做过 Win7 真机或虚拟机验证。
请保留目标机上的 Report.txt 及同目录日志。

Linux x86-64 请在支持执行权限的本地目录中运行
    chmod +x Linux/*
    sh Linux.sh
脚本重组 11 个目标文件、链接并执行 Linux 工具、重建两套调用方、运行两个 Linux 程序。
结果在新的 Reloc-Linux- 目录。需要 sh、cmp、cat、mktemp 和 sha256sum 等常用命令。
两端均可离线测试。不需要 Python、GCC、Clang、LLVM 或 Lean 安装。

二　为什么只改一个字节就能改变结果

Mathlib.Data.Bool.Basic 中的 Bool.xor3 和 Bool.carry 分别计算三位相加的和位与进位。
两份调用方都引用这两个符号，选择其中一个调用。链接前，call 处同为 E8 00 00 00 00。
调用方 .o 中只有一处不同。Windows 在文件偏移 0x114 处把符号编号 10 改成 11，
Linux 在 0x1A4 处把符号编号 2 改成 3。其余字节相同。表记录和调用行的符号注释必须一致。
链接后，第二个函数的入口比第一个函数靠后 38 字节。调用位移也相差 38 字节。
两份 Windows PE 文件另有一个校验和字节不同，Linux ELF 文件只有位移字节不同。

每个程序按 000、001、010、011、100、101、110、111 顺序调用函数，把返回值装入第 0 至 7 位。
和位的结果为 150，即 0x96。进位的结果为 232，即 0xE8。按低位 + 2 × 进位可还原输入之和。
这两个非零退出码是案例的正确输出。网页展示两端四个实际程序各八次调用的结果。

三　只用项目的汇编程序

在包目录的命令提示符中运行下列三条命令。输出文件必须不存在。
    Windows\lean-reloc.exe build Demo\Windows\Basic.s Basic-new.o
    Windows\lean-reloc.exe dump Basic-new.o Basic-new.s
    Windows\lean-reloc.exe check Basic-new.o Basic-new.s
Linux 把 Windows\lean-reloc.exe 换成 Linux/lean-reloc 并使用斜杠。两端都能读 COFF 与 ELF。
用网页保存 WindowsSum.s 到当前目录，可以另行运行
    Windows\lean-reloc.exe build WindowsSum.s NewSum.o
把 NewSum.o 与最新结果目录下 Windows\Sum.o 做完整二进制比较。

.reloc64 文件使用 ASCII、LF 换行和小写十六进制。每行开头是目标文件的原始文件偏移，
不是内存地址。每个 .reloc 记录依次给出目标节号、节内偏移、符号编号、可选的 ELF 加数、重定位类型。
编号和加数使用十六进制。符号注释与代码行的 fixup 注释都会重新生成并核对。
.count 表示 COFF 大表的计数记录。代码行与重定位表可以按不同顺序排列。
未改写的节头、符号表、字符串表和部分非代码数据仍用 .hex 保留。
手写工具会从 .reloc64 重建对象并复核规范文本。互相一致的修改可以产生全新的对象，
独立的可信摘要用于确认这一次重建得到指定的目标文件。

四　适用范围

使用可信的 x86-64 可重定位文件。上限为 16 MiB 目标文件和 96 MiB 汇编文本。
本工具只支持项目已验证的布局、指令和重定位类型。普通编译器 .s、仅有一段指令的 .inc、
旧的 .image64 和可执行程序都不能直接当成 .reloc64 文本输入。
Functions.s 是留下空位的模板，禁止将它原样链接运行。自测从真实 Basic.o 提取两段指令，
核对组装后的目标和链接后的整份程序，再开始执行。不可把无重定位理解成任意代码都可独立运行。
Core.sha256 用于发现意外变动，请从可信来源取得软件包。

仓库与许可见 LICENSE.txt、LICENSES 文件夹和
https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly
