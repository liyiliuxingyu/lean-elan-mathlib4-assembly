LeanAsm 145　从目标文件按名称提取 Bool.xor3

建议把整个 LeanAsm-Slice 文件夹解压到可写的短路径，例如 D:\LeanAsm-Slice。
已有旧版本时请换一个新目录。不要在压缩文件预览窗口里运行。
Index.html 是本地对照页，用现代浏览器打开。它按样本的指令和输入推演路径，无需联网。
Win7-Test.cmd 独立于网页，可在未安装浏览器、Lean、Python 或 GCC 的电脑上运行。

一　Windows x64 离线自测

双击 Win7-Test.cmd。脚本使用包内工具和系统命令，创建新的 Slice-数字-数字 文件夹。
每次都会从两份 slice.s 重建 Windows 与 Linux 两个 lean-slice 程序。
随后验证 18 个完整目标文件，从新还原的目标文件按名称取出十个函数，链接十个小程序。
Windows 运行五个 PE 程序。每个程序把 000 到 111 的八个返回值装成一个字节。
正确值为 0x96，即十进制 150。自测脚本本身成功时返回 0，报告含五行 PASS。
请查看结果目录中的 Report.txt、Calls.log、Refusals.log 和各样本的 Call.s。
Windows 7 x64 目前只有静态检查与这份自测。Win7-Audit.txt 记录包内六个工具的检查结果。
请在可信来源的包上运行。Core.sha256 用于发现内容变化，不能代替独立来源的签名。

二　Linux x86-64 离线自测

请在支持执行的文件系统解压。若解压工具未保留执行权限，可先在包内运行
    chmod +x Linux/*
    sh Linux.sh
它验证两种格式的 18 个文件、两份 slice.o 和十个调用目标文件，链接并运行五个 Linux 程序。
每次创建新的 Slice-Linux- 开头的目录。命令行需要 sh、cmp、sha256sum、mktemp 等基础工具。
Linux 自测不需要 Windows，也不会尝试运行 PE 程序。

三　从 C 再走一遍编译器路线，可选

Basic.lean 是 Mathlib.Data.Bool.Basic。Rebuilt.lean 是小型 Lean 样例。
两份 .c 来自 Lean 4.39.0-nightly-2026-12-19。这里从已生成的 C 开始，不附完整 Lean 工具链。
Windows 在已配置 MinGW-w64 GCC 16.2.0 与 GNU as 2.47.20260726 的命令行运行 From-C.cmd。
Linux 在 Alpine GCC 14.2.0 与 GNU as 2.44 环境运行 sh From-C.sh。
这两个脚本从同一相对目录 include 读取头文件，分别测试 -O0、-O1、-O2、-Os。
它们比较 gcc -c、gcc -S 后再 as 和包内基准的目标文件，同时比较编译器输出的 .s 文本。
工具链版本、发行版配置甚至头文件路径都可能影响逐字节比较。普通离线自测无需这些外部工具。
BasicC 目录提供原 Clang 样本作对照。Basic0、Basic1、Basic2 和 Basics 是 GCC 的四个选项。

四　只看一个函数

在本目录的 Windows 命令提示符里运行
    Windows\lean-slice.exe Objects\Windows\Basic2\Direct.o lp_mathlib_Bool_xor3 New.inc
在本目录的 Linux 终端里运行
    Linux/lean-slice Objects/Linux/Basic2/Direct.o lp_mathlib_Bool_xor3 New.inc

最后一个可选参数为八位十六进制的起始文件偏移，如 000000dc。省略时沿用原偏移。
New.inc 是用于 .image64 的指令片段。更改起始偏移只改变行号，不会修补外部引用。
工具只读可信 x86-64 可重定位目标文件，要求明确大小，拒绝重叠的重定位记录和已有输出。
文件上限为 16 MiB，单个函数上限为 256 KiB。请勿把未知片段拼入程序运行。
没有重定位也可能含外部依赖，例如指向片段外的相对跳转、RIP 相对数据或 TLS。
这里的调用模板只用于十个固定样本，执行前检查目标文件和程序的完整 SHA-256。
xor3.s 只用于生成留空的模板。请勿链接执行尚未填入函数的模板。

五　读懂三个文件

Compiler.s 是编译器给汇编器的文本。Direct.o 是包含代码、数据、符号和重定位的二进制文件。
Recovered.s 是本项目从 Direct.o 恢复的 Intel 汇编，保留完整对象布局。
这两份汇编的文字不必相同。自测比较的是恢复后目标文件的全部字节。
源项目及许可证见 LICENSE.txt、LICENSES 文件夹和
https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly
