# 全库检查记录和汇编复验

[实测数据](../tests/v5/scan/results.json) · [历史与文件摘要](../tests/v5/scan/history.json) · [汇编入口](../lean4/lean-proof-scan.s) · [记录核对](../lean4/proof-scan.inc) · [重建程序](../tests/v5/scan/verify_history.py)

## 从一条定理开始

在本地解压 `LeanAsm-Proof-Scan.zip`，打开里面的 `Index.html`，输入 `386682`。这是模块 `Mathlib.GroupTheory.GroupAction.Hom` 里的 `MulActionHom.mk.inj`，编号从 0 开始。以下命令都在包的内层目录执行。Windows 用命令提示符。

```bat
Windows\lean-proof-scan.exe 386682 < Review.bin
Win7-Test.cmd --batch
```

```sh
./Linux/lean-proof-scan 386682 < Review.bin
sh Linux.sh
```

第 158 和 159 阶段的检查器在内核中误拒了这条定理。其展开深度为 273，超出了八位深度字段的精确范围。第 164 阶段改用[有界的饱和深度检查](DEPTH.md)后严格通过。官方 Lean 的记录里也没有公理依赖。另可试编号 1 的 `apply_ite` 和编号 10 的 `Classical.decide_not`，观察两种公理的差别。

## 五次扫描的结果

这五版汇编检查器读取同一版 Lean 4.39.0-nightly-2026-12-19 的模块。每次都保留严格模式、允许 `propext` 的模式及其打包输入结果。数据按模块、声明名和原有顺序对齐。表中四种结果互斥，后两项是在允许 `propext` 后仍然存在的情况。

| 阶段 | 严格通过 | 仅需 propext | 暂不支持 | 检查器拒绝 | 自上个检查点新增通过 |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 155 | 15,163 | 12,787 | 557,854 | 0 | 基线 |
| 157 | 23,825 | 23,243 | 538,736 | 0 | 19,118 |
| 158 | 26,402 | 24,524 | 534,875 | 3 | 3,858 |
| 159 | 38,065 | 31,849 | 515,883 | 7 | 18,988 |
| 164 | 38,077 | 31,858 | 515,869 | 0 | 21 |

每版共有 12,120 个模块和 585,804 条声明。五份打包输入的输出分别与同版直接读取模块的输出逐字节相同。基线后新增 41,985 条，每条都另起进程按名称查询。原来通过的结果没有丢失，也没有从严格通过降为依赖公理。第 164 阶段的 21 条新增包括 7 条旧版误拒、5 条此前暂不支持的严格结果和另外 9 条只需 `propext` 的结果。

最后一版单独运行严格模式时，38,077 条通过，547,727 条暂不支持。允许 `propext` 后，在 Mathlib 自身的 478,189 条声明里，28,869 条严格通过，23,573 条仅需 `propext`，425,747 条暂不支持。其余模块来自 Lean 和依赖包。

## 独立检查和信任范围

1. 汇编内核读入编译后的 Lean 模块，按所选公理策略检查类型和证明。各阶段都有能力和资源边界，暂不支持不能用来判断命题真假。
2. 对通过的 69,935 条，分别核对官方 Lean 在 Mathlib、Lake、LeanIR、LeanChecker、LeanExport 和 Leanc 导入组上导出的公理依赖。相同定理可在不同导入组出现，组间记录必须一致。逐条去重后无缺项、无公理差异。这一步检查依赖集合，无法单独证明整个内核正确。
3. `lean-proof-scan` 是另一个 x86-64 程序。它交叉检查已经产生的两份汇编报告和通过项的官方记录。查询时也必须读完所有行，后续数据损坏会阻止输出。它不加载证明，也不会接受 `rejected` 作为有效的最终结果。
4. 页面直接使用核对后生成的声明表。每条记录可以追溯所在模块、当前结果、首次通过的检查点及历史误拒。页面在本地查询，不会调用可执行文件。

在暂不支持的声明中，常见的首个停点包括归纳类型 202,186 条、商类型 111,262 条、表达式规模限制 104,812 条。去掉第一个障碍后还可能遇到其他限制。不能将这些数直接当作下一次改进会通过的数量。

## 自测时会真的检查什么

自测用包内的第 164 阶段汇编程序 `lean-v5-depth` 读取三个根模块及其依赖，共 55 个模块的原始分片。根模块为 `Init.BinderNameHint`、`Init.ByCases`、`Init.Classical`。总计 56 条声明，其中 12 条严格通过，2 条只需 `propext`，其余 42 条停在 `Classical.choice`。两种策略的每一行都和全库表中的对应行比较。三条根模块的序号重排为 0 到 2。

```sh
./Linux/lean-v5-depth --explain --packed-library < Example/Examples.bin
./Linux/lean-v5-depth --with-propext --packed-library < Example/Examples.bin
```

在这组数据中两条命令都预期返回 1，因为存在未支持的声明。自测脚本要求标准错误为空并逐字节比较输出，完整自测通过时返回 0。Windows 7 SP1 x64 的 4 个可执行文件完成导入表和版本的静态检查，实际执行记录来自现代 Windows x64。Linux 使用不挂载宿主磁盘的隔离虚拟机。两个系统还核对了汇编读表工具的 COFF、ELF 和还原后的对象。

## 重建读表程序和历史报告

下面的命令在源码仓库运行，需要 Python 3.11 或更新版本。构建程序另需 GNU binutils。Windows 用 MinGW-w64，测试程序名加 `.exe`。可传 `--view` 和查看器路径，经由 `.field64` 恢复目标再链接。测试包含同槽名称碰撞、重复声明、UTF-8、越界编号、截短、错误公理和末尾计数不一致等情况。

```sh
python3 -B tests/v5/scan/build.py Build
python3 -B tests/v5/scan/test_scan.py Build/lean-proof-scan
python3 -B tests/v5/scan/verify_history.py LeanAsm-Proof-Tables-170.zip Verified
python3 -B tests/v5/scan/render.py Verified Index.html
Build/lean-proof-scan < Verified/Review.bin
```

本地 `LeanAsm-Proof-Tables-170.zip` 保存 26 份输入，包括模块索引、五版的三种输出、四版新增的单独查询记录和六份官方 Lean 导出。复验先检查压缩包及各成员的 SHA-256，直接在压缩包里读取，不向任意成员路径写入。使用全新的输出目录。生成的 `Review.bin` 包含最后一版两份策略输出和按声明顺序整理的官方记录。重跑全部原始证明另需完整模块库和相应检查器，参见[打包输入说明](../tests/v5/PACKED_LIBRARY.md)。

## 原生读取格式

`Review.bin` 以 ASCII 的 `LPR1` 开始，跟随三个小端无符号 32 位字节数，正文依次为允许 `propext` 的结果、严格结果、通过项的官方记录。三个表均是以 LF 结尾的 TSV。输入最多 128 MiB，每行最多 4,096 字节。模块和声明用独立的 65,536 槽表，碰撞时比较原始名称，线性探测最多 1,024 次。达到限制会拒绝输入。汇编程序对名字逐字节比较，不做 Unicode 规范化。

输入完整时返回 0，命令行错误返回 2，读写失败返回 3，报告不一致或不符合格式返回 4，输入过大返回 5，编号越界返回 6。请用可信版本的摘要另行校验文件来源。
