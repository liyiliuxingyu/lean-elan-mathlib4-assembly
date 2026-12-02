# 直接检查缓存里的证明

这三个入口读取固定版本 Lean 4.19.0 的定理声明。从归档或全库索引读取时，程序在内存中解码对应模块。运行程序只需 Linux x86-64；复现上游对照另需官方 Lean 和 leantar。

```sh
build/mathlib4/mathlib-olean --replay Defs.olean Equiv.ofIff._proof_20
build/mathlib4/mathlib-ltar --replay Defs.ltar Equiv.ofIff._proof_20
build/mathlib4/mathlib-catalog replay mathlib.idx Equiv.ofIff._proof_20
build/mathlib4/mathlib-catalog decide-prop mathlib.idx peirce
```

前三条命令分别适用于原始模块、含有该模块的归档、以及已包含归档的索引。示例中的 `Defs` 属于 `Mathlib.Logic.Equiv.Defs`，`peirce` 来自 `Mathlib.Logic.Basic`。每行输出一个状态和一个输入名称，用制表符分隔。

| 命令和状态 | 实际检查 |
| --- | --- |
| `replay` 的 `verified-closed` | 汇编程序直接读目标类型和存储的证明。它检查封闭命题的构造及绑定变量作用域，再按固定版本 Init 的常量签名与受支持的逻辑规则检查证明项。用到命题外延时依赖上游的 `propext` 公理。 |
| `replay` 的 `verified-relative` | 在声明类型已经良构、固定版本核心常量具有上游签名的前提下，存储的证明项符合受支持规则。声明本身可能引用其他模块。 |
| `replay` 的 `unverified` | 存储的证明未通过当前规则。完整内核可以接受其中的证明。 |
| `decide-prop` 的 `classical-tautology` | 程序单独分析命题，在支持的封闭命题逻辑片段内验证其在经典二值语义下恒真。该命令只使用声明类型。 |
| `decide-prop` 的 `not-established` | 可能是公式不恒真、超出语法或计算预算。 |

文件入口使用 `--decide-prop`，索引入口使用 `decide-prop`。多个名称按输入顺序输出，保留重复项。全部查询成功时退出码为 0；遇到缺失名称、未验证或未判定的命题时继续处理，最终返回 1。命令用法错误、给出非定理名称或读取到无法处理的损坏记录时返回 2。

## 全库实测

对固定版本 Mathlib 的 319,670 条已发布定理记录，按模块分别计数得到下表。

| 检查 | 通过 | 其余 |
| --- | ---: | ---: |
| 重放存储的证明项 | 2,245 条同时验证了封闭命题类型，4,346 条基于给定声明类型通过 | 313,079 条未验证 |
| 单独判定声明在经典命题逻辑下恒真 | 59 条 | 319,611 条未判定 |

两种检查均通过的两条记录来自 `Mathlib.Logic.Equiv.Defs`，名称为 `Equiv.ofIff._proof_20` 和 `Equiv.ofIff._proof_22`。例如前者的证明在 `h : P ↔ Q` 和 `x : P` 的上下文中，先用 `h.mp` 得到 `Q`，再用 `h.mpr` 得到目标 `P`。第十一阶段加入的例子有 `finprod_mem_eq_prod_filter._proof_3`，其类型是两个合取命题交换次序后的等式。它的缓存证明使用 `and_comm` 给出双向蕴含，再用 `propext` 得到命题相等。59 条中还包括 `Mathlib.Logic.Basic` 的皮尔士律 `peirce`。

第十一阶段与第十阶段逐模块、逐名称比较，新增 939 条存储证明通过，其中 811 条连同声明类型通过，128 条以给定类型为前提通过。另有 8 条已通过证明重放的声明在本阶段获得了封闭类型检查。新增覆盖中，810 条依赖对四个 Init 引理签名的识别，另外 129 条由其余新增证明规则覆盖。声明属于某模块时，含 `_proof_` 的名称也按实际缓存记录计数。

第十二阶段新增 1,719 条存储证明通过，分布于 828 个模块。其中 1,207 条同时验证了命题类型，512 条以给定类型为前提通过。另有 26 条上一阶段已完成证明重放的记录，在本阶段也完成了声明类型检查。单独检查声明类型时，3,774 条落在当前支持的语法范围内，均用官方 Lean 在仅导入 Init 的环境中复核为 `Prop`。其中 2,054 条的存储证明也通过。[类型规则、宇宙参数与复现](statement11.md)

第十四阶段新增 619 条存储证明通过，涉及 388 个模块。逐模块、逐名比较与第十三阶段的全部结果，新增 191 条封闭命题通过和 428 条基于给定类型通过，此前已通过的记录均保持原分类。[规则、边界和逐类计数](RULES14.md)

## 官方内核复核

