# 用汇编驱动 Windows 上的 Lean 原生编译

`LeanAsmBuild.exe` 接收一个可信的 Lean 文件，可以在本地生成 C、Intel 语法汇编、AMD64 COFF、反汇编清单和 EXE。驱动程序用 [GNU 汇编](builder.s)编写。它运行[重新汇编的 Lean 编译器](RUNTIME.md)、Clang、LLVM 集成汇编器和 LLD。程序链接时使用由汇编重建的模块库、C++ 内核和运行时，以及所需的第三方库。

## 开始使用

在现代 Windows x64 上将 `Lean-Builder` 和 `Lean-4.39` 解压到同一父目录，保留短路径。已在 Windows 11 x64 测试。Windows 7 的[便携包](README.md#先运行便携包)单独提供。

1. 打开 `Lean-Builder`。双击 [Builder-Test.cmd](Builder-Test.cmd) 做离线自测。
2. 将单个 `.lean` 文件拖到 [Build-File.cmd](Build-File.cmd)。按 `1` 从 C 生成汇编，按 `3` 从 C 先生成目标文件再还原汇编。两条路线都写出目标文件和清单。如果有 `main`，分别按 `2` 或 `4` 继续链接。
3. 在新建的 `Build-数字-数字` 目录里查看各阶段文件。需要运行时自行启动 `Program.exe`。
4. 手里已有同工具链生成的可信 `.o` 或 `.obj` 时，拖到 [Recover-Object.cmd](Recover-Object.cmd)。打开新建的 `Recovered-数字-数字`，查看 `Program.s` 和核对用的 `Program.o`。

命令行用法如下。请在 `Lean-Builder` 目录内运行，每次指定一个新目录。

```bat
LeanAsmBuild.exe examples\Probe.lean Demo
Demo\Program.exe 65 97
LeanAsmBuild.exe --via-object examples\Probe.lean Via
Via\Program.exe 65 97
LeanAsmBuild.exe --via-object-only examples\Identity.lean TheoryVia
LeanAsmBuild.exe --roundtrip Via\Direct.obj Round
LeanAsmBuild.exe --object-only examples\Identity.lean Theory
lean-v5-check.exe Theory\Program.olean --all
LeanAsmBuild.exe --from-c Demo\Program.c FromC
LeanAsmBuild.exe --assemble Demo\Program.s FromAsm
LeanAsmBuild.exe --disassemble Demo\Program.o Inspect
LeanAsmBuild.exe --recover Demo\Direct.obj Restored
LeanAsmBuild.exe --assemble Restored\Program.s Relinked
LeanAsmBuild.exe --compare Demo\Program.o FromAsm\Program.o
```

源文件复制为 `Program.lean`，从而固定模块名。支持随包提供的 Lean 和 Mathlib 导入。脚本不解析用户项目的 Lake 配置，不会在源目录调用编译器。使用命令行时，输出目录由调用者指定。只处理可信代码，Lean 在编译期间可以执行命令。运行环境单独设置了工具、系统目录和临时路径，仍使用当前用户的系统权限。

## 从 C 先生成目标文件

```text
Program.lean → Program.c → Direct.obj → Program.s → Program.o → Program.exe
                              └────── 逐字节核对 ────────┘
```

`--via-object` 在新目录里把 Lean 编译成 C，让 Clang 用 `-c` 生成 `Direct.obj`。[手写 COFF 读取器](lean-object.s)恢复节、符号、指令和重定位。[手写汇编器](lean-assemble.s)独立计算指令与节布局，写出 `Program.o`。驱动在内存中核对两个文件，只忽略 COFF 时间戳。随后用 `llvm-objdump` 输出阅读清单，让 Clang 驱动 LLD 从新的 `Program.o` 链接程序。`--via-object-only` 到清单为止，适用于无 `main` 的模块。

已有 `.o` 时，`--roundtrip` 只需同目录的 `LeanAsmBuild.exe`、`lean-object.exe` 和 `lean-assemble.exe`。输出为输入副本 `Direct.obj`、`Program.s` 和 `Program.o`，无需 Lean 或 LLVM。它只负责恢复、重组和比较，不链接、不运行。`--recover` 保留 LLVM 的对照路径。手写读写器遇到不支持的指令或布局时返回失败，并停止后续步骤。支持范围见[便携汇编器](../tools/RECOVERY.md#windows-便携汇编器)。

## 哪些结果能互相比较

| 步骤 | 输出 | 如何使用 |
| --- | --- | --- |
| Lean 检查与生成代码 | `Program.olean`、`Program.ilean`、`Program.c` | 前两个保留模块和交互信息。定理的证明体在生成 C 时通常会被擦除。 |
| Clang 生成汇编 | `Program.s` | 保留汇编器所需的节、符号、对齐和重定位指令。可单独用 `--assemble` 重新组装并链接。 |
| 组装与直接编译对照 | `Program.o`、`Direct.obj` | 前者从汇编组装，后者从同一份 C 直接编译。两边使用相同目标和优化选项。比较只忽略 COFF 文件头偏移 4 到 7 的时间戳，不改写输入。 |
| 反汇编 | `Program.disasm.txt` | 使用 `llvm-objdump -dr`，便于对照机器指令和重定位。缺少重新组装所需的完整节说明。 |
| 从 COFF 还原汇编 | `Direct.obj`、`Program.s`、`Program.o` 和阅读清单 | `--recover` 复制输入，生成可组装的汇编，调用汇编器重建目标并核对字节。成功时显示 `MATCH`。 |
| 链接 | `Program.exe` | 链接使用 `Program.o` 和静态库。仅构建时不会自动运行程序。 |

历史上的 [UInt64 编译器](../lean4/UINT64-COMPILER.md)可以直接编码它支持的指令并写出目标文件。它知道自身的编码和布局，因此还能从这类目标还原可重新组装的汇编。此处使用 Lean 的 C 后端和通用 C 工具链。输入只有本项目的 COFF 文件时，可用 `--recover`。保留从 C 生成的 `Program.s` 有助于比较两种写法。

## 从目标文件还原

[手写驱动](recover.inc)调用随包的 LLVM 23 解码 x86-64 指令。[COFF 读取器](recover-coff.inc)检查文件布局、节、符号和重定位，[代码生成器](recover-code.inc)给跳转目标建立局部标签并生成 Intel 语法汇编。单文件操作无需 Python、Lean 源码或 C 源码。输出的 `Direct.obj` 是输入副本。数据节可以包含字节字面量，代码节使用指令和对齐伪指令。

只接受本项目工具链产生的、保留符号表和重定位的可信 AMD64 COFF 模块。遇到不支持的布局、指令或重定位时，应检查返回码及 `MATCH`，丢弃失败输出。不要输入 EXE、DLL、ELF 或来历不明的文件。库模块没有 `main` 时，完成 `--recover` 即可。`--assemble` 还会尝试链接，需要程序入口和相应依赖。

[批量脚本](recover_modules.py)负责拆分模块、调度进程并打包文件，实际恢复由每次启动的 `LeanAsmBuild.exe` 完成。[全量复核步骤](../tools/RECOVERY.md#用-windows-汇编驱动批量恢复)说明怎样从空缓存重建静态库并核对最终程序。

## 从工作副本构建

需要本机 GNU `as`、`ld`、Python、Clang 23.1.7 的 MSYS2 clang64 目录副本、同版 Lean 头文件、静态库和完整的[离线包](RUNTIME.md)。命令示范在仓库根目录运行。`--checker` 取自 `python -B windows/build.py --tests` 的输出，同目录还要有该次构建的 `lean-object.exe` 和 `lean-assemble.exe`。整合打包时，驱动和便携包内的两个转换程序须分别匹配。按本机情况调整输入路径，避免在原安装目录编译。

```powershell
python -B windows/builder.py --out build/drop/Lean-Builder --kit build/drop/Lean-4.39 --native build/native-win --support build/Support --toolchain ../copy/tc --llvm ../copy/clang64 --checker build/windows/bin/lean-v5-check.exe
python -B windows/builder.py --verify build/drop/Lean-Builder
python -B tests/export/builder_check.py build/drop/Lean-Builder --out build/probe-check
python -B tests/export/builder_check.py build/drop/Lean-Builder --everything --out build/everything-check
python -B windows/builder.py --pack build/drop/Lean-Builder --archive build/Lean-Builder-Windows-x64.zip
```

此例的 `--support` 指向 [`lean-pack --images`](../tools/PACK.md#从运行时汇编直接建库) 生成的 Windows 目录。打包器核对三份归档的索引、独立对象和许可，并与离线工具链的清单比对。若使用原有的 C++ 和 CaDiCaL 构建目录，可改用 `--runtime build/runtime-win --solver build/solver-win`。不含独立求解器的早期 SDK 只传 `--runtime`。

[打包器](builder.py)通过 `lean.h` 和带入口的 C 文件使用的 `windows.h` 收集所需头文件。预置了当前 Lean 后端、目标和静态链接所需的 LLVM 文件。没有提供完整的通用 C/C++ 开发环境。打包时按 `BUILDER.json` 列出的文件写入 ZIP，再读回所有成员校验 SHA-256。额外的编译产物不会进入压缩包。

## 本机结果

[检查脚本](../tests/export/builder_check.py)分别运行 [Probe](../tests/export/Probe.lean) 和含完整 `import Mathlib` 的 [Everything](../tests/export/Everything.lean)。每组 59 次进程调用。直接编译 Lean、从 C 开始构建、重新组装编译器汇编、重组经 LLVM 还原的汇编以及 `--via-object` 五条路径在同组内生成的 EXE 逐字节一致。另在只有三个 EXE 且 PATH 为空的目录验证 `--roundtrip`，故意缺少写回器时必须失败。每条路径的 262 个输入都与离线包的参考程序输出一致。检查包括中文和带空格路径、拒绝覆盖已有目录、错误证明、损坏的 COFF、短文件、跨 64 KiB 分块的比较及时间戳变更。详见[大小与摘要](../tests/export/BUILDER.tsv)。更改编译器版本或链接选项时应重新比较。
