# 从模块库导出整份汇编并重建

两个宿主程序都能处理 Windows AMD64 COFF 和 Linux x86-64 ELF。目标格式由 NATIVE.json 指定。手写汇编完成文件读取、解码、重新编码、符号提取、GNU 索引构建和摘要核对。这里只处理本项目导出的固定格式与可信输入。小包、Windows 完整重建包和 Linux 全库包的摘要见[第 142 阶段实测](../tests/export/FIXED-STATS.json)。仓库只提交源码、测试、命令脚本、说明和核对数据。压缩包另外保留在构建机。

## 先试 14 个模块

在 LeanAsm-Fixed 中，Windows 使用 [Win7-Test.cmd](../tests/export/Fixed-Test.cmd)，Linux 使用 [sh Linux.sh](../tests/export/fixed.sh)。用本地可写的短路径解压。运行过程中需要三个步骤。

1. 重建建库器。在 Windows 用四份汇编生成两平台的建库器，Linux 用两份汇编生成本机版本。使用项目的[汇编器和链接器](../linux/ELF-LINK.md)，结果与引导程序作二进制比较。
2. 分别从 Sample/Windows 和 Sample/Linux 重建模块库及程序入口。再从新文件导出源码，逐一比较 14 份 .s、14 份许可文件和 3 份清单。测试拒绝覆盖已有目录，拒绝把生成的目标目录误当作汇编源。
3. 查看新生成的 Test-* 目录里的 Report.txt。[样本选取器](../tests/export/fixed_sample.py)保留了 9 个库成员、5 个程序入口和原来的导入项，单独重建小库索引。要链接完整程序，仍需其余模块。

在 Windows 小包里手动操作如下。目标目录必须是新路径。换到 Linux 时改用 Linux/lean-fixed 并用斜杠分隔目录。

```bat
Windows\lean-fixed.exe --check Sample\Windows
Windows\lean-fixed.exe Sample\Windows WinNative
Windows\lean-fixed.exe --export WinNative WinImages
Windows\lean-fixed.exe --check WinImages
fc.exe /b Sample\Windows\ASSEMBLY.json WinImages\ASSEMBLY.json
Windows\lean-fixed.exe Sample\Linux ElfNative
Windows\lean-fixed.exe --export ElfNative ElfImages
Windows\lean-fixed.exe --check ElfImages
```

Windows 小包的 6 个 PE 经过 [Windows 7 x64 静态检查](../windows/audit.py)。Windows 11 x64 本机运行通过，Windows 7 x64 真机运行仍然空缺。下文的 Windows 完整重建驱动按子系统 6.2 构建，完整重建请使用现代 Windows x64。

## 两种 .s 有什么区别

