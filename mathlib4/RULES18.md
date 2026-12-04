# 缓存证明中的双条件对称与命题化简

对于目标 `B ↔ A`，汇编重放器读取 `@Iff.symm A B h` 的三个实际参数，核对其方向和空宇宙列表，再以 `A ↔ B` 为目标检查 `h`。这也适用于连续的对称操作、经过 `propext` 引用的双条件，及由局部假设、`Iff.intro` 或已支持引理给出的证据。遇到循环引用时，检查器耗尽工作预算后返回 `unverified`。[固定版本的 Iff.symm 定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Core.lean#L959)

固定签名增加了十二种双条件化简，包括蕴含与否定、命题相等与双条件，以及结合、交换、幂等和分配律，以及十九种命题等式化简。读到 `and_true P` 时，目标须为 `Eq.{1} (Sort 0) (And P True) P`。目标的载体、宇宙、左右次序、联结词和代入的 `P` 都须匹配。双条件和命题等式分别检验。在目标类型已知良构的前提下，出现在目标对应位置的参数得到相应的类型约束。固定签名属于 Lean v4.19.0 导入的 Init 环境。把一个双条件用作命题等式的证明仍需核对 `propext`。[汇编签名表](replay-signatures18.inc) · [上游命题等式](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/SimpLemmas.lean)

## 实际命中的证明

本阶段在原有清单之外多重放了 176 条存储证明，来自 124 个模块。逐一读取这些证明，剥去外层 lambda 后得到下表。每项均同时通过封闭声明类型检查。

| 证明项 | 新增记录数 |
| --- | ---: |
| `propext` 应用于 `imp_false` | 35 |
| `propext` 应用于 `eq_iff_iff` | 23 |
| `propext` 应用于 `or_and_right` | 22 |
| `propext` 应用于 `true_imp_iff` | 19 |
| `propext` 应用于 `or_self_iff` | 19 |
| `propext` 应用于 `and_or_left` | 14 |
| `propext` 应用于 `or_assoc` | 13 |
| `propext` 应用于 `or_and_left` | 11 |
| `propext` 应用于 `iff_comm` | 7 |
| `propext` 应用于 `or_left_comm` | 7 |
| `propext` 应用于 `false_imp_iff` | 5 |
| `Iff.symm` | 1 |

例如，`Finset.mem_sum._proof_3` 实际使用 `propext` 与 `or_and_right`，把 `(A ∨ B) ∧ C` 改写为 `(A ∧ C) ∨ (B ∧ C)`。`Prop.instHeytingAlgebra._proof_70` 的证明则实际使用了 `Iff.symm`。每个显式参数都依照该证明的序列化表达式核对。十九种直接命题等式规则的覆盖由下述正反测试验证，本次增加的真实记录都使用表中所列的十二种形式。

## 独立检查

```sh
make -C mathlib4 test-replay
make -C mathlib4 test-replay-rules18-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

16 个新增纯汇编夹具涵盖两次取对称、错误的内部证据、颠倒的端点、错误的命题等式载体和循环引用。另将 192 个新增原始表达式分别交给官方内核和汇编检查器，其中 35 个被接受、157 个被拒绝。全部 313 个累计用例的结果一致。各固定签名的正例先在官方环境读取常量的原类型，再用具体参数实例化。反例修改结论关系、端点次序、参数、实参数量或宇宙列表。[官方内核对照程序](replay-rules11-oracle.sh)
