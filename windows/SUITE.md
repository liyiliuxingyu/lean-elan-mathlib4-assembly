# 在 Windows 运行汇编套件

请将一个 ZIP 完整解压到可写的短路径，进入其中的 `LeanAsm`。不要把两个包解到同一个目录。运行时不需要安装 Python、Elan、Lean 或编译器。仅编译和加载可信文件，Lean 在编译期间可以执行代码。

| 包 | 运行环境 | 先运行 | 查看结果 |
| --- | --- | --- | --- |
| LeanAsm-Win7-x64.zip | 64 位 Windows，附 Windows 7 静态检查和自测 | [Win7-Test.cmd](suite/Win7-Test.cmd) | `Check-数字-数字\Report.txt`，共八组 |
| LeanAsm-Windows-Complete-x64.zip | 现代 Windows x64，建议预留 30 GB | [Test-All.cmd](suite/Test-All.cmd) | `Full-数字-数字\Report.txt` 和便携部分日志，共十七组 |

便携包共 435 个文件。44 个 PE 文件按项目维护的[系统 API 清单](audit.py)做了静态检查。请在 Windows 7 x64 上运行自测并保留系统版本和日志。现代 Windows 上的运行结果只代表该测试环境。完整包中的 Lean 4.39、编译器依赖和重建过程未列入 Windows 7 兼容范围。

## 先看复合条件的编译

进入 `LeanAsm-Window` 后打开 `Index.html`，点“跨过零”，逐步查看条件跳转。网页模拟包内实际的 `Windows/Window.s`，只需支持 BigInt 的现代浏览器。运行 [Test-Window.cmd](../tests/uint64/window/Test-Window.cmd) 才会执行新编译的程序。第八组便携测试会自动运行这 32 组输入。

现代 Windows 完整版还会运行 [Test-Window-Full.cmd](../tests/uint64/window/Test-Window-Full.cmd)。先从 Lean 生成 C 和 COFF，再直接编译这份 C。脚本比较同一工具链下的目标文件与 EXE，各运行 32 组输入。Linux 实验使用独立的 [ELF64 脚本](../tests/uint64/window/Test-Window.sh)。参阅[实验说明](../tests/uint64/window/README.txt)。

## 看一条指令如何影响结果

在完整包运行 [Compare-Routes.cmd](suite/Compare-Routes.cmd)。从同一个函数开始，第二条路线多了一个用于解析输入的 [main](suite/WithMain.lean)。结果目录每次新建。测试脚本也接受 `--batch`，成功退出码为 0。

1. [直接编译](suite/Test-UInt64.cmd)把 `Compare\Mix.lean` 编译成 `Original.o`，导出 `Original.s` 并重组。再把乘数从 3 改为 5，与 `Mix5.lean` 的编译结果比较。输出保存在 `UInt64-数字-数字`。
2. [构建器](BUILDER.md)先生成 `Program.c`。Clang 编译为 `Direct.obj`，手写工具输出 `Program.s`，再重组成 `Program.o` 并链接。输出保存在 `Routes-数字-数字\Via`。在 `FromC` 中只从 C 开始，核对生成的目标文件和程序。
3. 在 `Edit` 中使用 `Compare\Edited-C.s`。编译器在三处以 `lea` 实现乘 3，示例将比例因子从 2 改为 4，得到乘 5。对照 `Source5` 中用修改后的 Lean 源码生成的目标文件和 EXE。对输入 7 和 2，原版得到 22，修改后得到 32。

`Program.disasm.txt` 供阅读。要重组时用 `Program.s`。Windows 上 `.o` 和 `.obj` 都可以是 COFF，Linux 样例使用 ELF64。两条路线按各自的格式、符号和重定位逐字节核对。

## 同一份机器码能说明什么

完整包在经 C 的区间实验之前运行[证明擦除实验](proof-lab/README.txt)。可先打开 `Proof-Lab\查看证明和机器码.html`，逐条查看五条指令，再双击 `Proof-Lab\Test-Erasure.cmd` 从头编译。两个程序用不同的证明完成同一个定理，生成的 `.olean` 有差异，生成的 C 和原生代码却相同。第三个证明有误，编译在生成 C 前停止。