[Lean 的编译流程](https://lean-lang.org/doc/reference/latest/Elaboration-and-Compilation/)可以输出 C，再由 Clang 直接生成 .o 或先生成 .s。Lean 4 的不少部分由 Lean 自身实现，也有 [C++ 内核](https://github.com/leanprover/lean4/blob/master/src/kernel/type_checker.cpp)和运行时。C 是这里的中间产物。Windows 的 .o 是 COFF 可重定位目标，Linux 的 .o 是 ELF 可重定位目标。普通反汇编列表缺少重新构造完整对象所需的一些信息。

用重建的 Lean 编译 Mathlib.Data.Bool.Basic。两平台共用同一份 C，Bool.xor3 的函数体从 C 第 76 行开始。以下三条路径对每个平台分别得到了逐字节相同的 .o。

| 路径 | Windows | Linux |
| --- | ---: | ---: |
| C 直接生成目标文件 | 7,521 字节 | 8,072 字节 |
| C 输出 Intel 汇编再组装，所用 .s | 19,737 字节 | 18,972 字节 |
| 从 .o 导出固定布局汇编再组装，所用 .s | 25,704 字节 | 27,149 字节 |
| Bool.xor3 在 .o 内的起点 | 0x65f | 0xd0 |
| 函数长度和指令行数 | 36 字节，16 行 | 36 字节，16 行 |

从 LeanAsm-Xor3 包中打开 Index.html，在两个平台和八种输入之间切换。[生成脚本](../tests/export/fixed_trace.py)从对象偏移取出每条指令的原始字节，按分支位移追踪访问次序，只解释这个函数用到的指令。网页展示预先计算的寄存器变化。实际的[调用测试](../tests/export/fixed_xor.s)把核过摘要的独立、无重定位代码节放入一个测试程序，逐一调用全部八组参数。Windows 本机和 QEMU 中的 Linux 都返回 0x96。页面中的寄存器变化是按指令语义推算的，实测比较的是返回值。对照包里的源、目标、汇编及清单可分开检查。

```sh
python3 -B tests/export/fixed_trace.py LeanAsm-Xor3 Recreated.html
```

第 133 阶段核对了原有的[还原汇编](FUNCTIONS.md)，第 142 阶段采用[固定布局格式](RECOVERY.md)。编译器汇编保留标签、节属性和汇编器伪指令。固定布局格式记录对象中的位置、指令编码选择、重定位注释和代码以外的数据。不能据此倒推出原始的宏或注释。两条路径都要以产出的完整目标文件为准，证明的比较另见[同一命题的两种证明](../tests/v5/PROPEXT.md)。

## 固定输入和输出

- Native 包含 libLeanAsm.a、5 个 programs 下的 .o、MODULES.tsv、NATIVE.json 和 LICENSES 下的文件。工作流程沿用[原来的建库器](PACK.md)的归档布局。新格式以 src/Mathlib.Data.Bool.Basic.s 表示一个模块，文件名保留点。旧版建库器仍读取原先按目录分开的输入。
- [导出器](../lean4/pack-fixed.inc)依序读取 GNU 归档的成员头与正文。检查模块表、程序入口、归档和各个对象的 SHA-256。逐个调用解码器和回编器，核对回编长度和摘要后才写出 .s。ASSEMBLY.json 最后写出。其格式标记为 LeanAsm.image64.v1，记录 NATIVE.json 及每份 .s 和许可文件的摘要。
- 导出能检查索引边界、符号数量上限、成员顺序和对象，原输入的索引内容还需要第二步验证。使用 `--check` 或直接建库时，[组装循环](../lean4/pack-modules.inc)重新解析每个对象的符号，核对模块初始化符号，按定义和成员顺序生成索引，再比较整个静态库。程序入口单独输出。验收通过后才会为重建产物创建目录。
- 格式有固定上限，单份汇编 32 MiB、单个对象 16 MiB、模块表 8 MiB、源清单 4 MiB、元数据 64 KiB、存档主体 1.5 GiB、索引预留 64 MiB。支持常规 GNU 归档的本项目命名和成员格式，其他任意 .a、.lib 与动态库不在范围内。
- 先从可信位置核实整个输入包。清单不是签名。写出时如遇断电、磁盘容量不足或输入错误，可能留下不完整的目录。保留原件，排除问题后改用新目录。不要把未完成导出的目录用于后续链接。

## 全量实测

固定 Lean 4.39.0-nightly-2026-12-19，提交 d633083e56e123dccdbeb6ca4e392fa47ad54e5a。Windows 本机和离线 Linux x86-64 虚拟机分别从 Native 导出两种目标的汇编，两端生成的源清单相同。再从这些文本重建，两个目标各 22 份 Native 文件都通过了逐字节比较。另用上一阶段的独立程序逐文件导出和重组，每份文本均与整库路径一致。

| 目标 | 汇编文件 | 代码节 | 指令行 | 重定位注释 | 库索引项 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows 模块 | 12,120 | 625,062 | 83,246,062 | 14,493,634 | 549,439 |
| Linux 模块 | 12,120 | 625,062 | 83,982,823 | 14,652,635 | 540,792 |
| Windows 运行支持 | 174 | 6,446 | 532,726 | 54,565 | 单独验收 |
| Linux 运行支持 | 172 | 4,529 | 481,342 | 49,153 | 单独验收 |
| Windows Elan 及依赖 | 785 | 2,603 | 1,548,522 | 115,199 | 单独验收 |

[独立检查](../tests/export/fixed_report.py)从 COFF 和 ELF 的节表计算可执行范围，逐段比较起点、终点、节号，另由[独立符号解析](check_exports.py)逐名核对索引偏移。合计 25,371 个文件的 1,263,702 个代码节中，未出现用 .hex 跳过指令解码的情况。169,791,475 行指令单独计数，不含 244,970 条 .nops 对齐指令和 Elan 支持库中 e660.s 的两条 .quad。该对象来自 MinGW libmingwex 的 log2l.o。模块在两个平台分别计数，不能视为两倍的独立 Lean 源文件。

Windows 完整重建包 LeanAsm-Fixed-Build 有 13,153 份 .s。运行 Build.cmd，先从三个起始程序重建两轮 42 个对象与 7 个工具，再由第二轮工具生成 Lean、Lake、Elan 等程序。32 份启动及链接输入也从文本恢复。建库器在驱动内沿用 lean-pack.exe 这一文件名，内容与本阶段的 lean-fixed.exe 一致。两轮独立构建的成品通过逐文件比较，另与 LLVM 交叉链接的 9 个 Windows 程序逐项核对。Elan 4.2.4 通过 28 项隔离的命令行测试。构建会编译两份证明不同的 Lean 模块，并拒绝一份错误证明。

Linux 全库包 LeanAsm-Fixed-Linux 提供 [Full.cmd](../tests/export/Fixed-Full.cmd) 和 [Full.sh](../tests/export/fixed-full.sh)。解压后另留至少 10 GB，运行入口会重新建立模块库、运行时并导回汇编。完整链接另按 [Linux 链接步骤](ASSEMBLY.md#linux-x86-64)准备 Alpine 文件、LLVM 和示例输入。七个重新链接的 ELF 均与参考摘要匹配。新 Lean 和 Lake 在 QEMU 内运行，正确样例生成与 Windows 相同的 C 和公开 .olean，错误证明被拒绝。两端的 Everything 各通过 264 个输入及非法参数检查。

## 从源码复验

开发机需具备相应平台的 GNU 汇编器、链接器和 Python。缺少第 141 阶段引导工具时省略 `--tools` 仍可做 Windows GNU 对照构建。Linux 的 `test-fixed` 是独立目标。小型夹具由 Python 独立生成目标和预期索引。两端分别验证两种目标格式，每种检查两个精确样例、25 组错误输入、10 个畸形归档与互换索引偏移，另测已有目录保护、运行支持和 Elan 格式。

```powershell
python -B windows/build_fixed.py --out out-fixed --tools LeanAsm-ELF-Build/Windows
python -B tests/export/fixed_check.py out-fixed/lean-fixed.exe
```

```sh
make -C linux -j2 test-fixed
build/lean4/lean-fixed --export Native Images
build/lean4/lean-fixed --check Images
build/lean4/lean-fixed Images Again
python3 -B tests/export/fixed_report.py linux Images Again Report.json
```

替换 Native 为完整的固定输入。使用 Windows 格式时将最后一行的 linux 换成 windows。完整的验证数据依赖对应版本的模块和运行时，可以按[导出步骤](README.md)生成。生成小包时，先对两个目标各运行一次下面的样本选取和导出命令，分别生成 Samples/Windows 和 Samples/Linux。

```sh
mkdir Samples
python3 -B tests/export/fixed_sample.py Native-Linux SampleNative-Linux
build/lean4/lean-fixed --export SampleNative-Linux Samples/Linux
python3 -B tests/export/fixed_sample.py Native-Windows SampleNative-Windows
build/lean4/lean-fixed --export SampleNative-Windows Samples/Windows
python3 -B tools/fixed_package.py --seeds LeanAsm-ELF-Build --windows out-fixed --linux build/lean4 --samples Samples --out LeanAsm-Fixed.zip
```

给打包命令加 `--modules Images-Linux --runtime Linux-Runtime-Images` 并更换输出名可生成 Linux 全库包。Windows 的[完整包生成器](../windows/bootstrap_fixed.py)读取[已有三程序引导套件](../windows/BOOTSTRAP.md)、本阶段导出的 Windows 模块和固定的工具。使用与现有版本相同的 GNU 工具生成两个驱动，对新输入和原有依赖分别验证。示例命令如下。

```powershell
python -B windows/bootstrap_fixed.py --old LeanAsm-Bootstrap --images Images-Windows --fixed out-fixed --out LeanAsm-Fixed-Build
.\LeanAsm-Fixed-Build\Build.cmd --batch
```

完整重建复现了固定版本的工具链行为。上游程序逻辑仍来自 Lean、C、C++、Rust 等源码，手写的独立 Lean 编译器和证明内核仍有未支持项。
