# 全称绑定与元数据遍历

`expr-binders.s` 移植 Lean v4.19.0 `Lean/Expr.lean` 的五个遍历函数及其五个 `___boxed` 包装入口。目标为 Linux x86-64、System V AMD64 ABI，固定提交为 `6caaee842e9495688c1567e78c0e68dbb96942aa`。[元数据函数](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L1019-L1021) · [全称绑定函数](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L1041-L1067)

| Lean 函数 | 行为 |
| --- | --- |
| `consumeMData` | 连续去除外层元数据，返回第一个其他构造器 |
| `getForallBody` | 连续去除外层 forall，返回最内层主体 |
| `getForallBodyMaxDepth` | 最多去除给定数量的外层 forall |
| `getForallBinderNames` | 按从外到内的顺序返回连续 forall 的名称列表 |
| `getNumHeadForalls` | 返回头部 forall 的数量，跳过链中的元数据 |

前三个函数的表达式结果为拥有的引用。列表函数返回拥有的 Lean `List Name`。计数函数返回 Lean Nat。普通入口借用输入表达式，`getForallBodyMaxDepth` 另消费第一个参数 Nat。所有 `___boxed` 入口消费输入表达式。除了计数函数，forall 遍历在遇到元数据时终止。

汇编采用循环处理深链。名称列表逐个分配包含两个字段的 24 字节 cons 节点，保留原名称对象。每个节点调用一次心跳入口，并使用该固定发行版的 `mi_malloc_small`。分配失败转入官方 `lean_internal_panic_out_of_memory`。有界遍历在 GMP 大自然数路径调用官方比较、减法和引用释放入口，使分配心跳保持一致。计数函数的返回值在可寻址的有限表达式链上使用立即数 Nat。

本对象引用七个运行时入口，第二十二阶段的独立库已经用汇编提供这些实现，分别为 `lean_inc_ref_cold`、`lean_dec_ref_cold`、`lean_inc_heartbeat`、`lean_nat_big_eq`、`lean_nat_big_sub`、`mi_malloc_small` 与 `lean_internal_panic_out_of_memory`。内核类型检查和表达式构造由上游提供。

从工程根目录运行以下命令。普通测试需要 GNU Make 和 Binutils，官方对照另需 C 链接驱动和对应的 Lean 发行版。

```sh
make test-expr-binders
make test-expr-binders-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

独立汇编测试检查所有非 forall 与非元数据构造器的停止行为、小整数和模拟大整数的深度边界、元数据的处理差异、名称顺序、列表头布局、心跳数、共享和冷引用计数路径。还构造 4,096 层 forall 链检查主体、计数和全部名称，并在独立进程中注入分配失败，确认转入 OOM 入口。

官方对照驱动也使用汇编编写。它为十个入口分别构造 97 组官方 Lean 对象，包含最多 1,024 层的链、四种绑定标记、不同的绑定名称、链内与链外元数据、lambda 截断、多线程与持久对象，以及立即数和 GMP 深度上限。对照记录包含返回节点的输入图编号、Nat 计数、名称列表及各单元引用计数、心跳增量和剩余输入引用计数。两次运行共 970 条记录逐字节一致。真实内存耗尽的官方进程未作为对照样本运行，OOM 路由由独立分配器替身验证。
