# 从汇编重建 Windows 版 Lean 的链接依赖

第 89 阶段的 `Lean-Rebuild-Windows-x64.zip` 可从 `Link-Sources` 目录识别。包含 12,326 份 `.s`，由 12,120 个 Lean 模块、174 个运行时和程序单元、32 份启动及库输入组成。解压到可写短路径，建议预留 10 GB，双击 [Build-Lean.cmd](Build-Lean.cmd)。使用现代 64 位 Windows，Windows 7 x64 请先使用[便携版自测](README.md)。

## 分开观察每个步骤

在解压后的 `Lean-Rebuild` 中运行。各条命令可以单独执行。两项检查只使用内存，每次要求写文件时会新建一个 `Run-xxxxxxxx-xxxxxxxx` 目录。完整构建无需事先执行 `--inputs`。

| PowerShell 命令 | 检查或输出 |
|---|---|
| `.\LeanRebuild.exe --check-inputs` | 检查固定的配套文件，在内存中组装 32 个输入并比对全部 SHA-256 |
| `.\LeanRebuild.exe --inputs` | 保存原名的 29 个 `.a` 和 3 个 `.o`，用 `MATCH.txt` 列出 32 个摘要 |
| `.\LeanRebuild.exe --check` | 再核对模块、程序和运行时汇编 |
| `.\LeanRebuild.exe --lean` | 写出四个库、十二个对象及 `lean.exe`，共 17 项 |
| `.\Build-Lean.cmd --batch` | 完整重建并链接九个程序，共 25 项，完成后直接返回退出码 |

完整构建成功后进入这次的输出目录，先查 `MATCH.txt`，再运行下面的例子。

```powershell
.\lean.exe --version
.\LakeMain.exe --version
.\Everything.exe 65 42 0
.\Solver.exe
```

Lean 的版本应为 `4.39.0-nightly-2026-12-19`，提交以 `d633083e` 开头。Everything 第一行应为 `65 65 true false false true`，Solver 应打印 `UNSAT SAT SAT UNSAT`。只使用可信的完整分发包并先比对外部摘要。重建时保持输入目录不变。若内存不足或中途失败，先查看错误信息，忽略缺少完整报告的目录，待资源足够时重新启动。

## 哪些内容来自汇编

两个随包的引导工具 `LeanRebuild.exe` 和 `bin\lean-pack.exe` 都来自项目手写的 x64 汇编。重建期间它们只需 Windows 系统接口，无需安装 Lean、Python、GNU 或 LLVM 工具。目录内没有预制的 `.o`、`.obj`、`.a`、外部链接器或九个目标 EXE。固定的[布局和链接规则](COFF-LINK.md)仍来自开发时的参考构建。大部分上游函数的汇编由编译结果转换而来。编译新项目还需要匹配的 SDK、依赖和 `.olean`。

[导出器](link_sources.py)按[清单](link-sources.json)将 14,001 个成员写入 32 份文本，共 190,049,490 字节。文本使用项目的[可逆汇编格式](../tools/RECOVERY.md)。每个文件以 `.library` 开头，记下归档类型和首个普通成员的偏移。`.member` 给出原始长度、文本长度和成员名。

| 记录 | 数量 | 组装方式 |
|---|---:|---|
| `.image64 COFF` | 3,041 | 回编节内指令，保留非代码数据、符号及重定位。详见[代码节和内联常量](../tools/RECOVERY.md#windows-链接依赖的指令和数据)。 |
| `.data64 COFF` | 589 | 十六进制字节，检查节表，拒绝把含有非空可执行节的对象作为纯数据装入。 |
| `.import` | 10,371 | 根据序号提示、类型、符号名、DLL 名及可选导出名构造短导入对象。 |

[归档汇编器](link-inputs.s)从成员的实际符号和导入记录重建索引、长名表、成员头和填充。28 个库使用双索引 COFF 格式，1 个库使用 GNU 格式，另外 3 个输入是独立对象。[装载代码](load-inputs.inc)把结果放入只读内存，逐文件核对原件摘要后直接传递给[手写链接器](coff-link.inc)。运行 `--inputs` 时还会读回新写的文件。32 个输入合计 66,062,337 字节。测试用原始工具链逐个比对文件，并将完整构建的 25 项结果与[参考构建](LEAN-REBUILD.md)逐字节比较。

## 从工作副本制作

以下步骤仅用于开发。准备 Python 3.11 或更高版本、MinGW x64 的 GNU as 和 ld、[第 88 阶段的便携工具](README.md)、[参考工具链](BUILDER.md)和[九份已验证的布局](COFF-LINK.md#从已审核的输入复现)。在仓库根目录执行，调整路径并让所有输出目录与原始安装隔离。

```powershell
$builder = 'E:\work\drop\Lean-Builder'
$tools = 'E:\work\LeanAsm-Windows-x64\bin'
$kit = 'E:\work\out\Lean-Rebuild'
python -B windows/lean_inputs.py "$builder\llvm" "$tools\lean-object.exe" "$tools\lean-assemble.exe" ..\code
python -B windows/link_sources.py "$builder\llvm" ..\code ..\sources
python -B tests/export/lean_link_sources_check.py --sources ..\sources --native
python -B windows/lean_rebuild.py --create $kit `
  --modules ..\assembly\LeanAsm-Windows-x64-PortableRecovery.zip `
  --support ..\assembly\Windows-Runtime-Images.zip `
  --builder $builder --layouts ..\layouts --sources ..\sources `
  --packer "$tools\lean-pack.exe" --zip ..\Lean-Rebuild-Windows-x64.zip
python -B tests/export/lean_layout_check.py --kit $kit
& "$kit\LeanRebuild.exe" --inputs
$r = Get-ChildItem -Directory -LiteralPath $kit -Filter 'Run-*' | Sort-Object LastWriteTime | Select-Object -Last 1
python -B tests/export/lean_link_sources_check.py --inputs $r.FullName --toolchain "$builder\llvm"
& "$kit\Build-Lean.cmd" --batch
$r = Get-ChildItem -Directory -LiteralPath $kit -Filter 'Run-*' | Sort-Object LastWriteTime | Select-Object -Last 1
python -B tests/export/lean_rebuild_check.py --run $r.FullName
```

若已有第 88 阶段导出的 `CODE.tsv` 和 3,041 份源码，可从 `link_sources.py` 开始。指定 `--sources` 后，打包脚本只从 `--builder` 取许可证。旧包使用的 `lean-pack.exe` 摘要另存于 [lean-rebuild.json](lean-rebuild.json)，本版用 [SOURCE_PACKER](lean_rebuild.py) 固定升级后的版本。`--kit` 对未运行过的干净目录执行。测试脚本的 [--native](../tests/export/lean_link_sources_check.py) 在临时目录内单独编译并调用归档汇编器，检查自构造的合法样例、截断、错误字段和边界保护。
