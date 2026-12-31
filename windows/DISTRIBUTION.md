# Windows 离线包

| 使用场景 | 压缩包 | 解压后打开 |
| --- | --- | --- |
| Windows 7 x64 兼容性自测或只试用汇编工具 | `LeanAsm-Win7-x64.zip` | `LeanAsm/Win7-Test.cmd` |
| 现代 Windows x64 离线开发 | `LeanAsm-Windows-Complete-x64.zip` | `LeanAsm/Test-All.cmd` |

第 143 阶段两套包都能从 `LeanAsm/Start.html` 打开离线导航。建议使用短路径。完整包使用 ZIP64，解压并完成一次测试建议预留 45 GB。保留整个目录，避免与旧版混合。各脚本支持 `--batch`，通过退出码 0 报告成功。每次从新目录运行构建，保留失败现场。

解压前用独立[汇编校验器](VERIFY.md)核对 ZIP。解压后也可先用 `--programs` 检查清单里的 EXE 和 DLL，用 `--objects` 对照 .o 和 .obj，再用默认模式核对所有文件。完整包有 91,269 个文件，便携包有 3,071 个，均含顶层校验清单。校验器单独分发以避免发布包包含自身的哈希值。

## 用分卷转存完整包

完整 ZIP 为 4,898,552,996 字节。需要分开存放时，把发布 ZIP 和这个版本的独立 `VerifyAssembly.exe` 放入同一目录，运行 `python -B windows/transfer.py outputs/Stage143 new/Transfer`。程序生成三个分卷，每个至多 1,900 MiB。按文件名中的数字顺序合并，程序会核对全部分卷的内容和校验器。发布校验器的 SHA-256 为 `19217e4527ff67bbf9b86b725e095509a916d19fe5f80f49c1e41ec1d33eb969`。

保留整个转存目录，在支持大文件的可写磁盘上选一个已有的输出目录，运行 `Join.cmd "D:\Lean" --batch`。脚本新建子目录，重组 ZIP 并核对它的完整 SHA-256。分卷损坏或缺失时无法通过。目标卷需能存放完整 ZIP，解压时使用支持 ZIP64 的程序。

## 复现从 Lean 到原生函数的过程

在 `Start.html` 打开三元异或示例。先看 `Mathlib/Data/Bool/Basic.lean` 和 Lean 生成的 C，再对照同一平台下的两份 .s。下面的测试均在解压后的 LeanAsm 目录运行，写入全新的输出目录。

- `Bool-Test.cmd --batch` 用汇编程序从完整 COFF、ELF 模块分别恢复 16 条指令。脚本先比较源对象、恢复汇编、静态库示例和重组对象。之后按偏移映射把这 16 条指令放入相应的调用程序，链接前检查两个对象的哈希，链接后核对两个程序的哈希。Windows 运行八组输入，按 000 至 111 顺序将结果写入低位到高位，得到 150。还会与手写编译器给出的八个独立结果对照。Linux 程序在 Windows 上只重建与比对。
- 完整版的 `Bool-Compile.cmd --batch` 用配套的真实 Lean 和 Clang 从源文件重做。比较 C、模块记录、IR 以及直接生成的 .o 和从编译器 .s 组装的 .o，随后进入上一步。比较范围是整个模块，在同一平台内逐字节比较。对象还包含符号与重定位，函数的 36 字节只是其中的一段。
- `distribution/Probe-Windows.s` 与 `distribution/Probe-Linux.s` 是两份调用程序的汇编参照。用 [fixed_xor.s](../tests/export/fixed_xor.s) 和相应的 36 字节生成。Windows 将对导入地址表的间接调用改为 `call ExitProcess`，由项目链接器生成跳板。打包时比对 16 条指令及相对偏移，发布包的调用程序模板中挖去这段函数，留给自测填入。所有跳转都在函数内部。
- 查看 [命题外延](../tests/v5/PROPEXT.md) 和[直接引用](../lean4/EDGES.md)。桌面工具与 SDK 构建器使用第 138 阶段的同一检查器。全库 585,804 条记录中，15,077 条严格通过，12,591 条在显式允许 `propext` 时列为有条件通过，558,136 条尚未支持。历史内核与八组样例保留原版程序。
- `LeanAsm-Edges\Check-Library.cmd Lean-4.39\lib\lean --batch` 从完整版的 12,120 个本地模块读取七张依赖图，比较内容摘要和声明路径。此步骤读取预编译模块。内核复核的范围单独记录。

## 直接运行和单步观察

