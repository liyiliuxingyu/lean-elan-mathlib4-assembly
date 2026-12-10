# 宇宙层级的相等判断和构造器查询

目标为 Linux x86-64、Lean v4.19.0 提交 `6caaee842e9495688c1567e78c0e68dbb96942aa`。实现覆盖该版本 `Level` 的六个构造器，共提供 20 个原生或装箱入口。[上游相等判断](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/kernel/level.cpp) · [上游构造器查询](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Level.lean)

| 操作 | 语义 |
| --- | --- |
| `lean_level_eq`、`l_Lean_Level_beq___boxed` | 比较构造器和缓存哈希，处理同一对象，对 `succ`、`max`、`imax` 比较深度并递归比较对应的子层级。参数和元变量按固定版 Name 相等函数比较。 |
| `isZero`、`isSucc`、`isMax`、`isIMax`、`isMaxIMax`、`isParam`、`isMVar` | 分别测试构造器，其中 `isMaxIMax` 对 `max` 和 `imax` 均返回真。 |
| `isExplicit` | 接受零及由零连续取后继得到的层级。沿后继链按上游顺序读取子层级的元变量标志和参数标志。 |
| `ctorToNat` | 将 `zero, param, mvar, succ, max, imax` 依次映射到自然数 0 至 5。 |

后九个操作的符号以前缀 `l_Lean_Level_` 开头，各有一个 `___boxed` 入口。普通入口借用输入，装箱入口消费输入引用。相等判断沿后继及二叉构造器的右分支循环，左分支递归。每个非零层级的缓存投影复用现有的汇编入口，保留固定版上游运行时的心跳计数。数字名称在缓存哈希碰撞时沿用该版本的判断行为。[名称比较与碰撞样例](NAME-BASIC.md)

从工程根目录运行以下两组测试。

```sh
make test-level-compare
make test-level-compare-oracle test-level-traverse-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

独立汇编测试使用 GNU Binutils 链接，无需官方 Lean。它逐个检查所有构造器的判定值及次序，并检查哈希命中后的左、右分支、不同深度的层级、参数和元变量导致的提前退出，以及装箱参数引用同一对象时的消费次数。

官方对照将同一个 C 驱动分别链接到官方 Lean 运行时和汇编实现。24 个层级包括独立分配的同构树、共享子树、长 256 的后继链、官方构造器产生的数字名称哈希碰撞，以及专门修改根哈希以覆盖碰撞路径的样例。对单线程、多线程标记、持久对象分别比较结果、心跳和剩余引用数，4,755 条记录逐字节一致。既有宇宙遍历驱动也链接新的汇编相等函数，4,608 条记录与官方实现一致。多线程标记用例覆盖原子引用计数分支，未做并发调度压力测试。
