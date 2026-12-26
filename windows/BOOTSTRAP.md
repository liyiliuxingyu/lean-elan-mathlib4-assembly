# 用汇编重建的 Lean 编译器重编 SDK、依赖和 Mathlib

目标为现代 Windows x64。起点是[运行时构建](RUNTIME.md)的 `lean.exe` 和 C++ 运行时，另有从同一份快照导出的[源码和汇编包](../tools/README.md)。先把编译器单独复制到只有 `bin/lean.exe` 的新前缀中。它必须能从 `Init.Prelude` 开始编译，不依赖安装目录中的 `.olean`、Lake、Elan 或网络。

## 已复核的结果

基线是 Lean 4.39.0-nightly-2026-12-19，源码提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。本轮使用 Clang 23.1.7 的 Windows GNU 目标。生成和检查程序都在单独的工作副本中运行。

| 项目 | Windows x64 实测 |
| --- | --- |
| SDK 源码重建 | 2,890 个模块全部成功，全部生成的 C 与对照逐字节一致 |
| 汇编与目标文件 | 逐个生成可汇编的 Intel 语法 `.s`，再汇编成 COFF。去掉 COFF 时间戳后和同一份 C 直编的目标文件逐字节比较，2,890 个一致。包含反汇编的整个 SDK ZIP 也完全一致 |
| 重链接 | SDK 替换为本轮重建包，依赖和 Mathlib 保持原包。新建静态库中的 12,115 个成员和 5 个独立入口通过验证。普通版和带 UTF-8 清单的编译器分别与首轮相同，两个版本的链接报告也分别相同 |
| 再次启动 | 将本轮生成的 17,328 个模块文件复制到隔离目录，每版各测前缀、版本、编译、运行和拒绝错误证明。10 项全部通过。`Bootstrap.lean` 导入 Lean、Std、Lake，输入 `4294967296` 输出 `4294967338` |
| SDK 上游内核复核 | 5 组取并集得到 2,890 个模块、250,339 条声明、99,880 条定理记录。每组的记录与基线一致。接受 85 个公理，跳过 5,057 条 `unsafe` 或 `partial` 声明，直接出现 `sorryAx` 的定理为 0 |

[编译缓存对照](compare_modules.py)单独比较原始字节。17,328 个文件中 2,888 个完全相同，14,359 个只在紧凑区域头的版本与提交字段上有差异，剩余 81 个还有其他差异。对照输入中存在 `4.39.0-pre fed0884904026e1ec30c1dc41ea8f0be88d9ad12` 的头。保持原始字节，不改头来制造相同结果。编译器与 C 输出可重现，并不意味着每个缓存文件也字节相同。

[实测摘要](../tests/export/SDK-RESULTS.json)包含校验值。另有一次基线[全库内核重放](COMPLETE.md)，六组按模块取并集得到 12,120 个模块、884,765 条声明和 585,804 条定理记录。接受 85 个公理，跳过 7,028 条 `unsafe` 或 `partial` 声明，未发现直接占位证明。Mathlib 组内有 10,741 个重名定理的证明体被再次检查。没有排除间接依赖公理或占位证明的情况。这里调用经汇编生成的上游内核。[手写内核覆盖率](../tests/v5/proofs.md)另计。

## 复现 SDK

只对可信来源运行。先按[运行时构建](RUNTIME.md)和[整合包](COMPLETE.md)准备工作副本，设置 `$tc`、`$ml`、`$native`、`$runtime`、`$cc`、`$build`、`$b`、`$modules`。其中 `$build\shell` 是未加清单的编译器，`$b\shell` 是带清单的编译器，`$b\replay` 是重放程序。将下列输入和输出目录放在不同的目录树。全量运行涉及数万文件，建议使用短路径和大容量磁盘。下列命令从仓库根目录运行。

