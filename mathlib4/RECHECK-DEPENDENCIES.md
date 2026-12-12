# 按需复核依赖 Mathlib 的新增证明

[全库对照](replay-kernel-oracle.md)先将每条汇编通过的证明交给只导入 `Init` 的 Lean 4.19.0 内核。内核遇到未知常量时会在增量清单中标为 `deferred`。复核这些条目时，使用同一个[驱动程序](replay-closure-oracle.py)的 `--changes` 模式。

## 一次复核整份存储证明清单

在仓库根目录运行以下命令。需要官方 Lean 4.19.0、leantar 0.1.15、GNU Make、Binutils、Python 3、固定版归档和足够的临时磁盘空间。

```bash
cache=/absolute/path/to/archives
toolchain=/absolute/path/to/lean-4.19.0-linux
leantar=/absolute/path/to/leantar
make -C mathlib4 test-replay-closure-kernel FULL_CORPUS="$cache" \
  LEAN="$toolchain/bin/lean" LEANTAR="$leantar" FULL_JOBS=4 KERNEL_MODULE_BATCH=800
```

目标先从 `Mathlib` 开始直接重放，再逐批用 leantar 解包并对照原始模块。第一轮只将 59 条经典判定放入参考清单，使每条通过重放的证明都产生复核请求。此时输出中的 `new` 指相对这份临时参考清单新增。第二轮按需恢复所有缺少常量的模块及其依赖，逐条提交原始类型和证明。任一步骤不一致都会导致测试失败。该命令不会改写仓库清单。若只需比对直接重放、解包后的重放、声明序号和 Init 分类，可以改用 `test-replay-closure-full`。

`FULL_JOBS` 控制第一轮并行度，`KERNEL_MODULE_BATCH` 控制第二轮每批根模块上限，默认 64。上例将本次 784 个外部复核根合并到一批。有内存压力时可减小批次，代价是重复解包和加载共享依赖。临时文件会在测试退出时清理。[本阶段实测](replay-kernel-oracle.md)

## 复核增量

使用上一条 `--rows` 命令输出的五列 `changes.tsv`，每行依次为模块、变化类别、当前分类、定理全名和 Init 结果。可传完整增量，也可截取其中几行。先确认生成增量的命令已成功退出。复核程序只处理所给文件的 `deferred` 行。

从仓库根目录运行，指定真实归档、官方工具链和增量文件。此步无需 Mathlib 源码、Lake 工作区或 leantar。

```bash
set -eu
cache=/absolute/path/to/archives
toolchain=/absolute/path/to/lean-4.19.0-linux
changes=/absolute/path/to/changes.tsv
reader="$PWD/build/mathlib4/mathlib-ltar"
make
python3 -B mathlib4/replay-closure-oracle.py \
  --lean "$toolchain/bin/lean" --ltar "$reader" --archives "$cache" \
  --changes "$changes" > checked.tsv
```

全部批次成功后，程序按字节序输出三列 TSV，依次为模块、定理全名、`accepted`。没有待复核行时输出为空。进度写到标准错误。可以在 Bash 中逐项比较请求和实际结果。

```bash
awk -F '\t' '$5 == "deferred" {print $1 "\t" $4 "\taccepted"}' "$changes" \
  | LC_ALL=C sort | cmp - checked.tsv
```

默认每批恢复一个源模块及其传递依赖。同一模块中的全部请求共用一个环境。可用 `--batch-size 8` 将按模块名排序后的最多八个根合并，减少共同依赖的重复恢复。各批依次运行，上一批的内核进程退出、临时目录删除后才开始下一批。可通过 `TMPDIR` 选择临时目录所在的文件系统。磁盘需求取决于单批所有根的导入闭包，即便只指定一个根也可能需要较大空间。以第二十阶段的 `Mathlib.Data.Finset.Defs` 为例，复核 `Finset.forall_coe` 时只需恢复 468 个模块，约 255 MiB。

## 验证范围

1. 驱动检查五列格式、重复项和模块清单。封闭记录出现 `deferred` 会导致失败。[汇编恢复器](CACHE-CLOSURE.md)核验使用的归档摘要、核心模块版本和依赖闭包。
2. [Lean 程序](ReplayClosureOracle.lean)把模块搜索路径限定在官方核心库和本批恢复出的目录，按信任级别零导入源模块及其依赖。程序从每个源模块原始的 `ModuleData` 中按完整转义名称查找定理，核对声明名称数组。这样可以避免从合并后的环境取到其他模块的同名副本。
3. 程序排除声明类型或证明直接引用原声明的情形，并检查新名称没有冲突。每次保留原宇宙参数、类型和证明，替换名称与 `all` 列表，将新声明交给 `Environment.addDeclCore env 0 decl none true`。扩展环境立即丢弃。找不到定理、匹配不唯一、仍有未知常量或内核拒绝时均退出失败。
4. 此检查假定所导入的模块可用，只复验指定的存储证明。若希望从直接导入开始重新检查源模块中的全部声明，可使用[整模块检查器](replay-cache-modules.py)。复核结果不会更改汇编分类或覆盖仓库中的结果清单。

## 回归测试

```bash
bash mathlib4/recheck-dependencies-test.sh "$reader" "$cache" "$toolchain/bin/lean"
```

测试使用真实缓存，在单根和双根批次中复验三条证明，核对首批成功而后续失败时不会输出部分成功记录，并测试重复请求、分类冲突及空任务。另在隔离临时目录中生成四个无效的定理声明，检查类型自引用、证明自引用、错误证明及未知常量都会失败。