对重放成功的声明，官方 Lean 4.19.0 可以从已解包缓存中取出原有的宇宙参数、类型和证明项，换一个新定理名后提交给内核。这样检查的是原始类型和证明；单纯在环境中查询已有定理不足以完成这一步。每项检查后丢弃扩展环境，后续检查不会使用刚添加的新名称。

第十二阶段在仅导入 `Init` 的环境中，全部 2,054 条 `verified-closed` 声明通过。3,918 条 `verified-relative` 声明中有 614 条也通过，余下的 3,304 条引用了此环境缺少的常量。[Init 内核对照工具](replay-kernel-oracle.md)

第十二阶段在装有固定版本 Mathlib 及依赖的环境中，官方内核接受了来自 1,690 个模块的全部 5,972 项原始声明类型和证明。可从项目根目录复现。脚本使用官方 `leanc` 将复核程序编译成原生可执行文件，每检查完 128 个模块向标准错误报告一次进度。该测试依赖已导入的原模块和依赖声明，检查前排除存储的类型或值直接引用原定理自身的情形。

```sh
LEAN=/path/to/lean-4.19.0-linux/bin/lean sh mathlib4/replay-mathlib-kernel.sh \
    mathlib4/proof-results.tsv /path/to/mathlib4-v4.19.0
```

## 证明规则

检查器逐层匹配声明中的全称量词与证明中的 lambda，比较同一上下文中的定义域。检查局部假设时按绑定深度提升 de Bruijn 下标，进入内部绑定子时调整截断位置。它还可核对一个局部函数用于一个局部假设的情形，其中函数输入与非依赖输出是支持的原子类型。

终结规则识别 `True.intro`、`Eq.refl`、`rfl`、`Iff.refl`、`Iff.rfl`、`And.intro`、`Or.inl`、`Or.inr`，以及从局部矛盾推出目标命题的 `False.elim.{0}`。对 `Iff.mp` 和 `Iff.mpr`，检查器核对局部等价假设的两侧、方向和输入证明。对合取验证两个证明分支，对析取验证所选的分支。它核对构造器名称的分量、参数数目和宇宙参数。多个参数要求指向同一已存储的表达式；不同存储节点之间的定义等价、一般归约、任意递归子和依赖类型转换均超出此实现。每次重放最多使用 128 个绑定变量槽和 4,096 步工作预算。[证明重放汇编](replay.s) · [独立的封闭命题类型检查](replay_statement.s)

第十一阶段还核对 `Eq.symm`、`Eq.trans`、合取投影、双条件构造、命题上的 `id` 及 `propext`。对 `and_comm`、`and_assoc`、`eq_comm`、`eq_self_iff_true` 逐一匹配固定签名、参数、宇宙和目标。汇编程序对这四个上游引理使用已知签名；本阶段对照另外确认其在固定版本 Init 中的类型与公理依赖。[精确签名与信任范围](RULES11.md)

第十二阶段增加了 `Or.elim` 和 11 个固定版本 Init 双条件引理的签名匹配，包括 `exists_prop`、`and_imp`、`not_and` 和 `not_or`。在全库重放中，`exists_prop` 独立贡献 511 条新增通过记录，`and_imp` 贡献 337 条。[各引理签名、信任范围与控制案例](RULES12.md)

`decide-prop` 支持 True、False、Not、And、Or、Iff、命题量化及不依赖证明值的蕴含。先完整解析公式，再对命题变量枚举真假赋值。此结果以经典逻辑为基础。对全库命中的 59 项，汇编程序现在可以导出可供 Lean 内核独立复验的新证明。[生成命令和内核复核](PROP-CERTIFICATE.md) · [判定语义与限制](PROP-DECIDE.md) · [判定器汇编](prop_decide.s)

## 全库复现

按[全库清单](CATALOG-FULL.md)取得 6,306 份归档后执行。测试从官方程序解包的模块中取得定理名，逐一比较原始模块、归档和索引的分类输出及退出码。同名声明按模块分别计数，索引按既有优先规则返回命中的记录。

```sh
make -C mathlib4 test-catalog-full-corpus FULL_CORPUS="$cache" FULL_JOBS=8 FULL_REPLAY=1 \
    LEAN=/path/to/lean-4.19.0-linux/bin/lean LEANTAR=/path/to/leantar
```

[成功结果清单](proof-results.tsv)每行依次为模块名、检查方法的结果、规范查询名称，按字节顺序排序。同一声明可以分别得到证明重放和经典逻辑判定两种结果。

第十四阶段新增的 619 条类型与证明均已由官方 Lean 4.19.0 重新检查。569 条只需 Init，另外 50 条使用 38 个源模块及其依赖。对累计通过的 6,591 条，也已逐条用官方内核复核，3,237 条只需 Init，其余 3,354 条使用 774 个源模块及其依赖。完整输入与复核方法见[官方内核对照](replay-kernel-oracle.md)。
