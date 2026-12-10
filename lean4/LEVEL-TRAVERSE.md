# 宇宙层级的结构遍历

`level-traverse.s` 移植 Lean v4.19.0 的六个结构操作及六个 `___boxed` 包装入口。目标为 Linux x86-64、System V AMD64 ABI，固定提交为 `6caaee842e9495688c1567e78c0e68dbb96942aa`。[上游 Level 定义与操作](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Level.lean#L190-L264)

| Lean 函数 | 行为 |
| --- | --- |
| `isNeverZero u` | 按 succ、max 和 imax 的结构判断各参数赋值下的非零性 |
| `occurs u v` | 在 v 的结构树中查找与 u 结构相等的层级 |
| `getOffsetAux u n` | 去除 u 的连续外层 succ，每去除一层将拥有的 Nat 累加器 n 加一 |
| `getOffset u` | 返回连续外层 succ 的数量 |
| `getLevelOffset u` | 返回去除全部外层 succ 后的层级，并取得返回引用 |
| `toNat u` | 对 `succ^n zero` 返回 `some n`，其余结构返回 `none` |

普通入口借用所有 Level 输入。`getOffsetAux` 的第二个参数为拥有的 Nat，结果接收该所有权。其他 Nat 与 Option 结果也按 Lean 的拥有引用约定返回。装箱包装消费 Level 参数，`occurs___boxed` 先消费第二个 Level，再消费第一个。Boolean 普通入口在 `al` 返回值，装箱入口返回 `1` 或 `3`。

`isNeverZero` 对 max 使用左右分支的逻辑或，对 imax 只检查右分支。`occurs` 对 max 和 imax 均检查两个分支，并调用汇编版 [`lean_level_eq`](LEVEL-COMPARE.md) 判断结构相等。其余遍历采用循环处理 successor 链。`getOffsetAux` 保留立即数跨越 `2^63-1` 以及任意精度累加器的逐步行为，使用官方 `lean_big_usize_to_nat`、`lean_nat_big_add` 和引用释放入口，因此心跳增量可与官方版本对照。

`toNat` 在成功时分配 16 字节的 `Option.some`，调用一次分配心跳，使用固定发行版的 `mi_malloc_small`，分配失败转入 `lean_internal_panic_out_of_memory`。它的 successor 计数使用可寻址有限层级链所能表示的立即数范围。

从工程根目录运行以下命令。普通测试使用 GNU Make 和 Binutils，官方对照另需 C 链接驱动及对应 Lean 发行版。

```sh
make test-level-traverse
make test-level-traverse-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

独立汇编测试覆盖六个构造器、max/imax 的分支差异、不同对象的同名参数匹配、Nat 所有权与立即数转 GMP 路径、Option 布局、冷引用计数路径及 4,096 层链。单独的分配失败测试确认进入 OOM 入口并以测试替身状态 73 结束。

官方对照驱动也使用汇编编写。32 组样本中，每组构造 12 个层级并调用全部 12 个入口，共产生 4,608 条记录。记录比较 Boolean、完整的任意精度 Nat 十进制值、返回层级的图内身份、Option 载荷和引用计数，以及输入的引用计数与心跳增量。样本包含零、参数、元变量、嵌套 max/imax、最长 16 层的 successor 链、结构相同但独立分配的参数、多线程与持久对象、`2^63-1`、`2^63` 和更大的累加器。全部记录逐字节一致，其中 688 条有非零心跳增量。

真实官方 OOM 未作为对照样本运行。实际多精度算术、内存分配和冷引用管理依赖上述固定上游运行时。
