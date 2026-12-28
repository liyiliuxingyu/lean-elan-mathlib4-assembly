# 用汇编驱动 Windows 上的 Lean 原生编译

`LeanAsmBuild.exe` 接收一个可信的 Lean 文件，可以在本地生成 C、Intel 语法汇编、AMD64 COFF、反汇编清单和 EXE。驱动程序用 [GNU 汇编](builder.s)编写。它运行[重新汇编的 Lean 编译器](RUNTIME.md)、Clang、LLVM 集成汇编器和 LLD。程序链接时使用由汇编重建的模块库、C++ 内核和运行时，以及所需的第三方库。

## 开始使用

在现代 Windows x64 上将 `Lean-Builder` 和 `Lean-4.39` 解压到同一父目录，保留短路径。已在 Windows 11 x64 测试。Windows 7 的[便携包](README.md#先运行便携包)单独提供。

1. 打开 `Lean-Builder`。双击 [Builder-Test.cmd](Builder-Test.cmd) 做离线自测。
2. 将单个 `.lean` 文件拖到 [Build-File.cmd](Build-File.cmd)。按 `1` 从 C 生成汇编，按 `3` 从 C 先生成目标文件再还原汇编。两条路线都写出目标文件和清单。如果有 `main`，分别按 `2` 或 `4` 继续链接。
3. 在新建的 `Build-数字-数字` 目录里查看各阶段文件。需要运行时自行启动 `Program.exe`。
4. 手里已有同工具链生成的可信 `.o` 或 `.obj` 时，拖到 [Recover-Object.cmd](Recover-Object.cmd)。打开新建的 `Recovered-数字-数字`，查看 `Program.s` 和核对用的 `Program.o`。

## 与第 91 阶段并排使用

先完整解压第 91 阶段整合包。在其 `LeanAsm` 目录内解压 `Lean-Builder-92-Windows-x64.zip`，使新目录 `Lean-Builder-92` 与 `Lean-4.39` 和 `Lean-Builder` 同级。启动 `Lean-Builder-92\LeanAsmStudio.exe`。旧驱动、原有测试入口和校验清单保持原样，新目录使用自己的 `BUILDER.json`。

在源码仓库根目录，开发者可以用 Windows x64 上的 GNU as、ld 和 Python 3.11 以上版本运行[更新脚本](inspect_upgrade.py)。脚本先核对完整 ZIP 和原构建清单，再构建三份程序，生成独立 ZIP 并重读全部文件。输出 ZIP 和中间目录须为新路径。

```powershell
python -B windows/inspect_upgrade.py --base ..\Stage91\LeanAsm-Windows-Complete-x64.zip `
  --scratch ..\NewDriver --archive ..\Lean-Builder-92-Windows-x64.zip
```

如只需查看目标文件，使用 [LeanInspect 独立包](INSPECT.md) 即可。该包的 PE 静态检查和自测以 Windows 7 x64 为目标，完整 Studio 编译工具仍需要现代 Windows x64。

## 在窗口里编译

双击 `Lean-Builder\LeanAsmStudio.exe`，选“有 main 的程序”预览 `Probe.lean`。保留两个勾选，点“开始构建”。完成后点“汇编”查看可重新组装的 `Program.s`，点“反汇编”查看带重定位的指令清单。点“打开输出目录”可找到 `Program.exe`。可拖动边框放大预览，或最大化窗口。

[中文窗口](studio.s)和[构建调度](studio-build.inc)使用 Win64 汇编。[对话框](studio-dialog.inc)在工作线程调用同目录的 `LeanAsmBuild.exe`，主线程更新日志和输出目录。它不通过 shell 解释文件名，也不自动运行构建结果。Lean 可在编译期间执行代码，只应编译可信输入。

| 拖入或选择的一个文件 | 勾选第一项时 | 取消第一项时 |
| --- | --- | --- |
| `.lean` | Lean 生成 C，再从 COFF 还原汇编并重组 | Lean 生成 C，由 Clang 输出汇编并组装 |
| 本包生成的 `.c` | 从 Clang 编译的 COFF 还原汇编并重组 | 用 Clang 生成汇编并组装 |
| `.s` | 由手写的 `lean-assemble` 组装，适用于 `lean-object` 还原的格式 | 用 Clang 组装 Intel 语法汇编 |
| `.o`、`.obj` | 手写读取器还原汇编，重组并核对原始文件 | 固定路线，不能取消或链接 |

自己选文件时默认不链接。只有输入能提供 `main` 和所需依赖时才勾选“链接 Program.exe”。窗口也接受一个文件路径作为启动参数，预选后仍须由操作者点击构建。每次使用新的 `Build-…` 子目录。窗口内为[只读预览](studio-view.inc)，文件最多显示开头 1 MiB，日志最多显示最后 1 MiB。超过 90 分钟或捕获日志超过 4 MiB 会报告失败。请将包解压到可写的本地短路径，输入的绝对路径须短于 260 个 UTF-16 码元，生成的输出目录路径最多 236 个码元。

## 命令行

在 `Lean-Builder` 目录内运行，每次指定一个新目录。

```bat
LeanAsmBuild.exe examples\Probe.lean Demo
Demo\Program.exe 65 97
LeanAsmBuild.exe --via-object examples\Probe.lean Via
Via\Program.exe 65 97
LeanAsmBuild.exe --via-object-only examples\Identity.lean TheoryVia
LeanAsmBuild.exe --roundtrip Via\Direct.obj Round
LeanAsmBuild.exe --inspect Via\Direct.obj WithListing
LeanAsmBuild.exe --object-only examples\Identity.lean Theory
lean-v5-check.exe Theory\Program.olean --all
LeanAsmBuild.exe --from-c Demo\Program.c FromC
LeanAsmBuild.exe --from-c-only Theory\Program.c TheoryC
LeanAsmBuild.exe --from-c-via-object Demo\Program.c ViaC
LeanAsmBuild.exe --from-c-via-object-only Theory\Program.c TheoryViaC
LeanAsmBuild.exe --assemble-native Via\Program.s FromNative
LeanAsmBuild.exe --assemble-native-only TheoryVia\Program.s TheoryNative
LeanAsmBuild.exe --assemble-only Theory\Program.s TheoryAsm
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

`--via-object` 在新目录里把 Lean 编译成 C，让 Clang 用 `-c` 生成 `Direct.obj`。[手写 COFF 读取器](lean-object.s)恢复节、符号、指令和重定位。[手写汇编器](lean-assemble.s)独立计算指令与节布局，写出 `Program.o`。驱动在内存中核对两个文件，只忽略 COFF 时间戳。本阶段构建的驱动随后用 `lean-object.exe --listing` 从 `Program.o` 生成阅读清单，再让 Clang 驱动 LLD 链接程序。`--via-object-only` 到清单为止，适用于无 `main` 的模块。

版本识别可用 `LeanAsmBuild.exe --help` 查找 `--inspect`。第 91 阶段整合包沿用原版驱动，用 `llvm-objdump` 输出清单。请将本阶段驱动和支持 `--listing` 的读取器配套构建。已有整合包的用户可用 [LeanInspect 独立包](INSPECT.md) 查看之前生成的文件。

已有 `.o` 时，`--roundtrip` 只需同目录的 `LeanAsmBuild.exe`、`lean-object.exe` 和 `lean-assemble.exe`。输出为输入副本 `Direct.obj`、`Program.s` 和 `Program.o`，无需 Lean 或 LLVM。它只负责恢复、重组和比较。`--inspect` 追加 [Program.disasm.txt](listing.inc)，显示文件偏移、节内偏移、机器字节和符号重定位。两条路线都不会链接或运行输入。`--recover` 保留 LLVM 的对照路径。手写读写器遇到不支持的指令或布局时返回失败，并停止后续步骤。支持范围见[便携汇编器](../tools/RECOVERY.md#windows-便携汇编器)。

## 直接输入 C 或汇编

`--from-c-via-object` 与 `--from-c-via-object-only` 从本工具生成的 C 开始。两者都会恢复汇编并复核目标文件，后者省去链接。`--from-c-only` 使用 Clang 的 `-S` 路线，组装并核对后停止。`--assemble-only` 单独使用 Clang 组装并列出指令。

`--assemble-native-only` 只需要 `LeanAsmBuild.exe` 和 `lean-assemble.exe`，将还原的汇编写成 `Program.o`。`--assemble-native` 还会调用 LLVM 生成清单并链接。单独输入汇编没有对照目标，成功只显示 `OK`，需要与已有目标核对时运行 `--compare`。每项带 `-only` 的操作都不会生成 EXE。

## 哪些结果能互相比较

| 步骤 | 输出 | 如何使用 |
| --- | --- | --- |
| Lean 检查与生成代码 | `Program.olean`、`Program.ilean`、`Program.c` | 前两个保留模块和交互信息。定理的证明体在生成 C 时通常会被擦除。 |
| Clang 生成汇编 | `Program.s` | 保留汇编器所需的节、符号、对齐和重定位指令。可单独用 `--assemble` 重新组装并链接。 |
| 组装与直接编译对照 | `Program.o`、`Direct.obj` | 前者从汇编组装，后者从同一份 C 直接编译。两边使用相同目标和优化选项。比较只忽略 COFF 文件头偏移 4 到 7 的时间戳，不改写输入。 |
| 反汇编 | `Program.disasm.txt` | `--inspect`、`--via-object`、`--from-c-via-object` 及它们的仅生成目标文件模式使用手写清单。`--disassemble` 等其他路线保留 `llvm-objdump -dr`。重新组装请用 `Program.s`。 |
| 从 COFF 还原汇编 | `Direct.obj`、`Program.s`、`Program.o` 和阅读清单 | `--recover` 复制输入，生成可组装的汇编，调用汇编器重建目标并核对字节。成功时显示 `MATCH`。 |
| 链接 | `Program.exe` | 链接使用 `Program.o` 和静态库。仅构建时不会自动运行程序。 |

历史上的 [UInt64 编译器](../lean4/UINT64-COMPILER.md)可以直接编码它支持的指令并写出目标文件。它知道自身的编码和布局，因此还能从这类目标还原可重新组装的汇编。此处使用 Lean 的 C 后端和通用 C 工具链。输入只有本项目的 COFF 文件时，可用 `--recover`。保留从 C 生成的 `Program.s` 有助于比较两种写法。

## 从目标文件还原

`--recover` 的[手写驱动](recover.inc)调用随包的 LLVM 23 解码 x86-64 指令。[COFF 读取器](recover-coff.inc)检查文件布局、节、符号和重定位，[代码生成器](recover-code.inc)给跳转目标建立局部标签并生成 Intel 语法汇编。单文件操作无需 Python、Lean 源码或 C 源码。输出的 `Direct.obj` 是输入副本。数据节可以包含字节字面量，代码节使用指令和对齐伪指令。

只接受本项目工具链产生的、保留符号表和重定位的可信 AMD64 COFF 模块。遇到不支持的布局、指令或重定位时，应检查返回码及 `MATCH`，丢弃失败输出。不要输入 EXE、DLL、ELF 或来历不明的文件。库模块没有 `main` 时，完成 `--recover` 即可。`--assemble` 还会尝试链接，需要程序入口和相应依赖。

[批量脚本](recover_modules.py)负责拆分模块、调度进程并打包文件，实际恢复由每次启动的 `LeanAsmBuild.exe` 完成。[全量复核步骤](../tools/RECOVERY.md#用-windows-汇编驱动批量恢复)说明怎样从空缓存重建静态库并核对最终程序。

## 从工作副本构建

需要本机 GNU `as`、`ld`、`windres` 及其 C 预处理器、Python、Clang 23.1.7 的 MSYS2 clang64 目录副本、同版 Lean 头文件、静态库和完整的[离线包](RUNTIME.md)。命令示范在仓库根目录运行。`--checker` 取自 `python -B windows/build.py --tests` 的输出，同目录还要有该次构建的 `lean-object.exe` 和 `lean-assemble.exe`。整合打包时，驱动和便携包内的两个转换程序须分别匹配。按本机情况调整输入路径，避免在原安装目录编译。

```powershell
python -B windows/builder.py --out build/drop/Lean-Builder --kit build/drop/Lean-4.39 --native build/native-win --support build/Support --toolchain ../copy/tc --llvm ../copy/clang64 --checker build/windows/bin/lean-v5-check.exe
python -B windows/builder.py --verify build/drop/Lean-Builder
python -B tests/export/studio_check.py --bin build/windows/bin --release build/drop/Lean-Builder
python -B tests/export/builder_check.py build/drop/Lean-Builder --out build/probe-check
python -B tests/export/builder_check.py build/drop/Lean-Builder --everything --out build/everything-check
python -B windows/builder.py --pack build/drop/Lean-Builder --archive build/Lean-Builder-Windows-x64.zip
```

此例的 `--support` 指向 [`lean-pack --images`](../tools/PACK.md#从运行时汇编直接建库) 生成的 Windows 目录。打包器核对三份归档的索引、独立对象和许可，并与离线工具链的清单比对。若使用原有的 C++ 和 CaDiCaL 构建目录，可改用 `--runtime build/runtime-win --solver build/solver-win`。不含独立求解器的早期 SDK 只传 `--runtime`。

[打包器](builder.py)通过 `lean.h` 和带入口的 C 文件使用的 `windows.h` 收集所需头文件。预置了当前 Lean 后端、目标和静态链接所需的 LLVM 文件。没有提供完整的通用 C/C++ 开发环境。打包时按 `BUILDER.json` 列出的文件写入 ZIP，再读回所有成员校验 SHA-256。额外的编译产物不会进入压缩包。

[窗口测试](../tests/export/studio_check.py)使用带测试选项的临时程序，按进程 ID 查找隐藏的对话框，触发示例、选项、构建、日志和预览控件。指定 `--release` 时还要逐字节比较两份正式程序。发布窗口的 `--smoke 新目录` 固定编译 `Identity.lean`，依次读取 C、汇编、反汇编并检查预览控件。自测可在不打开可见窗口的情况下运行。

## 本机结果

[检查脚本](../tests/export/builder_check.py)分别运行 [Probe](../tests/export/Probe.lean) 和含完整 `import Mathlib` 的 [Everything](../tests/export/Everything.lean)。每组 77 次进程调用。七条路线在同组内生成的 EXE 逐字节一致。其中两条从 Lean 开始，两条从 C 开始，另三条分别用 Clang 组装编译器汇编、用 Clang 组装恢复出的汇编和用手写汇编器组装恢复出的汇编。另在只有三个 EXE 且 PATH 为空的目录验证 `--roundtrip`，故意缺少写回器时必须失败。每条路径的 262 个输入都与离线包的参考程序输出一致。检查包括中文和带空格路径、拒绝覆盖已有目录、错误证明、损坏的 COFF、短文件、跨 64 KiB 分块的比较及时间戳变更。详见[大小与摘要](../tests/export/BUILDER.tsv)。更改编译器版本或链接选项时应重新比较。
