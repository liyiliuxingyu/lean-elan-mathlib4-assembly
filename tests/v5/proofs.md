# 从 Lean 4.39 分片重新检查定理

第 138 阶段新增[显式采用命题外延性的可选模式](PROPEXT.md)。默认模式不变。按名查询时，依赖这一前提的成功返回 4。批量结果在 `--with-propext` 模式下增加 `conditional-propext` 行，并在模块末尾单独计数。下文沿用原有模式的统计。

要在一台没有安装 Lean 的机器上查看真实定理的检查过程，可先试用[第 125 阶段的独立对照实验](CONGRUENCE.md)，再复查[每个库的完整依赖结果](LIBRARY_RESULTS.tsv)。

`lean-v5-check` 为指定的定理建立独立的内核对象，检查声明的类型属于 `Prop`，再检查证明是否具有声明的类型。它与检查 4.19 缓存的 `lean-cache-check` 分开构建。两个程序均链接仓库中的[汇编内核](../../lean4/STANDALONE.md)，运行时不需要官方 Lean。

若想定位一条定理未通过的原因，从第 94 阶段起可在程序名后加 `--explain`。见[诊断说明和六个 Init 模块的对照结果](DIAGNOSTICS.md)。

## 随包示例

Windows 在便携包根目录运行以下命令。成功时返回 0，不打印文字。

```bat
bin\lean-v5-check.exe examples\v5\ChoiceProof.olean ChoiceProof.usesPrivate
bin\lean-v5-check.exe examples\v5\RelationTests.olean RelationTests.transport
bin\lean-v5-check.exe examples\v5\RelationForward.olean chained RelationTests=examples\v5\RelationTests.olean
```

Linux 可以显式传入同样的依赖，也可以自动查找。

```sh
bin/lean-v5-check examples/v5/ChoiceProof.olean ChoiceProof.usesPrivate
LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean chained --lean-path
```

将第一行中的名字换为 `ChoiceProof.usesAssumption` 时程序应返回 1。它依赖未检查的公理。只用 `mathlib-v5 --expr` 看表达式时仍然可以读出这个定理，因为类型与证明都是闭合的表达式。

| 退出码 | 含义 |
| --- | --- |
| 0 | 支持的内核规则接受本次检查 |
| 1 | 未找到、缺少所需声明、超出支持范围，或内核拒绝类型或证明。详见标准错误 |
| 2 | 参数不正确、模块读取失败、分片不完整、版本不符或导入图不合法 |
| 3 | 检查器内部对象释放计数异常 |

## 批量检查

在便携包根目录试用下面的命令。Windows 示例使用显式依赖，Linux 示例从 `LEAN_PATH` 查找依赖。两种写法均适用于两个平台，四条定理都应通过。

```bat
bin\lean-v5-check.exe examples\v5\RelationForward.olean --all RelationTests=examples\v5\RelationTests.olean
```

```sh
LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean --all --lean-path
printf '%s\0' examples/v5/*.olean | bin/lean-v5-check --batch
```

- `--all` 只报告根模块的定理。`--batch` 从标准输入读取以 NUL 结尾的 UTF-8 路径，逐个打开模块，不加载外部依赖。示例通配符会包含依赖其他模块的证明，预期有未通过项。
- 每条标准输出记录用制表符分隔，先给出 `checked`、`unsupported` 或 `rejected`，然后是 `mathlib-v5 --list` 使用的转义名称。每个模块以 `module`、总数、通过数、暂不支持数、拒绝数结束。每项重新建立检查上下文，清理临时对象并核对存活计数。
- 批量模式只有在找到定理且全部通过时才返回 0。没有定理、有暂不支持项或拒绝项时返回 1。遇到输入错误或内部错误时应丢弃该次不完整的输出。暂不支持包括缺少依赖、暂无对应规则和超出上限。拒绝表示当前内核没有接受重建的类型或证明。它们均不能据此判定命题为假。

[复现脚本](proof_corpus.py)生成逐定理的 `PROOFS.tsv`、逐模块的 `COVERAGE.tsv` 和[逐库汇总](PROOF_RESULTS.tsv)。用新的输出目录运行。将 `--toolchain ... --mathlib ...` 换成 `--init-only /copy/lean4/lib/lean` 可只检查六个 Init 模块。