独立包合并了第 129 至 136 阶段的八套工具和示例。在解压后的 LeanAsm 目录打开 `LeanAsm-216/Index.html`，或用支持 BigInt 的现代浏览器从 Start.html 进入。输入 `1 0 1` 时，编号 100 的三元异或返回 0。模拟器分别执行两种调用约定的固定汇编指令。在命令行直接运行以下命令可得到本机结果。

```bat
LeanAsm-216\Windows\Lean216.exe --list Bool
LeanAsm-216\Windows\Lean216.exe 100 1 0 1
LeanAsm-216\Windows\Lean216.exe --batch LeanAsm-216\Examples.txt
```

[合并程序](../lean4/SHELF.md)有 212 个可计算函数。另有一个文件系统查询与三个不可达分支。阅读 [Win7 自测脚本](distribution/Win7-Test.cmd)可查看每组测试的顺序。两个包都提供 `LeanAsm-Functions/Index.html`，其中 7 个模块、624 对符号用于对照源代码、编译器生成的汇编、字节和从目标恢复的汇编。全量 12,120 个模块的[离线对照](../tools/FUNCTIONS.md)单独分发。

还可以打开 `LeanAsm-MathChars/Inspect.html` 查看允许字符表，或从 `LeanAsm-Span` 读取 COFF 和 ELF64 中的函数范围。另有 `LeanAsm-Cast`、`LeanAsm-Ctz`、`LeanAsm-Closed`、`LeanAsm-Extern` 分别展示转换模式、尾零计数、闭包和外部调用。配套的独立文件校验器支持按 `--lean` 和 `--c` 核对输入文件。

## 从 C 到机器码

五个例子在两套包里都可以单独自测，无需浏览器或联网。以下命令从解压后的 `LeanAsm` 目录运行。

```bat
LeanAsm-From-C\Win7-Test.cmd
LeanAsm-Mathlib-C\Windows\Byte-Table.exe 7
LeanAsm-Add8\Windows\Add8.exe 255 1
LeanAsm-Pairs\Win7-Test.cmd
LeanAsm-Signs\Windows\SignChanges.exe --trace +0-++-
```

第一组会改动生成的 C 并验证程序输出。第二条运行六个字节函数，输入和六个结果依次为 `7 0 0 0 0 0 7`。第三条把两个 8 位数相加，输出 `0 1`，低字节为 0，向高位进 1。打开 Mathlib-C 和 Add8 目录里的 `Demo.html` 可以逐步查看输入、代码和结果。加法器自测覆盖含进位输入的全部 131,072 种组合。

第四条用[跨模块编译器](../lean4/PAIRS.md)读取两份生成的 C 并核对四个函数的结果。第五条演示[符号变化](../lean4/SIGNS.md)。输入先去零得到 `+-++-`，再合并同号得到 `+-+-`，变化次数为 3。Lean 证明覆盖列表算法，链接后的程序另与 6,561 个八位参考答案及边界输入比较。

## 先用便携部分

1. 打开 `Module-Map.html`，按模块名或定理名定位，查看 Windows COFF 与 Linux ELF64 的大小、指令数和复核记录。浏览器只读本地数据。定理查询和便携自测无需浏览器。
2. 在 `LeanAsm-Theorems` 运行 `Find-Theorem.cmd`，例如输入 `Nat.le_trans`。索引来自第 125 阶段，当时的检查器严格通过 15,077 条。用 `LeanAsm-Kernel/Win7-Test.cmd` 重新检查内置样例，观察两版程序的区别。全量模块文件另存，查看[查询与提取](../tests/export/LOOKUP.md)。
3. 用 `Test-UInt64.cmd` 检查改动常数后程序输出如何从 22 变成 32。`Test-Mathlib.cmd` 分别核对两端 `Mathlib.Data.UInt` 的目标文件、汇编和清单。
4. 用 `LeanAsm-Assembly-Build/Win7-Test.cmd` 从三个程序重建 38 个工具和 7 个 Elan 别名，再用第一轮的结果重做一遍。每轮比较 157 个目标文件和 45 个程序。
5. 根目录的 `Win7-Test.cmd` 汇总 29 组测试。检查 `Check-*/Report.txt` 最后一行，包括本机系统版本的完整日志可用于排查。打包时对 160 个 EXE 和 DLL 核对 PE32+、系统版本、子系统和调用的系统函数。Windows 7 x64 的真实运行结果仍需在目标机上确认。

## 继续使用完整版

