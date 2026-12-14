# 用汇编检查 Lean 命题证明

`lean-check [FILE|-]` 接受含多个 `theorem` 声明的 Lean 4.19.0 源文件。它逐条解析声明、解析作用域内的名称、检查证明，并将已证明定理加入当前文件的环境。后续声明可以实例化这些定理。读取、解析和检查都由 GNU x86-64 汇编实现。运行只需要 Linux x86-64。

若需使用原生表达式检查显式依赖类型、数值宇宙和函数应用，请参阅独立命令 [lean-core-check](CORE.md)。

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
expr        = arrow [ ("↔" | "<->") arrow ]
arrow       = "fun" lambdaBinder { lambdaBinder } "=>" expr
            | binding separator expr | "by" script
            | disjunction [ ("→" | "->") arrow ]
binding     = ("let" binderName | "have" [binderName]) [":" expr] ":=" expr
script      = tactic { separator tactic } [ ";" ]
tactic      = step { "<;>" step }
step        = "intro" { binderName } | binding | ("exact" | "apply") expr
            | "assumption" | "constructor" | "left" | "right" | "skip" | "done"
            | ("rotate_left" | "rotate_right") [decimalNat]
            | ("·" | "." | "focus" | "all_goals") script
            | "{" script "}" | "(" script ")"
separator   = ";" | alignedLineBreak
lambdaBinder = binderName | group
disjunction = conjunction [ "∨" disjunction ]
conjunction = application [ "∧" conjunction ]
application = atom { separation atom }
atom        = name | qualifiedName | "Prop" | "¬" application
            | "(" expr ")" | "(" expr ":" expr ")"
qualifiedName = name "." name { "." name }
```

- 名称采用 ASCII 字母或下划线开头，后续也可使用数字和单引号。单独的下划线用于匿名绑定。普通空格、换行（LF 或 CRLF）、`--` 行注释、可嵌套的 `/- ... -/` 块注释均可分隔词。函数与其参数之间需要分隔符，例如 `f (g x)`。
- 定理的显式参数组可绑定命题 `(p q : Prop)`，也可绑定证明 `(h : p → q)`。命题支持作用域内的变量、常量 `True` 和 `False`、蕴含、合取、析取和等价。`p ∧ q` 和 `And p q` 表示相同的类型。同理，`p ∨ q` 和 `Or p q` 表示相同的类型。`p ↔ q`、`p <-> q` 和 `Iff p q` 也表示相同的类型。合取（35）、析取（30）和箭头（25）向右结合。等价（20）结合得最松，嵌套使用需要括号。例如 `p → q ↔ r` 表示 `(p → q) ↔ r`。定理结论必须是命题。较内层的同名绑定遮蔽外层绑定，组内类型标注也按成员顺序解析。
- 证明支持局部变量、先前定理、左结合的应用和 lambda。检查 lambda 时可以从期望箭头类型获得参数类型，如 `fun f h => f h`。当应用的函数位置本身是 lambda 时，可以给参数加上显式类型，例如 `(fun (x : p) => x) h`。也可由后续应用推断参数类型，例如 `(fun x => x) h`。先前定理的命题参数可以实例化为含箭头、合取、析取或等价的复合命题。
- 内置证明规则包括 `True.intro`、`False.elim`、`And.intro`、`And.left`、`And.right`、`Or.inl`、`Or.inr` 和 `Or.elim`。检查器根据实参和目标推导这些规则的隐式命题参数。例如，`And.intro` 可以直接证明 `p → q → p ∧ q`。使用 `False.elim` 时需要一个 `False` 证明，结论可以是片段中任意命题。
- 对局部证明可以使用命名投影 `h.left`、`h.right` 或消去式 `h.elim`，也可以写出 `h.right.left` 一类嵌套投影。若 `h : p ∨ q`，则 `h.elim f g` 逐一检查两个分支的函数类型，要求它们得出同一个命题。点号前的局部名称优先于全局命名空间。用 `_root_.And.left` 等完整名称可以选择对应的全局声明。
- `Iff.intro f g` 分别检查正向和反向的蕴含。对于 `h : p ↔ q`，`Iff.mp h` 和 `h.mp` 的类型是 `p → q`，`Iff.mpr h` 和 `h.mpr` 的方向相反。`Iff.symm` 和 `Iff.trans` 均支持局部字段写法。`Iff.refl p` 显式给出命题，`Iff.rfl` 则需要从上下文推断命题。[Lean 4.19.0 中的定义](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Core.lean)
- `¬p`、`Not p` 和 `p → False` 具有相同的内部类型。否定的操作数包含紧随其后的函数应用，遇到合取、析取、箭头或等价时结束。例如，`¬ And p q` 表示 `¬(p ∧ q)`，`¬p ∧ q` 表示 `(¬p) ∧ q`。支持 `not_false`、`Not.intro`、`not_not_intro`、`mt`、`Not.imp`、`absurd` 和 `Not.elim`。后两者的结论限于命题。使用全名 `Not.elim h hp` 消去否定。
- 子表达式可用 `(t : P)` 指定预期类型。检查器先验证 `t` 是否具有类型 `P`，再检查它在外层表达式中的用法。例如，`(fun h => h : p → p) hp` 用标注确定了 lambda 的参数类型。命题本身可以写作 `(p : Prop)`。在箭头左侧，Lean 将 `(p : Prop) → R` 读作显式绑定参数的函数类型，本片段保留这种语法供后续实现。要把已绑定命题 `p` 的类型标注用作箭头左侧，请写 `((p : Prop)) → R`。
- 初始环境使用固定版本默认 `Init` 的关键字和根声明名称来检测保留字及重名。导入模块、一般归纳类型、用户声明的隐式参数、通用策略组合、通用依赖类型以及生成 `.olean` 均超出这个检查器的范围。

以下证明先取出合取的两个分量，再按相反的顺序构造结论。

```lean
theorem swapConj (p q : Prop) (h : p ∧ q) : q ∧ p :=
  And.intro h.right h.left
