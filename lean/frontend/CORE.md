# 从 Lean 源码检查闭项

`lean-core-check` 读取一个 Lean 4.19.0 源文件或标准输入。它直接构造原生 `Lean.Expr` 和 `Lean.Level` 对象，逐条调用汇编内核的 `asm_core_check(term, expected)`。程序只链接独立汇编静态库，运行时无需安装 Lean。

```sh
make core-frontend
build/lean4/lean-core-check tests/frontend/core/accept.lean
printf '%s\n' 'example : ∀ (A : Type), A → A := fun (A : Type) (x : A) => x' |
  build/lean4/lean-core-check -
```

下面第一条声明的结果类型取决于参数 `x`。检查函数应用需要将实参代入返回类型。第二条声明展示了局部定义及其归约。

```lean
example (A : Type) (F : A → Type) (x : A) (v : F x) : F x :=
  (fun (y : A) (z : F y) => z) x v

example (p : Prop) (h : p) : p :=
  let Alias : Prop := p; let h : Alias := h; (fun (x : Alias) => x) h
```

## 语法与边界

- 每条声明以 `example` 或 `def name` 开始，随后是零个或多个形如 `(x : T)` 的显式参数，最后是 `: TYPE := TERM`。一个文件可连续包含多条声明。每组参数只含一个名称，也可用 `_` 声明不可引用的参数。后续声明可在类型和值中引用同一文件里已检查通过的非递归 `def`。
- `Prop` 代表 `Sort 0`，`Type` 代表 `Sort 1`，`Type n` 代表 `Sort (n+1)`。源码中的 `n` 须为十进制自然数。数值宇宙及检查期间生成的后继层级均受内核的 1,024 上限约束。
- 支持普通箭头 `A → B`、显式依赖箭头 `(x : A) → B`、`∀ (x : A) (y : B), C` 和 `fun (x : A) (y : B) => t`。也可使用 `->`、`forall`、`λ` 和 `↦`。全称量词和函数只有一个绑定时，可以省略参数外的括号。
- 应用按左结合解析，函数和实参之间需要分隔符。普通箭头向右结合。局部定义写成 `let x : T := value; body`。只有 `body` 可以引用这个新绑定。
- 变量使用 ASCII 名称。括号、行注释和可嵌套的块注释沿用共用词法器。暂不支持省略类型标注、导入、上游环境中的全局常量、归纳声明、开放宇宙或策略脚本。包含命题联结词与策略的另一部分语法见 [lean-check](README.md)。

## 同一文件内的透明定义

```lean
def nativeBase : Type := Prop
def nativeCopy : Type := nativeBase
def nativePropId (p : nativeCopy) (hp : p) : p := hp
example (p : Prop) (hp : p) : p := nativePropId p hp
```

每个 `def` 的值通过内核检查后才加入定义表。解析名字时先查局部绑定，再查定义表。引用已有定义会调用 `lean_inc` 共享它的闭合表达式。这些表达式没有松散束缚变量，因此放入新绑定下也无须改变索引。上例的 `nativeCopy` 透明展开为 `Prop`，可以用在后续参数的类型标注里。

检查器拒绝自引用、前向引用、重复定义及与固定 `Init` 根声明重名的定义。文件之间不共享定义。此实现只保留闭合值，尚无独立的常量环境、递归定义、`theorem` 或 `opaque` 声明。

为避免少量共享节点被反复遍历，命令在构造时记录每棵子树完全展开后的大小。一个表达式节点或一层宇宙后继各计一次。引用同一子树两次就计入两份大小，无须复制节点。进入内核前，期望类型和值的展开总数每条声明最多 16,384，整份文件累计最多 1,048,576。

## 所有权与复核

名称栈从内向外查找绑定，产生从零开始的 de Bruijn 索引。普通箭头也占用一个匿名绑定的位置。源码中的形参名称在解析后已无须保留。声明的显式参数被分别封装为期望类型的全称量词和证明项的函数，共享的绑定域各持有一个引用。

解析期间，尚未交给构造器的子树由同一组栈槽持有。检查器借用完整的两棵树。每次检查通过后，命令用 `lean_dec` 释放临时引用，已验证的定义表项继续持有值。文件结束或发生错误时，命令释放剩余子树和全部定义，再核对 `asm_live_objects()` 为零。成功无输出，退出码为 0。源码不合法、超出支持范围或超过资源限制时，退出码为 1，标准错误包含行号和字节列号。参数或输入错误返回 2，内部所有权检查失败返回 3。源码最大 1 MiB，另有词法、递归栈、表达式深度和工作量限制。

```sh
make test-core-frontend
make test-core-frontend-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

[固定测试](../../tests/frontend/core.sh)对包含 22 条有效声明的文件和 25 个错误样例分别测试文件及标准输入模式。第二个命令还调用官方 Lean 判定这些输入。另有两条样例检查汇编实现会拒绝不透明定义及策略脚本。共享子树的压力测试覆盖单条声明的展开上限，以及整份文件累计工作量在上限内和超限两种情况。底层内核的独立检查见[闭项内核测试](../../tests/core-check/README.md)。
