# 用汇编检查 Lean 命题证明

`lean-check [FILE|-]` 接受含多个 `theorem` 声明的 Lean 4.19.0 源文件。它逐条解析声明、解析作用域内的名称、检查证明，并将已证明定理加入当前文件的环境。后续声明可以实例化这些定理。读取、解析和检查都由 GNU x86-64 汇编实现。运行只需要 Linux x86-64。

例如，第二条定理先将第一条定理的参数 `p` 实例化为命题 `p → q`，再传入该命题的证明 `f`。

```lean
theorem keepProof (p : Prop) (h : p) : p := h

theorem keepFunction (p q : Prop) (f : p → q) : p → q :=
  keepProof (p → q) f
```

在仓库根目录执行以下命令。

```sh
make frontend
build/lean4/frontend/lean-check example.lean
printf '%s\n' 'theorem selfProof (p : Prop) : p → p := fun h => h' |
  build/lean4/frontend/lean-check
make test-frontend
make test-frontend-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

检查成功时退出码为 0，输出为空。无效源文件、超出实现范围的语法或资源耗尽会产生带行号和字节列号的诊断，退出码为 1。命令行参数或输入文件读取错误的退出码为 2。只给出 `-` 或省略文件名时从标准输入读取。

## 语法与检查范围

```text
file        = { declaration }
declaration = "theorem" name { group } ":" expr ":=" expr
group       = "(" binderName { binderName } ":" expr ")"
binderName  = name | "_"
expr        = "fun" lambdaBinder { lambdaBinder } "=>" expr
            | application [ ("→" | "->") expr ]
lambdaBinder = binderName | group
application = atom { separation atom }
atom        = name | "Prop" | "(" expr ")"
```

- 名称采用 ASCII 字母或下划线开头，后续也可使用数字和单引号。单独的下划线用于匿名绑定。普通空格、换行（LF 或 CRLF）、`--` 行注释、可嵌套的 `/- ... -/` 块注释均可分隔词。函数与其参数之间需要分隔符，例如 `f (g x)`。
- 定理的显式形参数组可绑定命题 `(p q : Prop)`，也可绑定证明 `(h : p → q)`。命题由处于作用域内的命题变量和右结合的箭头组成。定理结论必须是命题。较内层的同名绑定遮蔽外层绑定，组内类型标注也按成员顺序解析。
- 证明支持局部变量、先前定理、左结合的应用和 lambda。检查 lambda 时可以从期望箭头类型获得参数类型，如 `fun f h => f h`。当应用的函数位置本身是 lambda 时，可以给参数加上显式类型，例如 `(fun (x : p) => x) h`。作为先前定理的命题实参可以是带括号的复合箭头。
- 初始环境使用固定版本默认 `Init` 的关键字和根声明名称来检测保留字及重名。可引用的证明来自当前文件与局部绑定。导入模块、其他逻辑联结词、归纳类型、隐式参数、策略证明、通用依赖类型以及生成 `.olean` 均超出这个检查器的范围。

## 实现与验证

`lexer.s` 对名称进行驻留。`parser.s` 构造带源位置的表达式树。`checker.s` 以预期命题检查证明，并为需要推导的应用计算函数类型。命题变量具有独立身份，因此重名和遮蔽不会造成类型混淆。`types.s` 共享结构相同的箭头节点。引用先前的多态定理时，它将命题实参代入签名，并缓存当前替换对共享子树的结果。

单份源文件上限为 1 MiB。检查器最多同时持有 8,192 个局部绑定，为整个文件预留 131,072 个语法节点和 262,144 个类型节点，并限制递归栈和总工作量。

固定样例同时检验文件及标准输入模式，涵盖高阶应用、先前定理的实例化、类型标注、同名绑定、前向引用、重复声明和错误证明。`test-frontend-oracle` 还调用官方 Lean 4.19.0 独立判定每份样例，并重新提取 `Init` 的词表，与随源码提供的 `init-words.inc` 逐字节比较。单独构建时可使用 `make -C lean/frontend BUILD_DIR=/tmp/lean-frontend`，可执行文件为 `/tmp/lean-frontend/lean-check`。
