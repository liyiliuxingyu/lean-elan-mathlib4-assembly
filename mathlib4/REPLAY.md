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
| `replay` 的 `verified-closed` | 汇编程序直接读目标类型和存储的证明。它检查封闭命题的构造及绑定变量作用域，再按固定逻辑规则检查证明项。 |
| `replay` 的 `verified-relative` | 在声明类型已经良构、固定版本核心常量具有上游签名的前提下，存储的证明项符合受支持规则。声明本身可能引用其他模块。 |
| `replay` 的 `unverified` | 存储的证明未通过当前规则。完整内核可以接受其中的证明。 |
| `decide-prop` 的 `classical-tautology` | 程序单独分析命题，在支持的封闭命题逻辑片段内验证其在经典二值语义下恒真。该命令只使用声明类型。 |
| `decide-prop` 的 `not-established` | 可能是公式不恒真、超出语法或计算预算。 |

文件入口使用 `--decide-prop`，索引入口使用 `decide-prop`。多个名称按输入顺序输出，保留重复项。全部查询成功时退出码为 0；遇到缺失名称、未验证或未判定的命题时继续处理，最终返回 1。命令用法错误、给出非定理名称或读取到无法处理的损坏记录时返回 2。

## 全库实测

对 319,670 条已发布的定理记录，三个读取入口在各自命中的同一声明上得到一致的分类。按模块分别计数的结果如下。

| 检查 | 通过 | 其余 |
| --- | ---: | ---: |
| 重放存储的证明项 | 2 条同时验证了封闭命题类型，3,312 条基于给定声明类型通过 | 316,356 条未验证 |
| 单独判定声明在经典命题逻辑下恒真 | 59 条 | 319,611 条未判定 |

两条完整重放的记录来自 `Mathlib.Logic.Equiv.Defs`，名称为 `Equiv.ofIff._proof_20` 和 `Equiv.ofIff._proof_22`。例如前者的证明在 `h : P ↔ Q` 和 `x : P` 的上下文中，先用 `h.mp` 得到 `Q`，再用 `h.mpr` 得到目标 `P`。这两条也出现在经典判定结果中。59 条中还包括 `Mathlib.Logic.Basic` 的皮尔士律 `peirce`。

## 官方内核复核

对重放成功的声明，官方 Lean 4.19.0 可以从已解包缓存中取出原有的宇宙参数、类型和证明项，换一个新定理名后提交给内核。这样检查的是原始类型和证明；单纯在环境中查询已有定理不足以完成这一步。每项检查后丢弃扩展环境，后续检查不会使用刚添加的新名称。

在只导入 `Init` 的环境中，两条 `verified-closed` 声明都通过。3,312 条 `verified-relative` 声明中另有 126 条也能在只导入 `Init` 时通过，余下的 3,186 条引用了环境中缺少的常量。对照程序还使用故意交换双条件两侧、替换证明参数和构造未绑定变量等反例检查拒绝路径。[Init 内核对照工具](replay-kernel-oracle.md)

在装有固定版本 Mathlib 及依赖的环境中，官方内核接受了全部 3,314 项原始类型和证明，涉及 757 个模块。可从项目根目录运行以下对照。该测试依赖已导入的原模块和依赖声明，检查前排除存储的类型或值直接引用原定理自身的情形。

```sh
LEAN=/path/to/lean-4.19.0-linux/bin/lean sh mathlib4/replay-mathlib-kernel.sh \
    mathlib4/proof-results.tsv /path/to/mathlib4-v4.19.0
```

## 证明规则

检查器逐层匹配声明中的全称量词与证明中的 lambda，比较同一上下文中的定义域。检查局部假设时按绑定深度提升 de Bruijn 下标，进入内部绑定子时调整截断位置。它还可核对一个局部函数用于一个局部假设的情形，其中函数输入与非依赖输出是支持的原子类型。

终结规则识别 `True.intro`、`Eq.refl`、`rfl`、`Iff.refl`、`Iff.rfl`、`And.intro`、`Or.inl`、`Or.inr`，以及从局部矛盾推出目标命题的 `False.elim.{0}`。对 `Iff.mp` 和 `Iff.mpr`，检查器核对局部等价假设的两侧、方向和输入证明。对合取验证两个证明分支，对析取验证所选的分支。它核对构造器名称的分量、参数数目和宇宙参数。多个参数要求指向同一已存储的表达式；不同存储节点之间的定义等价、一般归约、任意递归子和依赖类型转换均超出此实现。每次重放最多使用 128 个绑定变量槽和 4,096 步工作预算。[证明重放汇编](replay.s) · [独立的封闭命题类型检查](replay_statement.s)

`decide-prop` 支持 True、False、Not、And、Or、Iff、命题量化及不依赖证明值的蕴含。先完整解析公式，再对命题变量枚举真假赋值。这项结果以经典逻辑为基础；从该次枚举导出可供 Lean 内核装入的证明项仍待实现。[判定语义与限制](PROP-DECIDE.md) · [判定器汇编](prop_decide.s)

## 全库复现

按[全库清单](CATALOG-FULL.md)取得 6,306 份归档后执行。测试从官方程序解包的模块中取得定理名，逐一比较原始模块、归档和索引的分类输出及退出码。同名声明按模块分别计数，索引按既有优先规则返回命中的记录。

```sh
make -C mathlib4 test-catalog-full-corpus FULL_CORPUS="$cache" FULL_JOBS=8 FULL_REPLAY=1 \
    LEAN=/path/to/lean-4.19.0-linux/bin/lean LEANTAR=/path/to/leantar
```

[成功结果清单](proof-results.tsv)每行依次为模块名、检查方法的结果、规范查询名称，按字节顺序排序。同一声明可以分别得到证明重放和经典逻辑判定两种结果。