```

下例对析取分情况证明。第一个分支从 `hp : p` 构造 `q ∨ p` 的右支，第二个分支从 `hq : q` 构造同一命题的左支。

```lean
theorem sumSwap (p q : Prop) (h : p ∨ q) : q ∨ p :=
  h.elim (fun hp => Or.inr hp) (fun hq => Or.inl hq)
```

## 局部绑定和策略

`let` 和 `have` 支持用名称保存中间证明。右侧只能使用绑定之前作用域内的名字。后续证明可为未标注的 `let x := (by assumption); x` 提供预期类型。检查这个延后执行的脚本时会先移除新名字及后续引入的所有假设，避免自引用。即使后文没有引用此名称，类型错误或未确定的隐式实参也会使检查失败。省略 `have` 后的名字时，使用 `this` 引用刚引入的证明。`let Q : Prop := p ∧ q` 可以为一个命题取局部别名。此片段中 `have` 的绑定值限于证明，命题别名使用 `let`。

```lean
theorem localExample (p q : Prop) (hp : p) (f : p → q) : q ∧ p :=
  let hq := f hp
  have : p ∧ q := And.intro hp hq
  And.intro this.right this.left
```

`by` 块中的基础策略包括 `intro`、`exact`、`assumption`、`let` 和 `have`。`intro h k` 依次引入两个蕴含的前提，单独的 `intro` 或 `intro _` 引入一个匿名假设。`assumption` 从内向外寻找与目标类型相同的局部证明，可以使用匿名假设和被遮蔽的假设。每一步局部声明的类型都必须在该步骤结束时确定。相邻语句可以使用分号，或在下一行对齐开头。表达式换行续写时向右缩进。内层 `by` 块和外层语句之间若要使用分号，可用括号包住整个内层块。

```lean
theorem tacticExample (p q : Prop) (e : p ↔ q) : ¬q → ¬p := by
  intro hn hp
  have hq : q := by
    exact e.mp hp
  exact hn hq

theorem tacticHiddenExample (p : Prop) : p → p := by intro; assumption
```

`intro` 要求当前目标是蕴含，`exact` 按当前目标检查证明项。对于已知的目标，`assumption` 比较已解析的命题结构，试探其他假设时保留原有类型约束。整个目标类型尚未确定时，可以先用内层假设的类型确定该命题。

## 多目标证明

`constructor` 根据当前目标的外层联结词选择构造器。它能直接证明 `True`，遇到 `p ∧ q` 时依次要求证明 `p` 和 `q`，遇到 `p ↔ q` 时依次要求证明 `p → q` 和 `q → p`。遇到 `p ∨ q` 时，`constructor` 和 `left` 都选择左支，`right` 选择右支。选择左支后若证明失败，不会自动尝试右支。目标为 `False`、蕴含或尚未确定的命题时，`constructor` 失败。

```lean
theorem splitEquivalence (p q : Prop) : p ∧ q ↔ q ∧ p := by
  constructor
  · intro h
    constructor
    · exact h.right
    · exact h.left
  · intro h
    constructor
    · exact h.right
    · exact h.left
```

每个 `·`、`.` 或 `{ ... }` 块只处理当前目标。块内必须解决它产生的所有子目标，不能提前处理外层的下一个目标。圆点后的第一条策略可以紧随圆点或另起一行向右缩进。后续策略与块内第一条策略对齐。使用分号在同一行书写多个独立块时可用花括号。也可以省略这些标记，按顺序逐个解决目标。

```lean
theorem splitChoices (p q : Prop) (hp : p) : (p ∨ q) ∧ (q ∨ p) := by
  constructor; { left; exact hp }; { right; assumption }

theorem splitSequence (p q : Prop) (hp : p) (hq : q) : p ∧ q := by
  constructor; exact hp; exact hq
