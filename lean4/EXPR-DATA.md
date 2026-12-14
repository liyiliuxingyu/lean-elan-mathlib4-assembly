# 表达式紧凑元数据

Lean 4.19.0 的 `Expr.Data` 用一个 `UInt64` 保存表达式的 32 位散列、8 位近似深度、四个存在性标志和 20 位松散绑定变量范围。表达式构造器把该字写在对象字段之后，后续遍历可以先检查元数据，再决定是否访问完整子树。[固定提交中的定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L119-L199)

`expr-data.s` 提供固定版的以下原生 ABI。

| 入口 | 结果 |
| --- | --- |
| `l_Lean_Expr_Data_hash` | 位 0 至 31 |
| `l_Lean_Expr_Data_approxDepth` | 位 32 至 39 |
| `l_Lean_Expr_Data_hasFVar` | 位 40 |
| `l_Lean_Expr_Data_hasExprMVar` | 位 41 |
| `l_Lean_Expr_Data_hasLevelMVar` | 位 42 |
| `l_Lean_Expr_Data_hasLevelParam` | 位 43 |
| `l_Lean_Expr_Data_looseBVarRange` | 位 44 至 63 |
| `l_Lean_instBEqData__1` | 比较完整的 64 位字 |
| `l_Lean_Expr_mkAppData` | 合并函数和实参的元数据 |

七个投影和相等比较同时提供编译器生成的装箱入口。装箱入口消费传入的 `UInt64` 对象，并保持单线程、多线程与持久对象的引用计数语义。`mkAppData` 取两个未装箱的元数据字，调用 Lean 运行时的 `lean_uint64_mix_hash`，把深度设为两端最大深度加一并在 255 饱和，合并四个标志并取较大的松散绑定变量范围，返回装箱的 `UInt64`。其装箱入口先消费两个输入对象。

产品对象由 GNU x86-64 汇编构建。装箱和散列调用分配、引用计数、心跳和 `lean_uint64_mix_hash` 四类入口。独立库已由汇编提供这些实现。完整节点构造与受限类型检查见[独立运行时](STANDALONE.md)。

## 复验

```sh
make test-expr-data
make test-expr-data-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

独立静态 ELF 使用确定的分配器与散列替身检查所有投影、相等比较、四组应用元数据合成、心跳和一个装箱引用计数案例。官方差分驱动覆盖 12 个字段边界和 1,024 个可复现的 64 位输入。每个样本检查七个原生投影、四种所有权状态下的七个装箱投影、原生与装箱相等比较，以及原生与装箱的应用元数据合成。驱动还用官方构造器建立两个绑定变量和一个应用节点，核对合成结果就是实际存入应用对象的元数据字。输出同时记录结果、心跳增量和剩余引用计数，共 47,656 行、2,113,726 字节，SHA-256 为 `1de4945ee2972a5dae701a5acf5697beb492aee7121f194edfc6f00cc96c08cd`。
