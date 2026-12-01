# Lean 表达式的形状查询

`expr-shape.s` 实现 Lean v4.19.0 `Lean/Expr.lean` 的 18 个单参数形状谓词及其 18 个 `___boxed` 包装入口，共 36 个原生符号。目标为 Linux x86-64、System V AMD64 ABI，固定提交为 `6caaee842e9495688c1567e78c0e68dbb96942aa`。[上游谓词定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L800-L897) · [字面量谓词](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L935-L945)

| Lean 函数名 | 判断条件 |
| --- | --- |
| `isSort` | 构造器为 `sort` |
| `isType` | 形如 `sort (Level.succ u)` |
| `isType0` | 形如 `sort (Level.succ Level.zero)` |
| `isProp` | 形如 `sort Level.zero` |
| `isBVar`、`isMVar`、`isFVar` | 对应的变量构造器 |
| `isApp`、`isProj`、`isConst` | 对应的应用、投影或常量构造器 |
| `isForall`、`isLambda`、`isBinding` | 全称量化、lambda，或二者之一 |
| `isLet`、`isMData`、`isLit` | 对应的 let、元数据或字面量构造器 |
| `isRawNatLit`、`isStringLit` | 自然数或字符串字面量 |

上述函数只检查传入表达式的外层形状。元数据包装的自然数、sort 或应用会由其元数据构造器决定查询结果。`isType` 检查后继形式的层级，输入层级的语义规范化由上游处理。

每个原生入口名为 `l_Lean_Expr_<函数名>`，在 `rdi` 借用表达式指针，在 `al` 返回未装箱的 Bool。对应 `l_Lean_Expr_<函数名>___boxed` 消费一个拥有的引用，返回 `lean_box(Bool)`，即 `1` 或 `3`。持久对象保持引用计数为零，普通共享对象减一，最后一个普通引用和多线程引用调用官方的 `lean_dec_ref_cold`。其余寄存器、调用栈对齐和对象布局遵循这次核验的官方构建版本。[上游引用管理](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/include/lean/lean.h#L477-L507)

从源码根目录运行以下命令。独立测试需要 GNU Make 和 Binutils，对照测试另需 C 链接驱动和官方 Lean v4.19.0 Linux x86-64 发行版。

```sh
make test-expr-shape
make test-expr-shape-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

`expr-shape-test.s` 用合成对象布局运行 10,368 次调用，覆盖 12 个表达式构造器、六种层级或字面量变化，以及普通共享、持久、独占和多线程四种引用计数状态。未装箱入口保持引用计数。装箱入口消费引用，冷释放测试替身检查 ABI 栈对齐并破坏易失寄存器，确认返回值仍正确。

`expr-shape-oracle.s` 使用官方构造器构建 128 组样本，包括四种绑定方式、自然数和字符串字面量、`Prop`、`Type 0`、更高的后继层级、参数和复合层级。每组对 12 个表达式调用全部 36 个入口，共产生 55,296 条记录。记录包含返回值、心跳增量和仍可读取的引用计数。分别链接官方动态库及汇编替换对象的两次输出逐字节一致。样本同时覆盖官方多线程引用、持久对象和最后一个引用的实际释放路径。

这批入口识别表达式形状。表达式构造、层级规范化、内核类型检查和对象子引用释放仍使用上游实现。