```powershell
$archives = '..\exports\Windows'
$r = '..\roundtrip'
$sdk = "$archives\LeanSDK-Windows-x64.zip"
$packages = "$archives\Packages-Windows-x64.zip"
$mathlib = "$archives\Mathlib-Windows-x64.zip"
$limits = @('--jobs', '2', '--reserve-mib', '8192')
$tools = @('--toolchain', $tc, '--clang-dir', $cc)
python -B tests/export/rebuild_check.py
python -B tests/export/replay_check.py
python -B windows/rebuild_sdk.py --compiler "$build\shell\lean.exe" --sdk $sdk --native $native --out "$r\sdk" @limits
python -B windows/compare_modules.py --stage "$r\sdk" --reference "$tc\lib\lean" --out "$r\sdk-diff.json"
python -B tests/export/rebuilt_sdk.py --stage "$r\sdk" --exe "$b\replay\ReplayModules.exe" --modules $modules --native $native --out "$r\sdk-replay" --reserve-mib 8192
python -B windows/rebuild_objects.py --stage "$r\sdk" --sdk $sdk @tools --out "$r\sdk-objects" @limits
python -B tools/native_archive.py --platform windows --clang-dir $cc --sdk "$r\sdk-objects\LeanSDK-Windows-x64.zip" --packages $packages --mathlib $mathlib --out "$r\Native"
python -B windows/link_assembly.py @tools --native "$r\Native" --runtime $runtime --shell --out "$r\plain"
python -B windows/link_assembly.py @tools --native "$r\Native" --runtime $runtime --shell --utf8 --out "$r\utf8"
python -B tests/export/relinked_sdk.py --stage "$r\sdk" --regenerated "$r\sdk-objects" --native "$r\Native" --original "$build\shell" --original-utf8 "$b\shell" --relinked "$r\plain" --relinked-utf8 "$r\utf8" --out "$r\isolated-test" --reserve-mib 8192
```

[调度器](rebuild_sdk.py)从静态库清单读取依赖并优先处理最长导入链。可用原命令继续中断的源构建。复用前重新计算源输入、依赖状态和输出摘要。失败模块的下游会被阻止，其他分支继续。`RESULT.json` 的 `resumed` 是本次调用复用的模块数。`--reserve-mib` 在启动下一项前检查可用物理内存和提交余量，不是用量上限。外界内存压力仍可能打断进程。

[汇编导出](rebuild_objects.py)可在源构建期间使用 `--ready-only` 预先缓存已完成模块，最后必须去掉该参数再运行。只有完整构建才写 `RECOMPILED.json`。编译输入来自新生成的 C，原始 ZIP 提供源码、声明索引、对照摘要和许可证。归档仍使用对应快照的 Clang、SDK 头文件、运行时库和系统组件。这里没有从零编写一个等价的 Lean 编译器。

## 重建全部模块

第 55 阶段完成以下全部源构建步骤。对应的[实测摘要](../tests/export/REBUILD-RESULTS.json)覆盖每一个模块的输入和产物清单。官方工具链仅使用隔离的工作副本。

| 构建集合 | 模块 | 汇编中的公开函数标签 | Windows 归档对照 |
| --- | ---: | ---: | --- |
| SDK | 2,890 | 269,773 | ZIP 字节相同 |
| 依赖 | 427 | 30,630 | ZIP 字节相同 |
| Mathlib | 8,803 | 217,338 | ZIP 字节相同 |

同一次 Windows 源构建产生 12,120 个 C 文件。每个文件都能生成与参考相同的汇编、规范化 COFF 和含重定位的反汇编。新静态库有 12,115 个成员和五个独立驱动。以重建的模块文件运行离线测试，19 项命令及 264 个输入通过。

将非 SDK 部分的 55,380 份模块文件逐字节比较。除四份 `.olean.private` 外均相同。对这四组各自读取三个文件分片，按顺序核对常量名称、`ConstantInfo`，并对类型、值（含定理证明和不透明定义）以及递归规则右侧调用 `Expr.equal`。控制用例验证它能识别只有绑定变量名不同的表达式。1,131 条常量全部一致，其中有 967 条定理。测试范围限于内核声明，未比较编译器环境扩展的所有内部字段，也不据此推断缓存差异的成因。

