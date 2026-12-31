LeanAsm 162  |  构造对象和闭包  |  x86-64

Windows 快速开始

1. 将整个包解压到可写目录，保留子目录。
2. 双击 Win7-Test.cmd，检查 8 行 PASS 和程序退出状态。
   快速模式对 1,030 个函数生成两种目标格式，另跑全部 10,758 个
   分配函数和 298 条闭包路径的预链接测试。四份程序分别使用直接
   目标文件、GNU as 重组的汇编、Clang 和 GCC 编译的原始 C。
   运行 Win7-Test.cmd --batch --full 可遍历全部 22 批输入。
   --batch 只取消末尾暂停。输出保留在新建的 Check-* 文件夹中。
3. 在支持 DecompressionStream 的现代浏览器打开 Index.html。
   默认例子 4559 是 Mathlib 的 Spec.topMap。点选内存字段可查看写入
   这个位置的指令。目标平台可切换，C、.o、.s 均可保存到本地。
4. 老浏览器可直接使用 Pick.cmd。输入编号 0 到 10757，或回车试用
   4559。生成的 C、两套目标文件和汇编在 Function-* 文件夹。
   命令行示例为 Pick.cmd 468 --batch。

Windows 采用 6.1 版 PE 子系统和系统 DLL 导入静态检查。自测脚本
无需 Python、编译器、Lean 或网络。尚未在 Windows 7 上实测。
验证前请比对发布记录中的 ZIP SHA-256。包内清单用于发现文件变化。

Linux x86-64

从有执行权限的 Linux 文件系统解压，保留可执行位。运行 sh Linux.sh
会校验清单、在本地重建两个编译器、执行两组原生测试并检查 22 批
COFF 和 22 批 ELF。脚本使用 sh、mktemp、sha256sum、cmp 等工具。
跨平台检查只运行对应系统的二进制程序，另一套文件按字节比较。

Reproduce one result from a freshly extracted package

Windows/lean-c-make.exe --pick 463 C/C008.batch Before.c
Windows/lean-c-make.exe --coff Before.c First.o
Windows/lean-c-make.exe --recover First.o Recovered.s
Windows/lean-c-make.exe --assemble Recovered.s Second.o
fc.exe /b First.o Second.o

Linux uses ./Linux/lean-c-make with the same switches. Use --elf to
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

The encoder assumes the non-mimalloc Lean 4.39 x86-64 layout in this
project. A regular constructor has an eight-byte size prefix and a
heartbeat. A closure has a code pointer, total arity, fixed-argument
count and its captures. The callback needs a matching ABI and arity.
Link to the intended runtime and supply all referenced definitions.
No function here executes a proof or installs a toolchain.

The supplied tests use controlled allocation and synthetic, distinct
values. Each allocator probe verifies 64,548 outcomes. Each Invoke
probe verifies 1,192 calls through real code pointers, wrappers and
leaf functions. Tests against actual Lean DLLs run separately on the
development machine. The other 7,886 closures have allocation and
address checks only. Source contains assembly and test plans. Rebuilding
the fixtures also requires the repository's test inputs.
Upstream licensing notices and per-project licenses are in LICENSES.
