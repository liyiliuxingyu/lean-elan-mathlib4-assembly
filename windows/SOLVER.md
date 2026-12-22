# Windows x64 的 CaDiCaL 汇编构建

第 48 阶段让 Lean 的 SAT 求解器也从汇编链接。旧版脚本默认取 SDK 中的 `libcadical.a`。新版本给链接器、离线包和本机编译包同时传入 `--solver`，三处复核同一份构建清单和静态库。此项针对现代 Windows x64。便携包的 Windows 7 自测范围不变。

## 本机记录

| 项目 | Windows x64 实测 |
| --- | --- |
| [CaDiCaL 3.0.1](https://github.com/arminbiere/cadical/tree/c60730422e758ef1cebe7aeddf2dda31c996bf04) | 91 个 C++ 单元和 `kitten.c`，不含独立的命令行入口和测试驱动 |
| 汇编和机器码 | 92 份原始 Intel 汇编、可重新组装的汇编、AMD64 COFF 和含重定位的反汇编 |
| 独立对照 | 92 份 COFF 与同一输入直接编译的结果一致，比较时统一 COFF 时间戳 |
| 静态库 | 全部成员按内容和位置复核，其中 91 个有可索引的外部定义 |
| 程序 | Lean、Lake、LeanIR、LeanExport、LeanChecker、全库示例、内核重放和求解器测试共 8 份链接记录 |
| [功能测试](../tests/export/Solver.lean) | 原生程序应依次输出 `UNSAT SAT SAT UNSAT` |

[实测摘要](../tests/export/SOLVER-RESULTS.json)给出了版本、归档和各程序的 SHA-256。链接记录说明使用了哪个静态库。每个程序实际需要的成员由链接器选取。

`-DNUNLOCKED` 选择上游提供的标准文件 I/O 路径。`version.cpp` 使用固定的日期字符串，避免把编译时刻写进目标文件。和 [Lean C++ 运行时](RUNTIME.md)一样，保留 Clang 原始汇编，补回 241 处 Windows 异常处理数据指令，再用 LLVM 集成汇编器编译。直接编译和汇编途径共享编译器版本，逐字节对照可以发现这一步的偏差，无法独立证明求解算法正确。

关闭日志后 `src/logging.cpp` 的代码和数据节为空，只留下调试信息和局部符号。脚本对这个特定对象检查固定摘要，要求归档内保留该成员，索引中没有指向它的记录。其他成员缺失、替换、偏移越界以及不匹配的旧库都会导致检查失败。

## 复现

在 PowerShell 中从仓库根目录执行。先按[运行时说明](RUNTIME.md)准备 `$tc`、`$ml`、`$cc`、`$runtime` 和 `$native` 的独立副本。使用新的工作目录，源码、工具和编译输出分开保存。[固定的源码包](https://codeload.github.com/arminbiere/cadical/tar.gz/c60730422e758ef1cebe7aeddf2dda31c996bf04)的 SHA-256 为 `2dccd6ecc1878348dd70194d51df6b69006bf86439b5b3c395a5c5dd8863201e`。源码读取器只取所需的普通文件。

```powershell
$tar = '..\copy\cadical-c60730422e758ef1cebe7aeddf2dda31c996bf04.tar.gz'
$solver = '..\solver48'
$bin = '..\programs48'
$kit = '..\test48\Lean-4.39'
python -B tests/export/archive.py
python -B tests/export/solver_check.py
python -B windows/solver_archive.py --source $tar --clang-dir $cc --work ..\solver-cache48 --out $solver --jobs 2
python -B windows/solver_archive.py --verify $solver
$opts = @('--toolchain', $tc, '--mathlib', $ml, '--native', $native, '--runtime', $runtime, '--solver', $solver, '--clang-dir', $cc)
python -B windows/link_assembly.py @opts --utf8 --shell --out "$bin\shell"
python -B windows/link_assembly.py @opts --utf8 --program LakeMain --out "$bin\lake"
python -B windows/link_assembly.py @opts --utf8 --program LeanExport --out "$bin\export"
python -B windows/link_assembly.py @opts --utf8 --program LeanChecker --out "$bin\checker"
python -B windows/link_assembly.py @opts --utf8 --program LeanIR --out "$bin\ir"
$driver = @('--utf8', '--compiler', "$bin\shell\lean.exe")
python -B windows/link_assembly.py @opts @driver --source tests/export/Everything.lean --out "$bin\everything"
python -B windows/link_assembly.py @opts @driver --source tests/export/ReplayModules.lean --support-asm windows/replay_budget.s --out "$bin\replayc"
python -B windows/link_assembly.py @opts @driver --source tests/export/Solver.lean --out "$bin\solver"
python -B tests/export/solver_check.py --solver $solver --build $bin --out ..\solver-results.json
python -B windows/offline.py @opts --build $bin --out $kit
python -B tests/export/offline_check.py $kit --report ..\offline48.json
& "$kit\Offline-Test.cmd" --batch
```

`--work` 可以断点复用，已有缓存会再次核对。`--out` 需指向尚不存在的目录。`CaDiCaL-Windows-x64.zip` 保存源包、许可证、清单和每个单元的四类产物。`libcadical.a` 是另一个文件，`SOLVER.json` 同时记录两者的摘要。静态库和完整压缩包在本地生成，仓库只保留脚本、测试和小型报告。

组装[编译包](BUILDER.md)时也传入 `--solver $solver`。`Builder-Test.cmd` 用随包编译器生成求解器测试 EXE 并核对输出。示例中第一个求解因两个变量同时为真而失败，随后两次检查相反的赋值并读取模型，最后加入空子句。这样可发现临时假设没有释放、模型读取错误和忽略矛盾子句等问题。只在受信任的工具和源码上运行测试。