[源码构建](rebuild_mathlib.py)使用重建的 SDK、427 个依赖和 8,803 个 Mathlib 模块的源文本，并从 Mathlib 工作副本读取 ProofWidgets 的 9 个 JavaScript 资源和 2 份检查配置。脚本按固定摘要验证它们。每个模块获得新的 `--setup` 文件，记录包名和选项，不复用指向安装目录的 Lake 路径。用 `--module Mathlib.Data.Bool.Basic` 可先试编该模块与其依赖。完整运行时移除该选项。

```powershell
python -B windows/rebuild_mathlib.py --stage "$r\sdk" --native $native --packages $packages --mathlib $mathlib --widgets "$ml\.lake\packages\proofwidgets\widget\js" --scripts "$ml\scripts" --out "$r\libs" @limits
python -B windows/rebuild_objects.py --stage "$r\libs" --packages $packages @tools --out "$r\pkg-objects" @limits
python -B windows/rebuild_objects.py --stage "$r\libs" --mathlib $mathlib @tools --out "$r\math-objects" @limits
python -B tools/native_archive.py --platform windows --clang-dir $cc --sdk "$r\sdk-objects\LeanSDK-Windows-x64.zip" --packages "$r\pkg-objects\Packages-Windows-x64.zip" --mathlib "$r\math-objects\Mathlib-Windows-x64.zip" --out "$r\Native-All"
```

使用 `--rebuilt` 后，[打包器](offline.py)从两个源码阶段读取模块，逐文件校验并要求输出集合与清单一致。运行程序取自指定的已链接目录，打包时要求输入静态库和运行时摘要匹配。如需重新链接所有命令，把[整合包](COMPLETE.md)中的 `$native` 改成 `"$r\Native-All"`，重新设置 `$common`，在新的 `$b` 目录构建。

```powershell
python -B windows/offline.py --rebuilt --toolchain "$r\sdk" --mathlib "$r\libs" --native "$r\Native-All" --runtime $runtime --build $b --clang-dir $cc --out "$r\Lean-4.39"
python -B tests/export/offline_check.py "$r\Lean-4.39" --report "$r\tests.json"
python -B windows/replay.py --kit "$r\Lean-4.39" --exe "$b\replay\ReplayModules.exe" --modules $modules --case all --verify-inputs --reserve-mib 8192 --out "$r\reports"
python -B windows/compare_replay.py --modules $modules --out "$r\comparison.json" ..\Replay-Reports "$r\reports"
```

最后一行需要事先用另一套离线包生成完整的 `..\Replay-Reports`。[比较器](compare_replay.py)重新检查每组表格、诊断、声明清单和合计，再逐字节比较 15 份输出。输入文件和二进制可以不同，报告必须如实保留它们的原始哈希。

[三轮复核结果](../tests/export/REPLAY-COMPARISON.json)分别来自基线、仅重建 SDK 的版本及重建全部模块的版本。三份程序与三套模块输入各自的摘要在 `reports` 中保留。结果中的 15 个文件完全相同。复验时可在命令末尾依次列出这三个报告目录。统计按模块取并集，不累加六组的重复导入。

### 比较私有缓存和生成报告

`$refKit` 指向从原副本准备的同版离线目录，包含 `OFFLINE.json`。`$r\Lean-4.39` 来自上面的 `--rebuilt`。报告目录用新路径。只用可信且版本匹配的模块文件。