```sh
python3 -B tests/v5/proof_corpus.py --checker build/lean4/lean-v5-check --reader build/mathlib4/mathlib-v5 --toolchain /copy/lean4 --mathlib /copy/mathlib4 --out build/proof-report
```

第 36 阶段使用与[声明及表达式对照](README.md)相同的快照。Windows 上的 `single` 将 12,120 个模块逐一独立检查，585,804 条定理的名字、顺序和模块边界与 Lean 的完整视图逐项吻合。28 条 Lean SDK 定理和 5 条 Mathlib 定理通过，其余 585,771 条暂不支持。对照 Lean 的是记录清单，内核结果由本项目独立给出。

`imports` 对 `Init.Prelude`、`Init.Coe`、`Init.Notation`、`Init.SizeOf`、`Init.Tactics` 和 `Init.Core` 的同一批 662 条定理补齐依赖再测。通过数由 23 增至 56，另有 605 条暂不支持、1 条 `apply_eqRec` 被当前内核拒绝。这 662 条已计入 `single`。两系统的六模块明细、模块统计和汇总文件逐字节一致。每组 SHA-256 按模块名称排序，依次输入模块名的 UTF-8 字节、一个 NUL 和该模块所有逐定理行（含 LF）的原始 SHA-256 摘要，空模块也计入。

