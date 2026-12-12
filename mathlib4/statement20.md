# 命题上的存在量词与算术实例

固定环境为 Lean 4.19.0 的 `Init`。检查器在缓存中读取声明的宇宙参数和目标表达式，核对量词作用域、运算的参数类型和返回类型。每个通过的声明类型均由官方内核重新检查为 `Prop`。检查原始证明另有[证明重放记录](REPLAY.md)。

## 表达式规则

- 对 `Exists.{0} p (fun _ : p => q)`，先验证 `p : Prop`，再核对 lambda 的参数类型与外层的 `p` 引用同一个表达式。在作用域里新增一个证明变量，原有变量的 de Bruijn 索引随之移动。检查 `q : Prop` 时，这个证明变量不能当作命题或普通数据使用。同样的命题域检查适用于 `Nonempty.{0} p` 和 `Subsingleton.{0} p`。
- 对 `@HAdd.hAdd.{u,u,u} A A A (instHAdd A d) x y`，三个宇宙实参须逐一检查且相等，三个载体实参须共用同一表达式。验证 `A : Type u`、`d : Add A` 以及 `x y : A` 后得到结果类型 `A`。减法和乘法分别使用 `Sub`、`Mul` 及对应的实例转换。当前支持同类型操作数。实例可以来自局部绑定或固定的 `Nat`、`Int` 实例。
- 对 `LE.le`、`LT.lt`，核对对应的关系实例和两个端点，结果为命题。支持局部绑定和 `instLENat`、`instLTNat`。类型表按宇宙、类和载体区分实例类型，`LT Nat` 无法替代 `LE Nat`。
- 对 `OfNat.ofNat.{0} Int n (instOfNat n)`，要求重复的下标在相同作用域中指向同一节点，并检查 `n : Nat`。自然数字面量沿用 `instOfNatNat`。

要求共享表达式的判定是保守的。两份分别存储且定义相等的表达式可能超出这些规则。固定签名取自 [Init.Prelude](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Prelude.lean) 和 [Init.Data.Int.Basic](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Data/Int/Basic.lean)。

## 固定缓存实测

| 分类 | 声明类型通过检查 | 其中原有相对证明升级为封闭检查 |
| --- | ---: | ---: |
| 第十九阶段的声明类型 | 5,071 | — |
| 增加命题域规则 | +542 | 511 |
| 增加算术及关系实例 | +1,371 | 19 |
| 第二十阶段合计 | 6,984 | 530 |

在 6,306 个模块的 319,670 条定理中，汇编分类与按 Lean `Expr` 结构独立计算的结果逐条一致。对比前后两版汇编检查器，原有 5,071 条声明类型全部保留，新增的 1,913 条分布于 642 个模块。

530 条证明升级记录分布于 344 个模块，均来自上一阶段的 `verified-relative`。例如，`Prime.exists_mem_multiset_map_dvd._proof_1` 的类型使用 `(∃ _ : p, q) = (p ∧ q)`，而 `AddHom.id._proof_22` 的类型需要通过显式 `Add` 实例检查 `x + y`。单独通过类型检查的记录中仍有证明超出当前规则的情况。

## 复验

在仓库根目录执行。下面的第四个参数启用按归档复核模式，脚本先按照清单验证 SHA-256，再用官方 leantar 0.1.15 逐模块解包并清理。本模式只需要保留一个模块的临时解包文件。

```sh
make -C mathlib4 test-replay
sh mathlib4/statement11-kernel.sh /path/to/lean-4.19.0-linux/bin/lean \
  /path/to/archives mathlib4/catalog-full-corpus.tsv /path/to/leantar
```

也可直接传入含有 `Mathlib.olean` 的[已解包模块根目录](statement11.md)。本阶段新增 13 个纯汇编正例和 25 个反例，覆盖错位的证明变量、错误的宇宙、实例类别错误、数值类型错误和缺失的宇宙参数等情形。