```powershell
python -B windows/compare_modules.py --stage "$r\libs" --reference "$refKit\lib\lean" --out "$r\lib-diff.json"
python -B tests/export/private_check.py --reference $refKit --kit "$r\Lean-4.39" --diff "$r\lib-diff.json" --out "$r\private.json"
python -B tests/export/rebuild_report.py --platform windows --reference $archives --sdk "$r\sdk-objects" `
    --packages "$r\pkg-objects" --mathlib "$r\math-objects" --native "$r\Native-All" --kit "$r\Lean-4.39" `
    --test "$r\tests.json" --diff "$r\lib-diff.json" --private "$r\private.json" --out "$r\REBUILD-RESULTS.json"
```

### 批量编译和 Linux 目标

对 `rebuild_objects.py` 加上 `--llvm "$cc\libLLVM-23.dll" --batch-size 12` 可在 Windows 使用同一套受信任的 Clang 23 和 LLVM。未指定 DLL 时仍可逐模块编译。批量模式从驱动提取编译参数，再分别生成汇编与直接目标文件。不同模块使用不同子目录且保持输入文件名一致。各份汇编独立组装，与直接结果逐字节比较。Windows COFF 只忽略时间戳，ELF64 原样比较。缓存命中也要复核源文件、汇编、目标和反汇编的摘要。启动时内存不足会短暂等待后重试，最多三次，普通编译错误直接报告。

下列命令使用同一批已生成的 C。`--windows-reference` 指明最初用于建源目录的快照，`--sdk` 等选项改用 Linux 的归档。先核对模块集合、包名、`.lean` 和 `.c` 的字节摘要及入口名称，再按目标生成汇编。Linux SDK 另外指定 `LEAN_PLATFORM_TARGET`。开发工具和目标目录须分开。

```powershell
python -B tests/export/batch_objects_check.py
$linux = '..\exports\Linux'
$batch = @('--platform', 'linux', '--llvm', "$cc\libLLVM-23.dll", '--batch-size', '12')
python -B windows/rebuild_objects.py --stage "$r\sdk" --sdk "$linux\LeanSDK-Linux-x64.zip" --windows-reference $sdk @tools @limits @batch --out "$r\linux\sdk"
python -B windows/rebuild_objects.py --stage "$r\libs" --packages "$linux\Packages-Linux-x64.zip" --windows-reference $packages @tools @limits @batch --out "$r\linux\packages"
python -B windows/rebuild_objects.py --stage "$r\libs" --mathlib "$linux\Mathlib-Linux-x64.zip" --windows-reference $mathlib @tools @limits @batch --out "$r\linux\mathlib"
python -B tools/native_archive.py --platform linux --clang-dir $cc --sdk "$r\linux\sdk\LeanSDK-Linux-x64.zip" `
    --packages "$r\linux\packages\Packages-Linux-x64.zip" --mathlib "$r\linux\mathlib\Mathlib-Linux-x64.zip" --out "$r\linux\Native"
python -B tests/export/rebuild_report.py --platform linux --reference $linux --sdk "$r\linux\sdk" `
    --packages "$r\linux\packages" --mathlib "$r\linux\mathlib" --native "$r\linux\Native" --out "$r\linux\REBUILD-RESULTS.json"
```

[本轮 Linux 结果](../tests/export/REBUILD-LINUX.json)记录了三份 ZIP、模块表、静态库与独立入口的校验值。三份 ZIP 都与参考输入相同。接下来可按[完整包复核步骤](../linux/FULL.md#从还原的汇编生成完整包)检查从目标文件还原的汇编是否生成相同的程序。

### 单独复核 SDK

如需为 SDK 阶段单独生成[实测摘要](../tests/export/SDK-RESULTS.json)，先完成基线全库重放和 SDK 验证。该命令还会逐字节比较两轮的控制组和五组 SDK 报告。

```powershell
python -B tests/export/sdk_report.py --modules $modules --baseline ..\Replay-Reports --stage "$r\sdk" --regenerated "$r\sdk-objects" --relinked "$r\isolated-test" --diff "$r\sdk-diff.json" --replay "$r\sdk-replay" --out "$r\SDK-RESULTS.json"
```
