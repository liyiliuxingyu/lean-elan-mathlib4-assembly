# Windows x64 离线整合包

把 `LeanAsm-Windows-Complete-x64.zip` 用支持 ZIP64 的解压工具解到**新的可写短路径**。保留 `LeanAsm` 下各子目录名称。建议为压缩包、解压文件和测试输出预留至少 30 GB。只编译可信的源码和缓存。Lean 宏、编译期代码和最终程序都可以执行本机操作。

| 想做什么 | 入口 |
| --- | --- |
| 复核迁移后的文件 | 将压缩包或完整的 `LeanAsm` 目录拖到独立的 [VerifyAssembly.exe](VERIFY.md)。第 91 阶段的目录检查覆盖清单本身和其中列出的 88,374 个文件。 |
| 在现代 Windows 上检查安装 | 双击 `Test-All.cmd`。脚本按顺序运行四组基础自测及可选的 Elan 和 Lean 重建测试，任一失败都会返回非零状态。命令行用 `Test-All.cmd --batch` |
| 在窗口中查看编译结果 | 双击 `Lean-Builder\LeanAsmStudio.exe`，选示例并点“开始构建”。可分别查看 C、可组装的汇编和反汇编清单。支持把可信的 `.lean`、生成的 `.c`、`.s`、`.o` 或 `.obj` 拖进窗口。见[路线说明](BUILDER.md#在窗口里编译) |
| 从自己的源码得到汇编 | 把单个 `.lean` 文件拖到 `Lean-Builder\Build-File.cmd`。按 1 生成 C、汇编、COFF 和反汇编，有 `main` 时按 2 可再链接 EXE。见[编译指南](BUILDER.md) |
| 从 C 先生成 COFF，再还原汇编 | 新版菜单按 3 生成 `Direct.obj`、`Program.s`、复核过的 `Program.o` 和清单。按 4 再用新目标文件链接 EXE。 |
| 只用三个程序往返 | 在 `Lean-Builder` 内执行 `LeanAsmBuild.exe --roundtrip 输入.o 新目录`。同目录须有 `lean-object.exe` 和 `lean-assemble.exe`。 |
| 从已有目标文件得到汇编 | 将本工具生成的可信 `.o` 或 `.obj` 拖到 `Lean-Builder\Recover-Object.cmd`。出现 `MATCH` 后，在新的 `Recovered-数字-数字` 目录打开 `Program.s`。 |
| 重建 Lean、Lake 和 Mathlib 示例 | 在含 [Lean-Rebuild](LEAN-REBUILD.md) 的包里双击 `Lean-Rebuild\Build-Lean.cmd`。打开新 `Run-*` 目录查看四个库、十二个目标文件、九个 EXE 及 `MATCH.txt`。每次完整生成会再占用约 3.5 GB。 |
| 重建 Elan 程序 | 在含 [Elan-Rebuild](ELAN-LINK.md) 的包里双击 `Elan-Rebuild\Build-Elan.cmd`。工具会在新目录生成 `elan.exe` 并校验，也可通过第六组自测执行。 |
| Elan 归档 | 把 `LeanAsm-Windows-x64\examples\Elan` 或单独解压的含 `ELAN.tsv` 的完整目录拖到 `LeanAsm-Windows-x64\Build-Library.cmd`。见[说明](../tools/PACK.md#重建-windows-elan-的链接输入) |
| 从汇编建库 | 将 `LeanAsm-Windows-x64\examples\Images` 或单独解压的 `Windows-Runtime-Images` 目录拖到 `LeanAsm-Windows-x64\Build-Library.cmd`。见[说明](../tools/PACK.md#从运行时汇编直接建库) |
| 在命令行处理 Lean 和 Mathlib | 从压缩包根目录运行 `Lean-4.39\bin\lean.exe --version`。更多命令见[离线版](RUNTIME.md) |
| 检查证明体 | 双击 `Kernel-Replay\Replay-Test.cmd` 快速测试。完整复核见下文 |
| 通过上游 Elan 运行同包工具链 | 在含 [Elan](ELAN.md) 的包中双击 `Elan-4.2.4\Elan-Test.cmd`，测试管理器与两个代理 |
| 测 Windows 7 x64 | **只带走 `LeanAsm-Windows-x64` 整个目录**，运行 `Win7-Test.cmd`，并检查中文窗口 `LeanAsm.exe`。兼容范围见[便携版](README.md) |

所有入口可离线运行。使用预构建包无需安装 Python、Elan、编译器或修改系统 PATH。现代工具链使用 [UTF-8 进程代码页](https://learn.microsoft.com/en-us/windows/apps/design/globalizing/use-utf8-code-page)。这个选项自 Windows 10 1903 起可用。在本机 Windows 11 x64 上实测了中文和空格目录，未据此推断旧系统兼容性。Windows 7 便携版保留独立的静态兼容检查和自测，尚未在 Windows 7 实机运行。

## 为什么需要两条验证路径

1. **运行程序**。Lean 4 的编译器主体由 Lean 编写，内核和运行时也使用 C++。本项目用 Lean 的 C 后端导出 C，再用 Clang 生成可汇编的 Intel 语法 `.s` 和可重定位的 AMD64 COFF `.o`。用同一份 C 直接生成另一个目标文件，除时间戳外逐字节比较。`llvm-objdump -dr` 的结果用于对照机器指令和重定位，不能直接替代 `.s`。原来的[手写 UInt64 后端](../lean4/UINT64-COMPILER.md)能直接生成其支持范围内的目标文件。
2. **检查证明**。可执行代码中通常不保留证明体。[ReplayModules.lean](../tests/export/ReplayModules.lean) 读同一版本的 `.olean` 及相应的 `.server` 和 `.private`。它从空内核环境出发，按依赖顺序调用以汇编重建的上游 `Kernel.Environment.replay`，不加载 `.ir` 或预先导入整个环境。遇到重名定理，另取临时名称让内核再检查该证明体。自测先接受 `Eq.symm` 的有效副本，再检查首次出现和重复出现的错误证明都被拒绝。该验证器和[手写汇编检查器](../tests/v5/proofs.md)分别统计。

`Replay-Test.cmd --all --batch` 运行六组导入，每组单独启动一个进程。完整 Mathlib 占用较多内存，可能需要数小时。内存不足时，[Win64 汇编例程](replay_budget.s)查询可用物理内存与剩余提交量，低于阈值时在模块之间暂停。这个检查不能保证运行期间一定有足够内存。只有正常退出并输出接受消息才代表该组完成。

要核对[独立清单](../tests/v5/proofs.md)并在合并时去掉重复模块，可在解压的 `LeanAsm` 目录使用 Python 3.10 或更新版本执行下列命令。第一次使用全新的输出目录。原命令可以复用已经完成且哈希匹配的组。中断的组从该组开头开始。

```powershell
python -B Kernel-Replay/replay.py --kit Lean-4.39 --exe Kernel-Replay/ReplayModules.exe --modules Kernel-Replay/MODULES.tsv --out ../Replay-Reports --case all --verify-inputs --reserve-mib 4096
```

- `COVERAGE.tsv` 每个模块一行，`RESULT.json` 保留各组和合并后的统计。记录数按模块计算，并非全局去重后的常量名数。`duplicates_rechecked` 与导入顺序有关，只在组内统计。
- `unsafe_or_partial` 统计跳过的声明，`axioms` 是内核接受的安全公理。`direct_sorry` 只是定理类型或证明体中直接出现占位证明的记录数，未追踪间接依赖，也未消除公理。
- 此检验适用于指定快照及可信的输入文件。核对整包请先使用单独公布的 SHA-256。包内 `SHA256SUMS.txt` 覆盖它自身之外的所有发布文件。

完整基线已按上述命令复核 12,120 个模块。用 [compare_replay.py](compare_replay.py) 可以核对两次完整运行的原始记录与统计。使用自己重建的模块文件时，参见[SDK 和库源码重建](BOOTSTRAP.md)。

## 从已验收的整合包更新

第 91 阶段同时包含两套手写汇编链接器。完整解压后，分别执行 `Lean-Rebuild\Build-Lean.cmd` 和 `Elan-Rebuild\Build-Elan.cmd`，或者运行总入口 `Test-All.cmd`。构建结果写入各自的 `Run-*`。两份 `MATCH.txt` 分别列出 25 项和 179 项摘要。九个 Lean 相关程序及一个 Elan 程序的链接布局均固定。用窗口编译自己的 Lean 程序仍使用整合包内的 Clang 和 LLVM。

开发者可以复用第 85 阶段的离线 SDK、Studio 与证明复核程序。以下命令在仓库根目录执行，使用 Python 3.11 或更新版本和本地工作副本。示例假设四份经过核对的发布 ZIP 分放在 `..\Stage85`、`..\Stage88`、`..\Stage89` 和 `..\Stage90`。另需在独立的第 90 阶段副本中按 [Elan 复验步骤](ELAN-LINK.md#开发和复验)生成 `$r` 和 `..\Elan-Tests\TESTS.json`。其中 `$r` 是这次成功重建的目录对象，测试用的 `--kit` 指向与整合包相同的 Lean 和 Lake。

```powershell
$base = '..\Stage85\LeanAsm-Windows-Complete-x64.zip'
$portable = '..\Stage88\LeanAsm-Windows-x64.zip'
$lean = '..\Stage89\Lean-Rebuild-Windows-x64.zip'
$elan = '..\Stage90\Elan-Rebuild-Windows-x64.zip'
$proxies = '..\New\LeanAsm-Elan-4.2.4-Windows-x64.zip'
$a = '..\New\LeanAsm-Windows-Complete-x64.zip'
python -B windows/elan_proxies.py --kit $elan --run $r.FullName `
  --tests ..\Elan-Tests\TESTS.json --archive $proxies
python -B windows/update_complete.py --base $base --portable $portable `
  --lean-rebuild $lean --elan-rebuild $elan --elan $proxies --archive $a
```

[代理打包器](elan_proxies.py)读取 Elan 的重建输出、命令行测试结果和许可。它核对 179 项结果及 28 项测试记录，再把相同的 `elan.exe` 分别放到管理器、Lean 代理与 Lake 代理三个入口。测试报告记录此前跑过的命令，运行打包器不会重新执行这些命令。

[更新脚本](update_complete.py)核对原始 ZIP 的 SHA-256，并逐项检查保留的 SDK、构建工具与内核复核文件。它用同一便携包中的 `lean-object.exe`、`lean-assemble.exe` 和 `lean-v5-check.exe` 更新 `Lean-Builder`，同时重写 `BUILDER.json`。两套重建包的汇编、布局、构建工具和内部清单必须相符。一并放入手写 Elan 链接器与代理时，所用的 EXE、许可和命令记录也必须一致。完成后先重读新包，再将其发布到新路径。源码包和各 ZIP 应从可信来源取得，运行前另行核对发布摘要。

## 从工作副本构建

在仓库根目录运行 PowerShell。先按[运行时说明](RUNTIME.md)准备 `$tc`、`$ml`、`$cc`、`$native`、`$runtime` 和 `$common`，只用工作副本。使用已复验的[便携包](README.md)和[求解器](SOLVER.md)。下例把 `--solver` 加入公共参数，已有该选项时只保留一份。下例的 `$modules` 是第 33 阶段完整的 `MODULES.tsv`，包含公开和完整视图。它和静态库的 `MODULES.tsv` 用途不同。按实际位置设置下面输入路径。

```powershell
$portable = '..\Stage88\LeanAsm-Windows-x64.zip'
$solver = '..\solver48'
$common += @('--solver', $solver)
$modules = '..\Stage33\Declarations\MODULES.tsv'
$checker = 'build\windows\bin\lean-v5-check.exe'
$b = '..\programs49'
$d = '..\drop49'
$a = '..\LeanAsm-Windows-Complete-x64.zip'
python -B windows/link_assembly.py @common --utf8 --shell --out "$b\shell"
python -B windows/link_assembly.py @common --utf8 --program LakeMain --out "$b\lake"
python -B windows/link_assembly.py @common --utf8 --program LeanChecker --out "$b\checker"
python -B windows/link_assembly.py @common --utf8 --program LeanExport --out "$b\export"
python -B windows/link_assembly.py @common --utf8 --program LeanIR --out "$b\ir"
python -B windows/link_assembly.py @common --utf8 --compiler "$b\shell\lean.exe" --source tests/export/Everything.lean --out "$b\everything"
python -B windows/link_assembly.py @common --utf8 --compiler "$b\shell\lean.exe" --source tests/export/ReplayModules.lean --support-asm windows/replay_budget.s --out "$b\replay"
python -B windows/offline.py @common --build $b --out "$d\Lean-4.39"
python -B windows/builder.py --out "$d\Lean-Builder" --kit "$d\Lean-4.39" --native $native --runtime $runtime --toolchain $tc --llvm (Split-Path $cc) --checker $checker --solver $solver
# 用相同的 Lean、Lake 和便携版工具备好上节的三个附加组件。
$optional = @('--elan', '..\New\LeanAsm-Elan-4.2.4-Windows-x64.zip')
$optional += @('--elan-rebuild', '..\Stage90\Elan-Rebuild-Windows-x64.zip')
$optional += @('--lean-rebuild', '..\Stage89\Lean-Rebuild-Windows-x64.zip')
python -B windows/combined.py @optional --kit "$d\Lean-4.39" --builder "$d\Lean-Builder" --portable $portable --modules $modules --replay "$b\replay" --archive $a --extract '..\中文 测试'
```

[Lean 重建包](LEAN-REBUILD.md#开发者重新制作包)、[Elan 重建包](ELAN-LINK.md)和代理包可以分别选用。同时提供三项时，`Test-All.cmd` 运行七组测试。最后一组将重建九个程序，验收还会读取新目录的 `MATCH.txt` 并重算 25 个文件的摘要。仅打包四个基础目录时把 `$optional` 设为 `@()`。完整构建的 [Elan 步骤](ELAN.md)要求 `--kit` 指向当前 `$d\Lean-4.39`。为避免 PowerShell 变量相互覆盖，在独立窗口运行其中的命令。

[打包脚本](combined.py)对本地目录只复制清单内的文件，核对编译器、库和 [UTF-8 清单资源](utf8.s)是否一致。打包后先读回所有条目验证，再发布 ZIP。压缩包内第一层目录是 `LeanAsm`。选用 `--check --archive 路径` 可只复验已存在的整合包。

### 中断后继续解压

已有完整 ZIP 时，可在源码目录使用下列命令。首次选择一个不存在的解压目录。若解压中断，保留该目录和里面的 `.leanasm-…` 标记目录，再运行同一条命令。`--resume` 也允许首次解压。

```powershell
python -B windows/combined.py --check --archive $a --extract '..\中文 测试' --resume --reserve-mib 4096
```

每个文件先写入临时位置，按清单验证后再发布。恢复时，脚本会读取已解压文件和对应 ZIP 条目，分别验证 SHA-256。清单不同、文件被改动或目录重定向时停止。它不会覆盖已有文件。自行解压的目录或旧脚本留下的半成品没有对应标记，请另选新目录。完成后若想复测已安装内容，使用下方的 `combined_check.py`。

`--reserve-mib` 是可选的 Windows 参数。指定后，脚本在分块传输前检查可用物理内存和剩余提交额度，有一项低于指定的 MiB 数就等待。默认 0 表示不等待。应选取机器有能力长期满足的值。这项检查无法阻止其他进程在读取过程中占用内存。

重新构建时，`--archive` 指定的新 ZIP 会在通过内容检查后保留。若随后解压失败，直接对这份 ZIP 运行上面的恢复命令，省去再次压缩的时间。

### 整合包回归测试

```powershell
$root = '..\中文 测试\LeanAsm'
python -B tests/export/replay_check.py
python -B tests/export/combined_resume.py
python -B tests/export/elan_proxies_check.py
python -B tests/export/combined_check.py $root --out ..\suite-log
python -B tests/export/offline_check.py "$root\Lean-4.39" --report ..\offline.json
python -B tests/export/builder_check.py "$root\Lean-Builder" --out ..\probe
python -B tests/export/builder_check.py "$root\Lean-Builder" --everything --out ..\everything
```

验收时清空 PATH，设置无效的外部 Lean 路径，检查程序是否仍能定位同包工具。所有自测结束后，对照清单重新计算全部原始文件的哈希。编译器专项测试同时覆盖拒绝错误证明、保护现有输出目录、中文路径和三种输入下的七条链接路线。含窗口的新包还会在后台构建 `Identity.lean`，检查三份预览内容，并验证从 C 和还原的汇编生成的程序与原路线逐字节一致。

[第 43 阶段四组自测记录](../tests/export/COMPLETE.json)记录 ZIP、入口程序、示例程序和 Init 复核的摘要。复现 Init 记录可将 `--case all` 改为 `--case Init`。Init 共 687 个模块和 49,313 条定理记录。两次构建的复核程序分别带有和不带 UTF-8 资源，生成的 Init 明细逐字节相同。
