# 表达式头部 β 归约的判定

固定版 Lean 4.19.0 用两个谓词决定一个应用能否进行头部 β 归约。这里移植了两个谓词和各自的装箱入口，均在运行时静态库中导出。[上游 Lean/Expr.lean](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L1567-L1584)

| Lean 入口 | 行为 |
| --- | --- |
| `Expr.isHeadBetaTargetFn useZeta e` | 遇到 lambda 返回真，遇到元数据继续查看被包装的表达式。在设定 `useZeta` 后，遇到 let 再查看 let 的主体。其余情况返回假。 |
| `Expr.isHeadBetaTarget e useZeta` | 首先要求最外层为函数应用。沿左侧应用链取出函数，再按前一行的规则判定。 |

例如，`(fun x => x) a` 是头部 β 归约的目标，`f (fun x => x)` 中实参里的 lambda 不影响判定。表达式树的具体形状也决定结果。如果元数据包在整个应用外面，第二个谓词立即返回假。如果元数据仅包住函数，谓词会继续检查函数。遍历使用循环和常量栈空间。实际的 β 替换以及完整的内核归约仍待移植。

采用 System V AMD64 调用约定的两个未装箱入口返回一个字节的 Bool，表达式参数按借用传入。以 `___boxed` 结尾的入口消费传入的表达式引用，返回 Lean 标记整数形式的 Bool。唯一及多线程引用的递减调用运行时的 `lean_dec_ref_cold`，它是本对象文件唯一的外部符号。

## 复验

在仓库根目录运行以下命令。

```sh
make test-expr-head-beta
make test-expr-head-beta-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

独立的静态 ELF 测试带有预先写明真值的 17 种形状、四种引用计数状态和一条 4,096 层的表达式链。上游对照驱动使用发行版构造器建立真实的 Lean 表达式。它在元数据、let、lambda、函数位置的应用、参数位置的应用以及全称量词这六种构造中穷举深度从 0 至 4 的组合，共 1,555 种。每种形状比较五种引用所有权状态、两种 `useZeta` 取值和四个原生入口。62,200 行的返回值、运行时心跳差以及存活引用计数全部匹配，SHA-256 为 `17b213b217aa2e30024680fc7cd394f0aea10b5660d989b47ae5fe707b88da8e`。对照测试需系统 C 链接驱动和固定版的 `libleanshared`。
