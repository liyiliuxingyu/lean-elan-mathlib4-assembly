LeanAsm 163  |  整数拆箱、调用与装箱  |  x86-64

Windows 快速开始

1. 将整个包解压到可写目录，保留子目录。
2. 双击 Win7-Test.cmd，检查 8 行 PASS 和程序退出状态。
   快速模式编译 1,442 个函数，生成两种目标格式，并执行 4 条通向
   Lean 构造器的调用路径。每个版本各检查 4,096 次返回对象和引用计数。
   测试用的四份程序依次来自直接目标文件、GNU as 重组的汇编、Clang
   和 GCC 编译的原始 C。分配和释放由测试程序控制。
   运行 Win7-Test.cmd --batch --full 可遍历全部 112 批输入。
   --batch 只取消末尾暂停。输出保留在新建的 Check-* 文件夹中。
3. 在支持 DecompressionStream 的现代浏览器打开 Index.html。
   默认编号 56453 来自 Mathlib 的 LibraryRewrite。点击各步骤查看
   读取整数、释放、调用和结果装箱对应的指令。切换平台可下载各自的
   C、.o 和 .s 文件。编号 35636 可跳转到包内的构造器页。
4. 老浏览器可直接使用 Pick.cmd。输入编号 0 到 57249，或回车试用
   56453。生成的 C、两套目标文件和汇编在 Function-* 文件夹。
   命令行示例为 Pick.cmd 35636 --batch。

Windows 采用 6.1 版 PE 子系统和系统 DLL 导入静态检查。自测脚本
无需 Python、编译器、Lean 或网络。尚未在 Windows 7 上实测。
验证前请比对发布记录中的 ZIP SHA-256。包内清单用于发现文件变化。

Linux x86-64

从有执行权限的 Linux 文件系统解压，保留可执行位。运行 sh Linux.sh
会校验清单、在本地重建两个编译器、执行两组原生测试并检查 112 批
COFF 和 112 批 ELF。脚本使用 sh、mktemp、sha256sum、cmp 等工具。
跨平台检查只运行对应系统的二进制程序，另一套文件按字节比较。

Reproduce one result from a freshly extracted package

Windows/lean-c-mix.exe --pick 133 C/C110.batch Before.c
Windows/lean-c-mix.exe --coff Before.c First.o
Windows/lean-c-mix.exe --recover First.o Recovered.s
Windows/lean-c-mix.exe --assemble Recovered.s Second.o
fc.exe /b First.o Second.o

Linux uses ./Linux/lean-c-mix with the same switches. Use --elf to
target System V x86-64. Each output path must be new. Other switches
are --asm-coff, --asm-elf, --batch-coff, --batch-elf, --batch-recover,
--batch-assemble, --batch-asm-coff and --batch-asm-elf. A batch holds
up to 512 entries. Each begins with a little-endian uint32 length
followed by that many bytes. Library.tsv is zero-based.
Use only trusted Lean-generated input. This is a restricted translator.
The object reader accepts this encoder's canonical files. Recovered
assembly preserves reference symbols and offsets. It does not recover
Lean proof terms or source comments.

Runtime and test scope

For x86-64 Lean 4.39, inputs must follow the Lean ABI and ownership
conventions in the original modules. External calls use their original
names and require matching definitions. The compiler accepts a limited
grammar with one call, integer or object parameters, selected unboxing
operations, reference drops and small tagged results.

The packaged probes call four entry points and follow their original
callees to two constructors. A controlled allocator keeps the test
independent of the Lean installation. The other functions are available
to compile, inspect and reassemble. Separate development tests exercise
all 57,250 functions with instrumented targets and synthetic arguments.
These tests verify argument transfer and postconditions. They cannot
certify the behavior of the external targets.
Upstream licensing notices and per-project licenses are in LICENSES.
