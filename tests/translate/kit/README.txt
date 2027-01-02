LeanAsm 169 · 在 x86-64 上运行 Mathlib 的平移函数
==================================================

先把 LeanAsm-Translate 整个目录解压到可写的短路径。
打开 Index.html 即可离线查看抛物线、Lean 的小整数和已链接的 CALL。
网页只根据输入预览并查询实测表。要在自己机器上执行，请使用以下命令。

Windows x64

    Win7-Test.cmd
    Windows\Object.exe 3 13
    Windows\Listing.exe 5 2 -4 7

Linux x86-64

    sh Linux.sh
    ./Linux/Object 3 13
    ./Linux/Listing 5 2 -4 7

Linux 需要 sh、sha256sum、cmp、mktemp 等常用命令，以及保留执行权限的解压工具。
如果图形解压器没有还原执行位，请在解压目录中执行

    chmod +x Linux/Object Linux/Listing Linux/lean-c-apply Linux/lean-fieldview

自测会新建 Check- 开头的目录，保留 Report.txt。Windows 脚本可传 --batch。
请先核对完整 ZIP 的 SHA-256。只使用你信任的程序、源码和目标文件。
Windows 7 SP1 x64 做过导入表和系统版本的静态筛查，提供本机自测。
尚无 Windows 7 实机结果。网页建议在现代浏览器打开，命令行测试不需要浏览器。

怎样读一组结果

    a = 3, x = 13, (x-a)^2 = 100

每次输入一对整数，先 a 后 x。也能给出多对，或不传参数运行五组示例。
先算 x − a，再平方。平移量为负数代表向左移动。
仅支持十进制整数、可选的负号与前导零，范围为 −23170 到 23170。
差的绝对值最大为 46340，平方不超过 2147395600。32 位小整数足够表示它。
缺少参数或输入非法时返回 2，前面已经正确计算的结果仍会输出。

从 Lean 到汇编

    Source/examples/TranslatedSquare.lean   Lean 定义、定理和完整程序
    Full/Windows/Program.c                Lean 编译器在本例中生成的 C
    Full/Windows/Program.o                同一个调用者的 Windows COFF
    Full/Windows/Program.s                可还原完整 COFF 的 .field64 文本
    Full/Linux/Program.s                  对应 Linux 调用者的 Intel 汇编
    Example/Input.c                       Mathlib 已生成的 C 函数原文
    Example/coff.s 与 elf.s               从各自的目标文件恢复的指令
    Source/tests/translate/Shift.s          独立汇编入口、字典和两个整数回调
    Evidence/Windows/Translation.txt       目标文件偏移、指令字节和重定位说明
    Evidence/Windows/Shift.json            完整程序中的两个静态调用位置与目标地址

Example/Input.c 是 Mathlib.Algebra.Group.Translate 中的
lp_mathlib_translate___redArg，对应第 167 阶段的零基编号 3290。
专用编译器能处理经检查的闭包调用子集。Full 下的整个 Program.c 仍由 Clang 编译。
不要把整个文件交给只读单个函数的 lean-c-apply。

Object 直接链接 Translation.o。Listing 使用 GNU as 重新汇编 Translation.s 得到 Back.o。
这两个目标的节布局可以不同。运行时都由本项目的 x86-64 汇编实现。
专用的 --assemble 按原来的对象格式构造文件，可以逐字节复原相同对象。
与之独立，lean-fieldview 的 dump 和 build 命令能保留目标文件的完整字段。
套件中的查看器还支持节头表在 ELF 文件头之后的布局。

自己做一次转换，在 Windows 的 cmd 中执行。请先使用一个全新的输出目录。

    mkdir trace
    Windows\lean-c-apply.exe --coff Example\Input.c trace\T.o
    Windows\lean-c-apply.exe --recover trace\T.o trace\T.s
    Windows\lean-c-apply.exe --assemble trace\T.s trace\Back.o
    fc /b trace\T.o trace\Back.o
    Windows\lean-fieldview.exe list trace\T.o trace\Instructions.txt
    Windows\lean-fieldview.exe dump trace\T.o trace\T.field64
    Windows\lean-fieldview.exe build trace\T.field64 trace\Fields.o
    fc /b trace\T.o trace\Fields.o

在 Linux 上使用 Linux/lean-c-apply、--elf、Linux/lean-fieldview 和 cmp。
两个系统上的编译器都可以生成两种格式。执行时请选用本机 ABI。

复现两个可执行文件

    python -B Rebuild.py NewBuild

需要 Python 3.10 或更高版本、GNU as、GNU ld 和对应系统的工具链。
Windows 使用 x86-64 MinGW-w64。Linux 使用 GNU binutils。可选 --prefix。
脚本读取随包的 Mathlib C 函数、汇编入口、运行时及工具，创建新目录。
它会重新生成两种目标格式和汇编文本，重新组装、链接、执行并比较发布摘要。
不同版本的工具链可能产生不同的段布局，即使结果相同也会报告二进制差异。

核验范围

Lean 使用 translate_apply 与 pow_two 证明任意整数上的等式。
extern 固定本次 Mathlib 构建中的原生符号。ABI、原生代码和程序输出另行核验。
独立程序只构造该函数读取的减法槽，不把这个精简对象交给其他群运算。
每次运行一组数据，都会检查减法和平方各调用一次，三次分配都有对应释放。
完整编译器、标准运行时和完整 Mathlib 静态库放在 169 的大包中。

Evidence/Trials.json 按测试序号记录退出码、行数和输出 SHA-256。
14 组测试得到 528 行，包括 196 对边界组合、324 对伪随机输入和另外 8 行。
Windows 和 Linux 独立版的两种路径，以及两份完整程序，逐行一致。
标准命令脚本执行便于复查的子集。Rebuild.py 会重跑本机两条独立路径的全部测试。

源代码和许可

https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly
请保留 LICENSE 和 LICENSES。源码中的 tests/translate 目录含自动复验程序。
使用本包无需联网。
