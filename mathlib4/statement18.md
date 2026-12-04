# 缓存中存在量词、不等式及类型谓词的检查

固定版本为 Lean 4.19.0 和 Mathlib4 v4.19.0。`mathlib-olean`、`mathlib-ltar` 和 `mathlib-catalog` 运行 `replay` 时，都使用同一个声明类型检查器。第十八阶段给检查器加入四个来自 `Init` 的谓词。

| 缓存表达式 | 返回 `Prop` 前的检查 |
| --- | --- |
| `@Ne.{u} A x y` | 检查 `A : Sort u`，再分别检查 `x : A`、`y : A`。 |
| `Nonempty.{u} A`、`Subsingleton.{u} A` | 检查 `A : Sort u`。类型本身可以无元素，检查命题良构无需构造元素或实例。 |
| `@Exists.{u} A p` | 检查 `A : Sort u`。对序列化的 `fun x : A => body`，核对绑定参数的类型，在扩展后的上下文中检查 `body : Prop`。对局部谓词或部分应用，推断其类型并与 `A → Prop` 比较。 |

四个谓词均须使用正确的分层常量名，且恰好有一个合法的宇宙实参。可接受的载体、宇宙、递归预算沿用已有规则。例如，对于 `∃ n : Nat, n ≠ 0`，检查器会验证不等式左端确实指向刚绑定的自然数，并验证右端也属于 `Nat`。[既有类型规则](statement11.md) · [Lean 的 `Nonempty` 定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Prelude.lean#L744) · [Lean 的 `Exists`、`Ne` 和 `Subsingleton` 定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Core.lean)

## 固定缓存全量核对

| 检查项 | 实测结果 |
| --- | ---: |
| 模块及缓存中的定理声明 | 6,306 个模块，319,670 条声明 |
| 声明类型通过独立汇编检查 | 5,071 条，分布于 1,541 个模块 |
| 原有 3,774 条通过项逐条复查 | 3,774 条全部保留 |
| 新通过的声明类型 | 1,297 条，分布于 702 个模块 |
| 第十七阶段已通过相对证明检查，本次成为 `verified-closed` | 370 条，分布于 256 个模块 |

程序从官方解包的同一批 `.olean` 分别运行汇编检查和基于 Lean `Expr` 的独立分类。所有声明的分类逐条一致。对接受的 5,071 个类型，再将原类型作为新定义的值、将 `Prop` 作为其声明类型，交给只导入 `Init` 的官方内核逐个检查。对上述 370 条升级的记录，另用新定理名提交缓存中的原始宇宙参数、声明类型和证明项，官方内核在 `Init` 环境中全部接受。5,071 统计的是声明类型，通过该项检查后仍须检查存储的证明才能得到 `verified-closed`。

其中 `Mathlib.Tactic.PushNeg.not_exists_eq` 证明 `(¬ ∃ x, s x) = (∀ x, ¬ s x)`。等式两端都具有类型 `Prop`。处理左端时需要检查 `s` 的类型与存在量词的绑定变量相符，再检查其否定。[原定理与相邻的 `not_forall_eq`](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/Mathlib/Tactic/Push.lean#L30)

## 复验

独立测试包含 6 个新增正例和 14 个新增反例，覆盖宇宙缺失或多余、名称前缀错误、端点类型不合、量词体返回数据、绑定变量越界和非法绑定标记。Lean 内核另对 6 个正例和 13 个可由 Lean `Expr` 构造的反例给出相同判定。非法绑定标记需在序列化层构造。

```sh
make -C mathlib4 test-replay
sh mathlib4/statement11-kernel.sh /path/to/lean-4.19.0-linux/bin/lean /path/to/raw-olean-root
```

第二条命令的最后一个参数指向同时含 `Mathlib.olean` 和 `Mathlib/` 的目录。它逐条比较声明类型的分类并运行内核检查。对原始证明项的全库复核另见[官方内核复现命令](replay-kernel-oracle.md)。
