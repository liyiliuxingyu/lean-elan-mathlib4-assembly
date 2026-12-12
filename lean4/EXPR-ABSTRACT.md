# Lean 4.19.0 局部变量抽象与替换

本阶段为 Linux x86-64 的汇编库增加五个操作及各自的装箱入口，共十个 ABI 符号。抽象把指定的自由变量或表达式元变量变成 de Bruijn 下标，替换则把新值代入这些位置。两者都可以处理尚有松散绑定变量的子表达式。

| 操作 | 本地入口 | 装箱入口 |
| --- | --- | --- |
| 抽象整个数组 | `lean_expr_abstract` | `l_Lean_Expr_abstract___boxed` |
| 抽象数组前缀 | `lean_expr_abstract_range` | `l_Lean_Expr_abstractRange___boxed` |
| 用表达式指定要替换的变量 | `l_Lean_Expr_replaceFVar` | `l_Lean_Expr_replaceFVar___boxed` |
| 用标识符指定要替换的变量 | `l_Lean_Expr_replaceFVarId` | `l_Lean_Expr_replaceFVarId___boxed` |
| 同时替换多个变量 | `l_Lean_Expr_replaceFVars` | `l_Lean_Expr_replaceFVars___boxed` |

## 匹配和绑定深度

对 `f x y` 抽象 `#[x, y]` 得到 `f #1 #0`。在 lambda 主体中做同样的抽象，结果为 `f #2 #1`，当前绑定变量仍占用 `#0`。函数参数类型、let 类型和 let 值保持外层深度，主体进入下一层。共享节点按地址和深度一起缓存，同一节点出现在不同深度时会分别计算。

`abstractRange e n xs` 取 `k = min n xs.size`。超出数组长度的立即自然数以及堆上大自然数都选取完整数组。从索引 `k - 1` 倒序查找，首次匹配索引 `i` 时生成 `#(depth + k - i - 1)`。因此，重复项取最右侧的匹配，其他种类的表达式占用槽位但不会匹配。自由变量和表达式元变量必须分别按种类匹配，即便名称相同也互不替代。名称比较沿用[固定版的数字名称碰撞行为](NAME-BASIC.md)。

抽象保留原有松散下标。单变量替换随后运行 `instantiate1`，多变量替换运行 `instantiateRev`，两者都按照[代入规则](EXPR-INSTANTIATE.md)处理原有松散下标。例如，在表达式 `#4` 上替换一个不存在的自由变量，结果仍会因代入降低为 `#3`。多变量替换按实际值数组长度代入，即使变量数和值数不同也遵循这一规则。

两个抽象入口和 `replaceFVars` 借用全部参数。两个单变量替换入口消费第二个参数、借用其余参数。装箱入口消费全部参数。单变量替换按固定版的生成代码构造单元素列表并转换为数组，保持分配心跳一致。构造表达式、在堆上分配对象、转换列表和引用计数冷路径仍依赖运行时。

[内核抽象源码](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/kernel/abstract.cpp) · [替换定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L1410-L1437)

## 复验

在项目根目录运行以下目标。静态测试只需 GNU 汇编器和链接器，另外两项使用官方 Lean 4.19.0 作为对照，缓存测试还需要 leantar 0.1.15 和清单中的 13 个归档。

```sh
make test-expr-instantiate
make test-expr-abstract-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
make test-expr-shift-corpus LEAN=/path/to/lean-4.19.0-linux/bin/lean \
  LEANTAR=/path/to/leantar LTAR_CORPUS=/path/to/archives
```

- 静态测试新增四例，检查绑定深度、重复项、同名异类和前缀以外的变量。
- 对照程序给汇编符号改名，使同一进程能用同一输入分别调用官方共享库和汇编实现。20,064 组结果的结构、根对象复用、心跳增量和释放结果后的输入引用计数均一致。样例包含三种引用计数状态、共享子树、256 层绑定、空数组、大小不等的数组和大自然数上界。另外七个独立预期结果及五个所有权检查均通过。
- 在 13 个缓存模块、61 条定理中按模块内对象地址去重得到 3,197 个子表达式。对每个子表达式先将 `#1` 及以上的松散下标提升一层，再用新建的自由变量或元变量代入 `#0`，使其余下标恢复原位。分别用官方实现和汇编实现抽象该变量，同时检查输出与原始子表达式结构相等。6,394 次往返全部通过，其中 2,076 次抽象改变了输入根指针。这些数字统计表达式变换，定理的证明验证范围见[缓存证明检查](../mathlib4/REPLAY.md)。