```

`intro`、`let` 和 `have` 引入的名称只在当前目标及其子目标中有效，省略圆点也遵守此限制。每个目标都保留自己的局部上下文，分支可以交替执行。整个 `by` 块结束时必须解决所有目标。

### 策略组合和目标顺序

- `all_goals t` 将 `t` 分别作用于执行前的每个目标，按原目标顺序拼接产生的子目标。只要其中一次执行失败，整个证明就会失败。没有待证目标时它直接成功。
- `focus t` 隔离第一个目标，允许 `t` 留下子目标。这些子目标排在原先的其他目标之前。圆括号 `(t₁; t₂)` 仅把几步策略组合成一步，内部仍可处理多个已有目标。
- `t₁ <;> t₂` 在第一个目标上执行 `t₁`，只对它产生的目标逐个执行 `t₂`。表达式按左结合解析。实现遵循 [Init/Tactics.lean](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Tactics.lean) 中的宏，将其展开为 `focus (t₁; all_goals t₂)`。
- `rotate_left n` 和 `rotate_right n` 将目标列表循环左移和右移。省略 `n` 时移动一位。普通十进制位移量在读取时对目标数取余，可超过 64 位。目标为空时无需移动。`skip` 保持目标不变。`done` 仅在目标列表为空时成功。

```lean
theorem scopedGoals (p q : Prop) (hp : p) : (q → q) ∧ p := by
  constructor
  focus intro hp
  rotate_right
  exact hp
  exact hp
  done
```

上例中第一次 `exact hp` 使用定理的参数，第二次使用 `focus intro hp` 引入的同名局部假设。目标顺序变化时，假设也随所属目标移动。

### 从结论反推前提

`apply t` 推导证明项 `t` 的类型，将结果与当前目标统一，再按参数顺序为缺少的证明建立子目标。支持把已有定理的显式命题参数从结论中推断出来。例如，下面的 `apply makePair` 由目标确定 `p` 和 `q` 都是 `r`，留下两个 `r`。两次 `apply f` 又各产生一个 `p`。

```lean
theorem makePair (p q : Prop) (hp : p) (hq : q) : p ∧ q := And.intro hp hq

theorem makeTwice (p r : Prop) (f : p → r) (hp : p) : r ∧ r := by
  apply makePair <;> apply f <;> assumption
```

只尝试[上游 apply 算法](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Meta/Tactic/Apply.lean)的首个参数数量。若规则的结果是尚未求解的命题元变量，就打开全部参数。否则按规则和目标的参数数量之差决定需要打开几个参数，最少为零。新出现的命题参数必须在本步确定。例如目标为 `p`，已知 `h : p ∧ q` 时可用 `apply And.left h`，单独的 `apply And.left` 还不能从结论推出另一个命题。此片段尚不支持其他参数数量的回溯、`case`、`any_goals` 和自动化证明搜索。

## 实现与验证

`lexer.s` 对名称进行驻留。`parser.s` 构造带源位置的表达式树。`checker.s` 以预期命题检查证明，并为需要推导的应用计算函数类型。命题变量具有独立身份，因此重名和遮蔽不会造成类型混淆。`prelude.s` 为内置证明规则提供签名。`implicit.s` 求解这些规则的隐式命题参数，检查循环约束，并在发布定理前拒绝仍未确定的参数。`types.s` 共享结构相同的箭头、合取、析取和等价节点。引用先前的多态定理时，它将命题实参代入签名，并缓存当前替换对共享子树的结果。

单份源文件上限为 1 MiB。每个局部上下文最多含 8,192 个绑定。文件总上限为 131,072 个语法节点和 262,144 个类型节点。各目标共享局部上下文的公共前缀，局部绑定记录与目标记录分别最多占用 131,072 个槽位，在退出 `by` 块时统一回收本块分配的记录。检查器还限制递归栈和总工作量。

134 个固定样例同时检验文件及标准输入模式，涵盖高阶应用、先前定理的实例化、由目标推断构造器参数、合取投影、从 `False` 推导任意命题、局部字段的名称遮蔽、嵌套策略块、分支之间的名字隔离、目标重排、策略组合、规则应用，以及无解的隐式参数、前向引用和重复声明。`test-frontend-oracle` 还调用官方 Lean 4.19.0 独立判定每份样例，并重新提取 `Init` 的词表，与随源码提供的 `init-words.inc` 逐字节比较。生成式对照包含 2,204 条原有联结词与优先级样例、334 条否定样例、252 条子表达式类型标注样例、772 条局部绑定与单目标策略样例，以及 2,720 条多目标策略样例（原有 1,080 条、组合与顺序 990 条、规则应用 650 条）。多目标对照脚本使用 Python 3，逐条比较相同声明在官方 Lean 和汇编检查器中的结果。官方 Lean 在 6,282 条声明中接受 488 条，拒绝 5,794 条。单独构建时可使用 `make -C lean/frontend BUILD_DIR=/tmp/lean-frontend`，可执行文件为 `/tmp/lean-frontend/lean-check`。
