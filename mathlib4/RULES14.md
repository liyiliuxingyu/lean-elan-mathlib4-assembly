# 从缓存重放量词否定、等于真与证明无关性

固定 Mathlib v4.19.0 的 319,670 条定理记录中，本阶段多验证了 619 条存储证明，分布于 388 个模块。增加的 191 条 `verified-closed` 同时通过了封闭命题类型检查，428 条 `verified-relative` 以声明类型良构为前提。逐条比较第十三阶段的结果，全部 5,972 条已通过的记录保持原分类。下表按新增证明中实际出现的构造计数。

| 存储的证明项 | 新增条数 | 检查的结论 |
| --- | ---: | --- |
| `propext` 应用于 `Classical.not_forall` | 186 | `¬ (∀ x, f x)` 与 `∃ x, ¬ f x` 相等 |
| `propext` 应用于 `not_exists` | 184 | `¬ (∃ x, f x)` 与 `∀ x, ¬ f x` 相等 |
| `Classical.not_not` | 180 | 178 条用 `propext` 从 `¬¬P ↔ P` 得到等式，2 条直接证明双条件 |
| `of_eq_true` 应用于 `eq_self` 或 `iff_self` | 60 | 56 条证明 `a = a`，4 条证明 `P ↔ P` |
| `Eq.refl` 或 `rfl`，利用证明无关性 | 8 | 同一命题的两个证明相等 |
| `eq_true` 应用于已核对的证明 | 1 | 从 `h : P` 得到 `P = True` |

## 具体检查

量词规则检查固定版本 Init 的完整签名。显式参数是载体 `α : Sort u` 和谓词 `f : α → Prop`。两侧的量词使用同一个载体，`Exists.{u}` 的单元素宇宙列表须与证明项匹配。存在量词的谓词是一个以 `α` 为定义域的 lambda。在两个绑定体里，一侧是 `f x`，另一侧是 `Not (f x)`。程序检查调用参数确为 de Bruijn 下标零，把证明项显式传入的 `f` 的自由下标提升一层，再与绑定体里的函数比较。覆盖的真实例子包括 `Pi.quasispectrum_eq._proof_8` 与 `Prod.quasispectrum_eq._proof_11`。

`of_eq_true` 的显式命题须与目标相同。程序继续检查等式证据的常量头、完整参数和宇宙列表。`eq_self.{u} α a` 需要目标是 `Eq.{u} α a a`，而 `iff_self P` 需要 `Iff P P`。反方向的 `eq_true P h` 要求目标为 `Eq.{1} (Sort 0) P True`，并递归重放 `h`。`Classical.not_not` 检查完整的 `Iff (Not (Not P)) P`，包括每个常量头的空宇宙列表。

核对 `Eq.{0} P h k` 时，良构的目标保证 `h` 和 `k` 都是 `P` 的证明。Lean 内核的证明无关性使它们定义等价。汇编检查器要求 `Eq.refl.{0}` 或 `rfl.{0}` 使用同一载体，且证明参数就是两个端点之一。该转换用于已知目标类型良构的位置。`Eq.trans` 递归检查时，中间端点尚待核对，在此位置继续要求严格的端点匹配。较高宇宙同样要求两端和证明参数三者指向同一项。`Nat.leRec_eq_leRec` 是本次新增的实际例子。

这些规则使用固定 Lean v4.19.0 Init 的声明签名。证明无关性是内核的转换规则。官方 `#print axioms` 报告 `of_eq_true` 和 `not_exists` 没有公理依赖。`eq_true`、`eq_self` 和 `iff_self` 依赖 `propext`。`Classical.not_not` 和 `Classical.not_forall` 依赖 `propext`、`Classical.choice` 和 `Quot.sound`。显式应用 `propext` 时还在该位置使用了命题外延公理。

## 复核

从项目根目录执行以下命令。第一项使用独立汇编构造的缓存图。第二项让官方 Lean 在仅导入 Init 的环境中检查新定理，再把同一批原始表达式序列化，比较汇编重放的结果。16 个新增汇编用例通过。官方内核与汇编对全部 121 个序列化用例的分类一致，其中本阶段新增 45 个，9 个接受、36 个拒绝。变异覆盖载体、谓词、绑定下标、量词方向、宇宙参数、等式右端与实际使用的证明。

```sh
make -C mathlib4 test-replay
make -C mathlib4 test-replay-rules14-oracle LEAN=/path/to/lean
```

[全库通过清单](proof-results.tsv) · [完整归档与内核复核命令](REPLAY.md)
