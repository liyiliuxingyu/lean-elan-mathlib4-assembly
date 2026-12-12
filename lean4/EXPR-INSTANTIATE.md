# Lean 4.19.0 内核表达式代入与头部 β 归约

本阶段在已有的绑定变量遍历上加入代入，并用它实现 `Expr.betaRev`、`Expr.beta` 和 `Expr.headBeta`。Linux x86-64 的产品实现采用 GNU 汇编，公开 15 个新增 ABI 入口。节点构造、数组分配和复制、引用计数冷路径、大整数运算和错误终止仍调用 Lean 运行时。归约针对已经构造好的 `Expr`，通用定义相等性判断和类型推导仍需继续移植。

## 代入

| 借用参数的 C 入口 | 对应的消费参数入口 | 槽位顺序 |
| --- | --- | --- |
| `lean_expr_instantiate1` | `l_Lean_Expr_instantiate1___boxed` | 单个表达式，无需分配数组 |
| `lean_expr_instantiate` | `l_Lean_Expr_instantiate___boxed` | 从数组首项开始 |
| `lean_expr_instantiate_rev` | `l_Lean_Expr_instantiateRev___boxed` | 从数组末项开始 |
| `lean_expr_instantiate_range` | `l_Lean_Expr_instantiateRange___boxed` | 从半开区间的首项开始 |
| `lean_expr_instantiate_rev_range` | `l_Lean_Expr_instantiateRevRange___boxed` | 从半开区间的末项开始 |

设当前进入了 `d` 个绑定变量，代入数组选取了 `n` 个值。对下标 `j`，在 `j < d` 时保留原变量。在 `d ≤ j < d + n` 时选择第 `j − d` 个值并将其中的松散变量提升 `d` 层。其余下标减少 `n`。例如把 `#2` 代入 `fun x => #1` 得到 `fun x => #3`。提升在独立的遍历上下文中进行，可以避免捕获。函数参数类型和 let 定义值使用外层深度，只有主体多进入一层。

数组区间取 `[beginIdx, endIdx)`。两端必须能表示为立即自然数，并且满足 `beginIdx ≤ endIdx ≤ size`。非法区间沿用固定版运行时的内部错误入口。反向空区间仍遍历含有松散变量的节点，保持官方实现的对象身份和心跳行为。[内核代入实现](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/kernel/instantiate.cpp) · [绑定变量位移与缓存](EXPR-SHIFT.md)

## 归约

- `l_Lean_Expr_betaRev` 消费函数表达式，借用逆序实参数组。它逐层剥离 lambda，把已匹配的实参一次代入主体，未匹配的实参按原应用顺序重新接到结果上。`useZeta` 开启时，头部 let 可以通过把值代入主体继续归约。`preserveMData` 决定是否在元数据节点前停止。`l_Lean_Expr_betaRev___boxed` 消费全部参数。
- `l_Lean_Expr_beta` 接受正序实参，消费函数和数组。`l_Array_reverse___rarg` 在独占数组上原地交换槽位，共享数组在第一次需要交换时复制。长度小于二时可直接转移所有权。
- `l_Lean_Expr_headBeta` 沿函数应用链找到头部，检查其是否为 lambda 或由元数据包裹的 lambda，再用逆序实参归约。例如 `(fun x => x) ((fun y => y) z)` 得到 `(fun y => y) z`。归约一次后返回，继续化简结果需要再次调用。[上游语义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L1503-L1578)

## 复验

```sh
make test-expr-instantiate
make test-expr-instantiate-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
make test-expr-shift-corpus LEAN=/path/to/lean-4.19.0-linux/bin/lean \
  LEANTAR=/path/to/leantar LTAR_CORPUS=/path/to/archives
```

独立静态测试检查切片方向、下标降低、防捕获提升、恒等函数的 β 归约及带 let 的 ζ 归约。差分测试先对汇编对象内的符号改名，再把同一份输入分别传给官方实现与汇编实现。22,308 组表达式检查比较了结构相等性、是否返回原根或某个原实参、心跳增量和释放结果后的根引用计数。测试覆盖三种对象所有权状态、256 层绑定、共享节点、空区间、部分应用、多余实参与两种归约标志的四种组合。另测 4 组最后引用释放、260 组数组反转及 6 组非法区间的诊断和退出码，全部与固定版一致。

13 个真实缓存模块共含 61 条定理，从声明类型与证明项中按模块内对象身份去重得到 3,197 个表达式节点。分别用 `#0` 至 `#5` 代入，每一对结果均比较官方结构相等、根对象身份和心跳增量。19,182 对结果均一致，其中 16,722 对改变了输入根指针。代入测试使用任意开放表达式，统计的是表达式变换次数。定理本身的分类见[缓存证明检查](../mathlib4/REPLAY.md)。