- 在 LeanAsm 根目录运行 `LeanAsm-216\Full.cmd .`，用配套 SDK 重新编译 96 个 Lean 模块。脚本会将新 C 与固定参考逐字节比较，然后用五个汇编编译器读取新 C，生成 212 个函数，链接合并程序并核对 16,324 个结果。

- `Nat-Routes/Rebuild.cmd` 在完整 SDK 上读取 `Init.Data.Nat.Basic` 的真实源码，重新生成 C 和五份编译产物。它检查 `Nat.add_comm`，分别生成两套原生目标，比较直接编译、编译器汇编、由目标文件还原的汇编三条路径。
- `Test-Bootstrap.cmd` 调用[三程序重建](BOOTSTRAP.md)。新生成的 Lean 编译同一定理的两种证明，再运行[六次目标文件比较](proof-code/Compare.cmd)。只改变证明，C 和同一目标平台的机器码不变。改变计算，两个平台的目标文件都变化。错误证明需要在生成 C 前被拒绝。
- `Lean-Builder/LeanAsmStudio.exe` 是带 C 和汇编预览的中文构建窗口。使用随包 Lean 4.39、Mathlib4、Clang 和汇编工具。`LeanAsm-Windows-x64/LeanAsm.exe` 是独立的汇编窗口，支持较小的计算子集。
- 从根目录运行 `LeanAsm-Mathlib-C\Full.cmd .`、`LeanAsm-Add8\Full.cmd .`，分别重建 `Mathlib.Data.UInt` 和 `Mathlib.Data.Bool.Basic`。脚本重新生成 C、汇编和两种平台的目标文件。
- 运行 `LeanAsm-Pairs\Full.cmd .` 重编译四个原始模块，比较八组 Windows 和 Linux 对象。`LeanAsm-Signs\Full.cmd .` 还会用 Lean 检查等价定理。预装 Clang 用于完整模块，手写汇编编译器只覆盖支持的标量函数。
- [八个证明样例](../tests/v5/EXAMPLES.md)重新编译后，两个平台的检查器都给出 104 条通过、21 条暂不支持和 0 条拒绝。与第 110 阶段对照，只有 `Scoped.far` 新增通过。
- `Test-All.cmd` 的第 1 步执行 29 组便携测试，后面 21 步执行完整测试，合计 50 组。保留 `Full-*/Report.txt` 和 `Check-*/Report.txt`。内核复核为抽样，完整依赖图另有独立的[统计](../tests/v5/LIBRARY_RESULTS.tsv)。

## 在已有发布输入上复现

本仓库保存源码、脚本和小型测试。下面的打包步骤还需要已验证的本地二进制输入，文件名和 SHA-256 见 [distribution.py](distribution.py)。第 112 阶段提供固定发布基线，第 114 阶段提供 Nat 双平台例子，第 120 到 122 阶段提供[从 C 编译](../lean4/FROM-C.md)、[Mathlib 字节函数](../lean4/SCALAR.md)和[加法器](../lean4/FLOW.md)。第 125 阶段提供内核、定理查询和模块地图，第 126 至 127 阶段提供跨模块与符号程序。第 129 至 136 阶段的独立包按原清单纳入，其中第 133 阶段使用 `LeanAsm-Functions-Demo.zip`。第 128 阶段以第 125 阶段的两套检查器重建 `LeanAsm-Examples-125.zip`。第 138 阶段提供桌面包、命题外延检查示例，并用 [self_link.py](self_link.py) 从对应的 `--with-linker` 构建制作 `LeanAsm-Assembly-Build.zip`。第 139 到 142 阶段提供公理引用、模块读取、静态链接与建库示例、完整 Windows 引导包和三元异或的源码实验。打包时核对可与桌面版直接对比的 30 个同名程序。保留原始目录名，例如 `outputs/Stage142/LeanAsm-Fixed-Build.zip`。先准备空的输出路径。

```console
python -B windows/distribution.py --inputs outputs --output new/LeanAsm-Win7-x64.zip
python -B windows/distribution.py --inputs outputs --output new/LeanAsm-Windows-Complete-x64.zip --full --reserve-mib 8192
```

打包程序核对输入摘要，更新嵌套清单，逐文件重新读取归档。完整包保留日常 SDK，用新的重建目录替代旧的两套独立启动目录。检查器要求重建目录中的 14,095 个文件与第 142 阶段的 `LeanAsm-Fixed-Build` 一致，也会核对三件起始工具、SDK 构建器和便携组件中的同名程序。使用 `--reserve-mib` 可以在可用提交内存较低时暂停读写。测试后按清单校验发布文件时，忽略额外产生的输出目录。