两个包的第五组都用同一个汇编检查器复验 [125 条定理](../tests/v5/EXAMPLES.md)。预期 103 条通过，22 条暂不支持，0 条拒绝。对每条结果做逐字节比对。多次调用脚本时，如果输出目录已存在，脚本会尝试使用新目录并保留旧记录。

## 看一个 Mathlib 模块

两个包均可运行 [Test-Mathlib.cmd](suite/Test-Mathlib.cmd)。它处理 [Mathlib.Data.UInt](../tests/export/MODULES.md) 的 Windows 和 Linux 文件，不执行模块代码。脚本先组装随包提供的汇编，再直接从目标文件恢复汇编和指令清单。脚本核对两次组装的结果、汇编文本与清单，保留全部输出。

完整包的内核测试只跑正反样例。要检查更大范围，请看 [内核复核](Replay-Guide.txt) 和包内的 `Kernel-Replay\README.txt`。手写汇编检查器有独立的[能力边界](../tests/v5/SCOPED.md)。目标文件重组成功只证明可执行部分的字节相符。

## 从各阶段的归档重新打包

[打包程序](suite.py)使用已有的离线组件。源码仓库不内嵌数 GB 的上游工具链或模块归档。复现本阶段需要 Python 3.12、下表列出的固定输入和两个参考汇编文件。输入 ZIP 的 SHA-256 在程序内固定。每个阶段的 ZIP 存放在 `outputs\Stage编号\`。

| 阶段 | 文件 | 用途 |
| --- | --- | --- |
| 111 | LeanAsm-Windows-x64.zip、LeanAsm-Window.zip | 便携工具和[区间实验](../lean4/UINT64-COMPILER.md#重建区间实验包) |
| 110 | LeanAsm-Examples-125.zip | [重新编译样例](../tests/v5/EXAMPLES.md)，使用第 110 阶段的两个平台工具包 |
| 107 | LeanAsm-Proof-Lab.zip | 完整包的证明擦除实验 |
| 104 | LeanModule-Windows-x64.zip | 模块提取器 |
| 102 | LeanELF-Windows-x64.zip、LeanAsm-Modules-Windows-x64.zip、LeanAsm-Modules-Linux-x64.zip | ELF 工具及两个平台的样例与许可 |
| 92 | LeanInspect-Windows-x64.zip | COFF 查看器 |
| 91、92 | LeanAsm-Windows-Complete-x64.zip、Lean-Builder-92-Windows-x64.zip | 完整版另需的旧套件及构建器 |

在仓库根目录使用 Windows 命令提示符。把第 111 阶段桌面工具解到 `input\LeanAsm-Windows-x64`。如要构建完整包，再把第 91 阶段的 `Lean-4.39` 和第 92 阶段的 `Lean-Builder-92` 两个目录放到 `input` 下。请使用未占用的参考目录和输出文件名。命令提示符的重定向保留汇编输出的原始字节。

```bat
mkdir ref\Native
input\LeanAsm-Windows-x64\bin\lean.exe --compile-u64-o input\LeanAsm-Windows-x64\examples\Mix.lean ref\Native\Program.o
input\LeanAsm-Windows-x64\bin\lean.exe --disassemble-u64-o ref\Native\Program.o >ref\Native\Program.s
python -B windows\suite.py --inputs outputs --reference ref --output kits\LeanAsm-Win7-x64.zip
```

完整包还需要来自 Lean 经 C 编译的参考汇编。

```bat
input\Lean-Builder-92\LeanAsmBuild.exe --via-object windows\suite\WithMain.lean ref\ViaMain
python -B windows\suite.py --inputs outputs --reference ref --full --output kits\LeanAsm-Windows-Complete-x64.zip
python -B tests\export\suite_check.py --portable kits\LeanAsm-Win7-x64.zip --full kits\LeanAsm-Windows-Complete-x64.zip
```

在 Windows 上可附加 `--reserve-mib 6144` 等待可用内存。生成器在临时目录打包，完整回读后才发布到新路径。Elan 重建包保留原配工具并核对独立清单。桌面工具若与它不同，需匹配已核验的整套桌面清单。独立测试还会检查重复路径、大小写冲突、错误摘要和已有输出，核对两个包共享的 434 个文件。文件清单本身不参与这 434 项比较。便携说明在完整包中名为 `Portable.txt`，PE 报告的范围说明也相应调整。

更详细的运行说明见[完整包](suite/Full.txt)和[便携包](suite/Portable.txt)。