第 37 阶段加入[刚性参数的层级等价判断](../core-check/README.md#刚性宇宙层级)后，所有 `single` 记录保持不变。六模块的 `imports` 当时有 56 条通过、606 条暂不支持、0 条拒绝。`apply_eqRec` 的声明类型可以通过，证明体中的构造仍超出实现范围。两平台的六模块报告已重新逐字节比较。

第 41 阶段新增零个或一个无字段构造器的命题消去，以及异构相等的[双索引规则](../core-check/cache.md#普通相等与异构相等的消去)。`single` 下 Lean SDK 通过 30 条，Mathlib 通过 5 条，另有 585,769 条暂不支持。六个 Init 模块单独检查有 25 条通过，补齐依赖后有 118 条通过、544 条暂不支持、0 条拒绝。通过的包括 `eq_of_heq`、`heq_of_eq`、`apply_eqRec`、`HEq.symm` 和 `HEq.trans`。两平台的六模块清单、计数与摘要逐字节一致。

第 44 阶段加入[两个构造器的分支](../core-check/cache.md#两个构造器的分支)。在 Windows 上重新检查全部 12,120 个模块，`single` 下 Lean SDK 通过 40 条，Mathlib 通过 5 条，另有 585,759 条暂不支持，0 条拒绝。六个 Init 模块单独检查通过 35 条，补齐依赖后通过 135 条、527 条暂不支持、0 条拒绝。此前通过的均保留。全库的上游内核复核使用不同的检查程序和依赖范围，结果单独统计。

第 45 阶段加入[见证与依赖字段](../core-check/cache.md#见证与依赖字段)。全库 `single` 中 Lean SDK 通过 43 条，Mathlib 通过 5 条，585,756 条暂不支持，0 条拒绝。六个 Init 模块单独检查通过 38 条，补齐依赖后通过 138 条，524 条暂不支持，0 条拒绝。两种模式新增的三条均为 `Nonempty.elim`、`Classical.ofNonempty._proof_1` 和 `Exists.elim`。这三条不能重复计入总数。

第 46 阶段新增[可判定命题](../core-check/cache.md#可判定命题)。在 Windows 上检查 12,120 个模块的 585,804 条定理，`single` 通过 56 条（Lean SDK 51 条、Mathlib 5 条），另 585,748 条暂不支持，0 条拒绝。六个 Init 模块单独检查通过 46 条，补齐依赖后通过 160 条，502 条暂不支持，0 条拒绝。逐条对照前一版，单模块模式新增 8 条，包括 `Decidable.reflects_decide` 和 `decide_eq_true`。依赖模式新增 22 条，包括 `ite_eq_right` 和 `dite_eq_left`。原有通过项均保留。

第 51 阶段支持[空类型与单元素类型](../core-check/cache.md#空类型与单元素类型)，并复用[同一证明内的名称查找结果](../core-check/cache.md#重复的声明查找)。全库 `single` 通过 60 条（SDK 55 条和 Mathlib 5 条），另有 585,744 条暂不支持，0 条拒绝。六个 Init 模块单独检查通过 50 条，补齐依赖后为 175 条，另有 487 条暂不支持，0 条拒绝。两种模式分别比第 46 阶段增加 4 条和 15 条，所有旧通过项保留。新增项包括 `PUnit.eq_punit`、`PUnit.ext`、`if_pos` 和 `Decidable.byContradiction`。这些数字与使用上游内核的[完整证明复核](../../windows/COMPLETE.md)分开统计。

第 52 阶段支持[单个全称证明字段](../core-check/cache.md#单个全称证明字段)。全库 `single` 的 585,804 条逐条结果不变。在同一组 662 条 Init 定理上，单模块通过 50 条，补齐依赖后通过 185 条，另 477 条暂不支持，0 条拒绝。相比第 51 阶段，补齐依赖后多通过 10 条，无旧通过项丢失。

第 60 阶段增加[乘积与提升类型](../core-check/cache.md#乘积与提升类型)。全库单模块通过 66 条，SDK 61 条、Mathlib 5 条，另有 585,738 条暂不支持，0 条拒绝。新增 6 条是 `PLift`、`ULift`、`PULift` 各自的 `down_up` 和 `up_down`。六个 Init 模块单独通过 56 条，带导入通过 204 条，另 458 条暂不支持，0 条拒绝。带导入新增 19 条，包括 `Prod.eta`、`Prod.map_fst`、`Prod.map_snd`。同一条证明在不同导入配置下的结果不能相加。仅在[本表](PROOF_RESULTS.tsv)给定输入上测量本检查器的覆盖率。

第 67 阶段支持[依赖对与子类型](../core-check/cache.md#依赖对与子类型)。全库单模块通过 68 条，包含 SDK 63 条、Mathlib 5 条，另有 585,736 条暂不支持，0 条拒绝。新增的两条是 `Exists.of_psigma_prop` 和 `Subtype.property`。六个 Init 模块单独通过 58 条，带依赖通过 221 条，另 441 条暂不支持，0 条拒绝。两个配置逐条对比均保留此前的通过项。

第 68 阶段支持[零与后继](../core-check/cache.md#零与后继)。单模块新增 `Init.Prelude` 中的 `Nat.brecOn.eq`，全库通过 69 条，包含 SDK 64 条、Mathlib 5 条。其余 585,735 条暂不支持，0 条拒绝。六个 Init 模块单独通过 59 条，带依赖另可核对 `Init.Core` 中的 `Nat.succ.inj`。带依赖总计 223 条通过，439 条暂不支持，0 条拒绝。逐行对照上一版，未丢失原有通过项。

第 79 阶段支持[可选值、链表与和类型](../core-check/cache.md#可选值、链表与和类型)。全库独立检查 12,120 个模块，77 条通过（SDK 72、Mathlib 5），另 585,727 条暂不支持，0 条拒绝。单模块新增 8 条，包含 `List.brecOn.eq`。六个 Init 模块在单模块模式下通过 67 条。提供完整导入后，六模块的 662 条定理通过 247 条，另 415 条暂不支持，0 条拒绝。新增的 24 条含 `List.cons.inj`、`Option.some.inj` 和 `Sum.nonemptyLeft`。两种设置都保留了上次的通过项，样本存在重叠，应分别统计。

## 带导入的全库检查

第 125 阶段增加[归约前的结构比较](CONGRUENCE.md)。完整导入图中通过 15,077 条，暂不支持 570,727 条，拒绝 0 条。[新增 1,081 条](CONGRUENCE.tsv)，其中 Mathlib 新增 739 条。

第 124 阶段增加[闭合应用的弱头归约缓存](REDUCTIONS.md)。完整导入图中通过 13,996 条，暂不支持 571,808 条，拒绝 0 条。[新增 257 条](REDUCTIONS.tsv)，其中 Mathlib 新增 90 条。

第 117 阶段增加[序关系递归证明检查](HISTORY.md)。完整导入图中通过 13,739 条，暂不支持 572,065 条，拒绝 0 条。[新增 302 条](HISTORY.tsv)，其中 Mathlib 新增 98 条。下文各阶段保留当时的结果。

第 80 阶段首次用完整导入图检查快照，`--library` 通过 4,818 条。第 82 阶段加入[单字段运算与谓词](../core-check/cache.md#单字段运算与谓词)后通过 5,663 条。第 83 阶段加入[双参数单字段结构](../core-check/cache.md#双参数单字段结构)后通过 6,753 条。第 84 阶段加入[三分支枚举与同类型字段](../core-check/cache.md#三分支枚举与同类型字段)后通过 7,131 条。第 86 阶段加入[自然数索引上的证明](../core-check/cache.md#自然数索引上的证明)，在 Windows x64 上对同一份 4.39 开发快照做了三组检查。表中按定理记录计数，包含自动生成的证明。每行单独统计，不能相加。

| 入口 | 模块 | 定理 | 通过 | 暂不支持 | 内核拒绝 |
|---|---:|---:|---:|---:|---:|
| `--batch` 逐模块，不提供导入 | 12,120 | 585,804 | 81 | 585,723 | 0 |
| 从 `Mathlib.olean` 出发的 `--closure` | 11,542 | 581,541 | 7,139 | 574,402 | 0 |
| `--library` 全部已列出的模块，含导入 | 12,120 | 585,804 | 7,169 | 578,635 | 0 |

第 86 阶段的全库结果中，Mathlib 通过 4,348 / 478,189，Lean SDK 通过 2,562 / 99,880，其余七个依赖库合计通过 259 条。按模块和定理名逐行对照，第 84 阶段的 7,131 条全部保留。新增 38 条分布于 14 个模块，SDK 增加 22 条，Mathlib 增加 16 条。例如 `Nat.le_of_eq`、`Nat.succ_le_iff` 和 `PiNat.mem_cylinder_iff`。全库中所有已在 `single` 或六个 `Init` 导入样本里通过的条目都仍通过。单独执行 `--closure`，逐模块比对其全部 581,541 行，名称、顺序和结论与全库对应模块相同。`Mathlib` 入口没有覆盖的 578 个模块中另有 30 条通过。与官方内核重放的范围和可信基础见[对照说明](README.md)。大部分定理仍超出手写内核的支持范围。

在第 86 阶段的单模块与指定导入对照中，单模块通过的 81 条包含 Lean SDK 76 条和 Mathlib 5 条。六个 Init 模块单独检查通过 71 条，提供依赖后通过 260 / 662 条，另 402 条暂不支持。与第 84 阶段比，三种配置都新增 `Nat.le_refl`、`Nat.le_succ` 和 `Nat.le_succ_of_le`。

### 第 95 阶段的完整导入图

同一快照的 12,120 个模块包含 585,804 条定理。第 94 阶段逐条复现了第 86 阶段的判断。第 95 阶段支持[小自然数](SMALL_NAT.md)、受限的布尔元数据、`OfNat` 与 `SizeOf` 形状的结构，以及单构造器记录的部分归约。

| 检查范围 | 通过 | 暂不支持 | 拒绝 | 新增通过 |
|---|---:|---:|---:|---:|
| Mathlib | 5,674 | 472,515 | 0 | 1,326 |
| Lean SDK | 3,509 | 96,371 | 0 | 947 |
| 其余七个依赖库 | 362 | 7,373 | 0 | 103 |
| 全库 | 9,545 | 576,259 | 0 | 2,376 |

[逐库结果和摘要](LIBRARY_RESULTS.tsv)按模块与定理顺序核对，保留了此前通过的全部 7,169 条。新增通过项中有 1,580 条此前首先遇到 `OfNat`，548 条首先遇到 `SizeOf`，202 条停在元数据，46 条停在自然数字面量。首次停止位置只能说明当时遇到的第一个障碍。汇编检查器仍只支持上游内核的一部分。

[单模块和指定依赖结果](PROOF_RESULTS.tsv)中，全库独立检查通过 90 条，其中 Lean SDK 85 条、Mathlib 5 条。六个 Init 模块的 662 条中，单独检查通过 80 条，带导入通过 283 条。两种配置下通过的定理，在完整导入图中也都通过。

### 第 96 阶段的两条输入路径

[二进制输入](PACKED_LIBRARY.md)复用完全相同的检查规则。Windows 上的汇编程序将 12,120 个模块的 36,354 个分片写入一个流，正文合计 8,165,206,192 字节，加上名字与格式字段共 8,166,129,705 字节。整合包内分片与已安装分片分别生成的完整流 SHA-256 均为 `900bcf48437ea91d4797f9d68cbaff82cff7e31ee27774019b91a80c8db3122d`。

把流送入 `--explain --packed-library`，与直接从同一批模块生成的 `--explain --library --lean-path` 报告比较，输出均为 `0c24211a95b3754fb8206ec10149ed1589582010ae4e50e379e3945490bdf794`（SHA-256）。[逐库结果](LIBRARY_RESULTS.tsv)和[单模块、指定导入结果](PROOF_RESULTS.tsv)沿用第 95 阶段的值。跨平台逐字节对照另用三组样本，分别请求 1、32、6 个模块，连同依赖共 3、32、6 个模块。

### 复验导入图

在 Windows 便携包的 cmd 窗口中可用以下命令复现小样本。`Win7-Test.cmd` 会把两份输出与随包的参考文件逐字节比对。Linux 打包时使用 `V5_PROOFS` 就可以执行下面的 Linux 样例。

```bat
set "LEAN_PATH=examples\v5"
bin\lean-v5-check.exe examples\v5\CacheImportRoot.olean --closure --lean-path
bin\lean-v5-check.exe --library --lean-path < examples\v5\modules.nul
```

```sh
printf 'RelationForward\000' | LEAN_PATH=examples/v5 bin/lean-v5-check --library --lean-path
LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean --closure --lean-path
```

- `--library` 的标准输入是 UTF-8 点分模块名，每个名字后有一个零字节，包括最后一个。不写文件扩展名、换行或 BOM。列表必须非空且不重复。先载入列表及传递依赖，按输入顺序只报告列出的模块。`--closure` 从一个文件出发，按首次发现的顺序报告所有可达模块。两种模式都要求 `--lean-path` 和非空的 `LEAN_PATH`。Windows 用分号分隔目录，Linux 用冒号。
- 每个模块先输出 `unit`、从零开始的编号和相对路径，字段以制表符分隔。`--closure` 以 `-` 标记根文件。接下来的定理行、`module` 汇总行及退出码与 `--all` 一致。没有定理的模块也保留汇总行。Linux 的第二个例子会遇到两个故意未支持的依赖，预期退出码为 1。
- [导入图](../../lean4/cache-dag.inc)使用显式栈做深度优先搜索，先排除环，再按后序合并依赖位图。[名称索引](../../lean4/cache-names.inc)只共享只读元数据。候选必须在当前声明的导入范围内。同模块还要比较对象身份，跨模块重新检查完整的名称组件。散列冲突或相同的映射地址不能代替名称检查。查询语法无法还原的反斜线转义在跨模块处保守地返回暂不支持。每个定理仍独立重建环境和证明。

在仓库根目录用4.39 工具链及 Mathlib 的工作副本复验。第一条命令生成对照结果，第二条用独立的 `mathlib-v5 --batch-list` 校验每个模块的边界、定理名、顺序和数量，并与固定快照的摘要比对。已有 `build/proof-report` 时可跳过第一条。对其他受支持的快照可省去 `--check`，生成新结果。完整检查会同时映射大量模块，内存不足时可先对 `--init-only /copy/lean4/lib/lean` 运行两个脚本，省去 `--toolchain`、`--mathlib` 和全库摘要比对。

```sh
python3 -B tests/v5/proof_corpus.py --checker build/lean4/lean-v5-check --reader build/mathlib4/mathlib-v5 --toolchain /copy/lean4 --mathlib /copy/mathlib4 --out build/proof-report
python3 -B tests/v5/library.py --checker build/lean4/lean-v5-check --reader build/mathlib4/mathlib-v5 --toolchain /copy/lean4 --mathlib /copy/mathlib4 --require build/proof-report/PROOFS.tsv --check tests/v5/LIBRARY_RESULTS.tsv --out build/library-report
python3 -B tests/v5/library_check.py build/lean4/lean-v5-check --deep --sdk-lib /copy/lean4/lib/lean
```

[导入回归测试](library_check.py)覆盖 1,050 层导入链、跨缓冲区清单、环、菱形依赖、同名冲突、导入隔离、错误证明及 `Option.pbind_map`。调试构建可单独为 `cache-v5.o` 传入 `--defsym CACHE_LINEAR=1` 强制线性查找，或用 `--defsym CACHE_NAME_BITS=0 --defsym CACHE_INDEX_REQUIRED=1` 将索引压到一个桶并要求实际使用。给 `core-check.o` 传入 `--defsym CACHE_CHECK_VISITS=1` 后用 `library_check.py CHECKER --budget` 复核预算不足的分类。这些设置仅用于测试。

## 读取与验证的范围

- 版本与分片规则见 [v5 模块](README.md)。[适配层](../../lean4/cache-v5.inc)为每个模块保存一至三个独立的只读映射。读取时按当前模块的区域表检查地址、对齐、文件头和本次访问长度，随后才将文件里的地址换算成本进程的指针。不会将三个文件按字节简单拼接。旧式单文件也必须符合固定的 v5 版本和布局。`.ltar` 和 v2 缓存不进入该入口。
- [共享检查路径](../../lean4/cache-check.s)将受支持的表达式和层级重建为独立对象，按声明验证引用的定理与安全定义。核对命题结构的字段、构造器和投影，以及具有同一形状的索引自反关系、构造器和消去规则。v5 的绑定表达式、let 和声明记录使用各自的精确长度，并检查对应版本的消去与投影标记。
- 可显式提供最多 31 个 `模块名=文件` 参数。仅能从导入图可达的模块解析外部引用。`--lean-path` 通过 `LEAN_PATH` 查找依赖，最多载入 16,384 个模块，包含根模块。导入图用于判定可达性，未复现官方命名空间解析、访问权限、元编程和全部模块语义。遇到缺少的导入、导入环或重名候选时可能失败。请使用来源可信、版本一致且读取期间保持不变的缓存。
- 查找声明使用旧检查器的点分名字语法，最多 64 个组件。`mathlib-v5` 的全部转义形式并未扩展到此命令。每次检查有表达式深度、展开数量、名称扫描与内核资源上限。一般递归归纳类型、任意消去器、完整算术与所有 Mathlib 证明尚未支持。检查失败不能直接推导命题为假。
- [声明表与表达式图统计](README.md)只说明读取覆盖。测试中的 127 次成功包含同一证明在不同依赖配置下的复验，不作为独立定理覆盖数。

## 复验

只使用已复制的工具链。Windows 的 `--nightly` 打包选项会单独在 `examples\v5` 下准备 32 个缓存示例，避免与 4.19 缓存重名。Linux 可用生成好的样例打包。以下命令在仓库根目录运行。

```sh
python3 -B tests/v5/proof_fixtures.py --toolchain /copy/lean4 --out build/proofs-v5
python3 -B tests/v5/proofs.py build/lean4/lean-v5-check build/mathlib4/mathlib-v5 --prepared build/proofs-v5 --sdk-lib /copy/lean4/lib/lean
make -C linux package V5_PROOFS="$PWD/build/proofs-v5"
```

```powershell
python -B tests/v5/proofs.py build/windows/bin/lean-v5-check.exe build/windows/bin/mathlib-v5.exe --toolchain ../dev/tc
```

[样例生成器](proof_fixtures.py)复用原有关系、结构与导入测试的 Lean 源码，增加 `module` 和公开导入，并将空前导环境中的 `ident` 标为 `noncomputable` 以免依赖代码生成用的 `lcAny`。测试只检查其定义体。另含[私有定理与两种不同类型的选择证明](ChoiceProof.lean)、单文件样本和跨三个分片的构造样例。

[测试程序](proofs.py)在 Windows x64 和 Linux x86-64 上各执行 245 项单条检查，含 127 次通过、109 次拒绝或超出范围、9 次输入错误。另有 22 次批量调用。91 项独立改动覆盖互换闭合证明、替换构造器、删改规则、混用两个归纳族的索引数、伪造分配长度和更换束缚变量等。改坏的文件只交给汇编程序。测试使用 `--sdk-lib` 额外验证了 `Init.Prelude`、`Init.Core` 和 `Init.Data.Nat.Basic` 的 38 条真实定理。`recSubsingleton` 用于回归测试可判定命题的消去。

### 第 97 阶段 · [三个类型参数的二元运算](HETEROGENEOUS.md)

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,541 条**，其中 Mathlib 6,554 条。比上一阶段新增 996 条，保留了之前通过的 9,545 条。暂不支持 575,263 条，拒绝 0 条。之前的首次停止位置包含 `HAdd` 307 条、`HMul` 293 条、`HSMul` 141 条。找到对应声明后，仍要逐一核对实际证明。

全库单独检查模块时通过 92 条，其中 Lean SDK 87 条、Mathlib 5 条。六个 Init 模块共 662 条，单独检查通过 82 条，带导入通过 299 条。这两组已通过的证明在完整导入图中也都通过。

### 第 98 阶段 · [带固定输入类型的转换和运算](DATA_FIELDS.md)

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,696 条**，其中 Mathlib 6,639 条。比上一阶段新增 155 条，保留了之前通过的 10,541 条。暂不支持 575,108 条，拒绝 0 条。此前有 126 条首先停在 `NatCast`，另有 29 条停在 `NatPow`、`NSMul`、`NPow`、`IntCast`、`ZPow` 和 `ZSMul`。

全库单独检查模块时通过 92 条，其中 Lean SDK 87 条、Mathlib 5 条。六个 Init 模块共 662 条，单独检查通过 82 条，带导入通过 299 条。这两组已通过的证明在完整导入图中也都通过。

### 第 99 阶段 · [带上界证明的记录](BOUNDED.md)

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,876 条**，其中 Mathlib 6,724 条。比上一阶段新增 180 条，保留了之前通过的 10,696 条。暂不支持 574,928 条，拒绝 0 条。新增通过的 180 条定理此前都首先停在 `Fin` 的声明。

全库单独检查模块时通过 95 条，其中 Lean SDK 90 条、Mathlib 5 条。六个 Init 模块共 662 条，单独检查通过 85 条，带导入通过 305 条。这两组已通过的证明在完整导入图中也都通过。

### 第 100 阶段 · [根据构造器判断命题的索引](INDEXED.md)

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,882 条**，其中 Mathlib 6,724 条。比上一阶段新增 6 条，保留了之前通过的 10,876 条。暂不支持 574,922 条，拒绝 0 条。新增通过的 6 条都来自 Lean SDK，此前首次停在 `Int.NonNeg`。

全库单独检查模块时通过 95 条，其中 Lean SDK 90 条、Mathlib 5 条。六个 Init 模块共 662 条，单独检查通过 85 条，带导入通过 305 条。这两组已通过的证明在完整导入图中也都通过。

### 第 110 阶段 · [带绑定环境的类型推导](SCOPED.md)

同一表达式在不同环境中的类型可能不同。新表检查至多四个相关绑定的类型及其依赖，保留未改变的应用，另扩展封闭表达式表。[49 条新增定理](SCOPED.tsv)分布在 34 个模块中。完整导入图通过 13,218 条，其中 Mathlib 7,928 条。暂不支持 572,586 条，拒绝 0 条。单独检查每个模块仍通过 97 条。

### 第 108 阶段 · [封闭表达式的类型推导](INFERRED.md)

同一次编号内核检查中可以复用封闭表达式的推导结果。对单条定理和完整导入图使用相同的名称索引。[431 条新增定理](INFERRED.tsv)分布在 195 个模块中。完整导入图通过 13,169 条，暂不支持 572,635 条，拒绝 0 条。单独检查每个模块仍通过 97 条。

### 第 106 阶段 · [复用父声明内的已验证结果](SHARED.md)

在 12,120 个模块、585,804 条定理中，通过 12,738 条，暂不支持 573,066 条，拒绝 0 条。其中 Mathlib 通过 7,682 条。所有原先通过的定理都保留，新增 Lean SDK 160 条、Mathlib 159 条、Batteries 1 条。每个根模块单独处理时通过 97 条。六个 Init 模块的 662 条定理，单独处理通过 87 条，带导入通过 317 条。

### 第 101 阶段 · [减少重复检查，保留引用深度限制](RIGID.md)

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **12,418 条**，其中 Mathlib 7,523 条。比上一阶段新增 1,536 条，保留了之前通过的 10,882 条。暂不支持 573,386 条，拒绝 0 条。新增项中，Mathlib 799 条、Lean SDK 659 条、Batteries 78 条。

全库单独检查模块时通过 97 条，其中 Lean SDK 92 条、Mathlib 5 条。六个 Init 模块共 662 条，单独检查通过 87 条，带导入通过 316 条。这两组已通过的证明在完整导入图中也都通过。
