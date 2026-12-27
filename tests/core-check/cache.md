# 从 Lean 缓存检查一条闭证明

`lean-cache-check ROOT THEOREM [MODULE=FILE ...]` 读取 Lean 4.19.0 的 `.olean` 模块，或从 leantar 0.1.15 的单模块 `.ltar` 归档中解码模块。它按全名定位声明，沿导入图解析依赖，重新构造声明类型和证明的表达式树，再由汇编内核检查声明类型属于 Prop、证明符合声明类型。Linux 和 Windows 运行时均不需要安装 Lean 或 leantar。

## 构建与复现

在仓库根目录执行以下命令。准备测试样本需要官方 Lean、leantar、Python 3 和 GNU Binutils。下例使用默认构建目录。

```sh
make cache-check
make test-cache-native LEAN=/path/to/lean
make test-cache-relations LEAN=/path/to/lean LEANTAR=/path/to/leantar
make test-cache-imported LEAN=/path/to/lean LTAR_CORPUS=/path/to/archives
make test-cache-check-oracle LEAN=/path/to/lean LEANTAR=/path/to/leantar
make test-cache-check-imports LEAN=/path/to/lean LEANTAR=/path/to/leantar

build/lean4/lean-cache-check build/lean4/cache-oracle/CacheCases.olean CacheCore.apply
build/lean4/lean-cache-check build/lean4/cache-oracle/CacheCases.ltar CacheCore.apply
build/lean4/lean-cache-check build/lean4/cache-oracle/Modern.ltar CacheCore.usesPrior
build/lean4/lean-cache-check Root.olean Root.use Dep=Dep.olean
LEAN_PATH=path/to/modules build/lean4/lean-cache-check Root.olean Root.use --lean-path
```

成功时无输出。失败时请同时查看退出码和标准错误。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 该条定理在支持的片段内通过两项检查 |
| 1 | 名称不存在、声明种类或表达式不支持、超出检查范围，或类型及证明未通过 |
| 2 | 参数、名称格式、文件读取、模块布局或固定版本检查失败 |
| 3 | 程序内部的对象所有权检查失败 |

## 支持范围

支持束缚变量、Sort、应用、λ、依赖函数类型、let 和空元数据。绑定采用 de Bruijn 索引，支持 β 和 ζ 归约。宇宙表达式可使用零、后继、max、imax 和该定理声明的宇宙参数。读取器按模块内的序列化指针匹配参数名，再按声明中的位置赋予各参数独立标识。它最多接收 64 个宇宙参数。符号宇宙之间使用保守的结构比较，尚未实现 Lean 全部宇宙等价规则。

## 同模块与跨模块定理引用

遇到 Expr.const 时，先检查名称对象及其前缀，再按模块中共享的序列化名称指针匹配唯一的声明记录。声明数组按散列表顺序存储，不能用数组位置推断依赖顺序。检查器沿当前递归栈查重，允许多处引用同一条定理，拒绝自引用和依赖环。它不会把缓存中的类型直接当作已证明的结论。

显式模式接收最多 31 个 `MODULE=FILE` 参数，加上根模块共 32 个。逻辑模块名中的点被规范化成导入路径的斜杠。空分量、路径分隔符、重复逻辑名和过长名称均作为输入错误。每个文件可独立采用 `.olean`、LTAR 或 LTR2 格式。程序读取普通导入，建立传递闭包并拒绝所提供子图中的环。运行时专用导入不进入证明环境。显式模式忽略环境变量，未提供的导入保持未解析。

自动模式用 `--lean-path` 替换显式映射。必须设置非空的 `LEAN_PATH`，多个目录在 Linux 用冒号、Windows 用分号分隔。程序先载入普通导入图中可达的 `.olean` 模块，包括当前证明没有直接用到的模块，4.19 含根最多 1,024 个。4.39 的[批量导入模式](../v5/proofs.md#带导入的全库检查)和单根自动模式最多载入 16,384 个。搜索遵循首个包目录优先规则。若该目录缺少所需子模块，不再从后续同名包补齐。缺失、损坏、导入环和超出模块上限都返回 2。程序不下载文件，也不调用外部工具。

同模块仍用经过校验的序列化 Name 身份定位。跨模块则格式化完整名称，仅查询从当前声明所在模块可达的已提供模块；未导入的有效缓存不能注入声明。可达模块中出现多个同名声明时拒绝。找到声明后切换到该模块自己的地址空间和宇宙参数身份，完整重建其类型和证明，再处理它的传递依赖。

先在调用方作用域解析宇宙实参，然后进入被引用声明的独立作用域。检查参数个数，并用互相区分的刚性参数检验原始声明。若有参数，再把实际层级按顺序代入，重新验证实例类型属于 Prop 及证明具有该类型。只有两项检查均通过，才把新建的常量对象和已验证的实例类型交给[内核](../../lean4/STANDALONE.md)。该常量不展开为证明体。一次命令持有表中全部对象，检查结束时统一释放，并核对活跃对象数。

声明、证明及依赖共享 65,536 个重建节点的预算。每次遍历表达式与层级指针最多 256 层，活跃声明链含根最多 32 层。常量表最多 512 个实例，重复引用也占用条目。依赖名称格式化缓冲区为 4,096 字节，表扫描总计限制 16,777,216 个名槽。超过资源上限可能拒绝有效证明。汇编内核另有深度、工作量和宇宙大小限制。

## 定义与结构

- 作为依赖的安全定义要先通过类型和定义体检查。程序对有宇宙参数的定义重做实际层级检查，使用已验证的闭定义体进行展开。递归环、partial、unsafe 和公理不受支持。根请求始终要求定理。
- [结构读取器](../../lean4/cache-record.inc)核对单独声明的、无宇宙参数、无索引、无递归的 Prop 类型。允许零或一个构造器。最多 16 个 Prop 参数和 16 个字段，字段类型可以是某个参数命题，或任意两个参数命题之间的蕴含，例如 `P → Q`。构造器的结果类型必须依次应用所有原参数。程序核对父类型、参数和字段数、构造器与互递归列表，再重建新类型和常量。每次最多 128 个这类结构。
- [投影规则](../../lean4/core-record.inc)按结构的内部标识、字段序号和被投影项的类型推断结果。遇到同一结构构造器的完整应用时才归约，普通变量上的投影保持中性。相同形状的结构不能互换。

## 普通相等与异构相等的消去

[读取器](../../lean4/cache-indexed.inc)识别下列归纳族的形状。名称可自由选取，检查器按所在模块、序列化名称和实际层级区分不同的实例。层级使用与内核相同的等价判断。下面把隐式参数也写出。

```text
R : (A : Sort u) → A → A → Prop
C : (A : Sort u) → (a : A) → R A a a
J : (A : Sort u) → (a : A) →
    (M : (b : A) → R A a b → Sort v) →
    M a (C A a) → (b : A) → (h : R A a b) → M b h
```

它逐层核对参数和索引个数、构造器、动机、绑定变量位置、宇宙参数的次序及唯一规则的右侧。归约 `J A a M z a (C A a)` 得到 `z`。对中性证明 `h`，仅当当前绑定环境下两个端点定义相等时才做受限 K 归约。比较可以使用 β 归约、已检查定义的展开和同一命题上的证明无关性。一般的 `R A a b` 不会引发此归约。见[内核实现](../../lean4/core-indexed.inc)和[正反样例](RelationTests.lean)。

第二种形状有两个索引。`A` 和 `B` 使用同一个宇宙参数。下式显式写出所有隐式参数。

```text
R : (A : Sort u) → A → (B : Sort u) → B → Prop
C : (A : Sort u) → (a : A) → R A a A a
J : (A : Sort u) → (a : A) →
    (M : (B : Sort u) → (b : B) → R A a B b → Sort v) →
    M A a (C A a) → (B : Sort u) → (b : B) → (h : R A a B b) → M B b h
```

`J` 接收七个实参，第六个实参还不是证明。归约器沿应用链找到登记过的常量并核对总数，避免把部分应用当成六个实参的消去器。异构关系的 K 归约先检查两端的类型定义相等，再检查端点定义相等。`compound` 和 `acrossCompound` 使用函数应用与可展开的恒等定义，`distinctApps` 和 `acrossApps` 则验证不能混用不同变量上的应用。对于不同的变量，测试把 `acrossDifferent` 的最后一个束缚变量改为另一个证明，内核应拒绝。

无参数命题 `Z` 没有构造器时，消去器的类型为 `(M : Z → Sort v) → (h : Z) → M h`，且没有计算规则。有且仅有一个无字段构造器 `c` 时，它还接收一个 `r : M c`，完整应用可归约为 `r`。两种情况下都检查父声明、动机、宇宙、分支个数及安全标记。v5 还要核对 K、投影、η 和大消去四个标志。

一般归纳族、通用递归器、商和待求解的宇宙元变量仍不支持。依赖证明不通过时，调用方的证明无法重建。退出码 1 本身不能证明一个命题为假。

## 两个构造器的分支

[声明读取器](../../lean4/cache-branch.inc)按结构检查两类有限的非递归声明。名字不决定类型。`Signal` 和 `Color` 即使形状相同，类型与构造器也分别登记。

- `T : Type` 有两个无参数构造器 `a b : T`。动机可以是任意 `M : T → Sort v`。消去器在 `a` 上返回第一个分支，在 `b` 上返回第二个分支。遇到无法归约的主参数，保持原表达式。
- `S : Prop → Prop → Prop` 的两个构造器分别接收一个 `p` 或 `q` 的证明，返回 `S p q`。动机限于 `S p q → Prop`。4.19 的缓存保存两条规则，[归约器](../../lean4/core-branch.inc)把相应分支应用到证明字段。当前 4.39 快照在这个位置没有计算规则，只检查消去器的类型，不补造计算规则。

检查声明时逐项核对参数、索引、构造器顺序、所属的归纳族、字段数量、安全标记、宇宙参数、动机、分支类型和已保存的规则体。只有形状相符的完整应用才会归约。两支都取相同证明字段的样例超出范围。`BranchTests.third` 由下一节的枚举规则处理。

[正反样例](branches.py)在生成缓存后清空可执行文件搜索路径，使用独立副本篡改字段、规则与证明。原始样例见 [BranchTests.lean](BranchTests.lean) 和 [BranchForward.lean](BranchForward.lean)。包含压缩输入的 v2 测试共 134 次，含 88 个独立改动。v5 单条测试 112 次，含 89 个独立改动，另有一次模块批量检查。用 `--prepared 目录` 替代编译器和保存参数可直接复测，v5 仍需传 `--v5`。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/branches/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --v5 --lean /copy/lean439/bin/lean --save build/branches/v5
```

## 三分支枚举与同类型字段

[声明检查](../../lean4/cache-alternatives.inc)还支持两类无参数、无索引、非递归的 `Type`。要求每个构造器的顺序、名称、所属模块、字段类型和安全标记与声明一致。消去器和已存的每条规则分别验证。仅仅构造器个数相同不能共享常量。

- 三个构造器均无字段，例如 `Ordering.lt`、`Ordering.eq`、`Ordering.gt`。[归约器](../../lean4/core-branch.inc)先核对声明身份，再从 `rec M a b c x` 选取 `a`、`b` 或 `c`。这也允许读入返回这种枚举的二元函数字段，例如 `Ord.compare`。
- 两个构造器各有一个相同的外部数据字段，例如 `Int.ofNat`、`Int.negSucc` 都取一个 `Nat`。先保留未登记的描述符，在可达模块中核查该数据类型并核对其宇宙。两个字段必须指向同一个声明。`rec M f g (left n)` 归约到 `f n`，`rec M f g (right n)` 归约到 `g n`。分支保留字段后才能释放主项。

两者都允许依赖动机。主项是变量时保持中性。四个构造器、混合字段、字段的循环依赖和用公理替代字段类型均不能通过。这些规则没有实现整数的全部运算。另见[可判定命题](#可判定命题)。其单构造器消去按 `BR_LEFT` 取已验证的常量，见证消去按 `IX_CTOR` 取常量，避免依赖两组字段偏移碰巧相同。

[本地](AlternativeTests.lean)与[跨模块](AlternativeForward.lean)样例在 v2 上执行 476 项，通过 76 项，含 372 次独立修改。v5 执行 444 项，通过 38 项，含 392 次独立修改。修改后的声明、字段、规则与证明均未通过。v5 批量检查主模块时有 24 条通过、7 条暂不支持。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --alternatives --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/alternatives/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --alternatives --v5 --lean /copy/lean439/bin/lean --save build/alternatives/v5
```

## 见证与依赖字段

[读取器](../../lean4/cache-witness.inc)接受以下两类单构造器、无索引、值在 `Prop` 的声明，名称不参与模式判断。

- 形如 `Nonempty α` 的构造器携带 `x : α`。消去器把一条 `h` 交给动机 `M`，分支必须对任意 `x` 返回 `M (intro x)`。
- 形如 `Exists p` 的构造器还携带 `hx : p x`。分支必须返回 `M (intro x hx)`。这里 `α : Sort u`，`p : α → Prop`，两种动机都只能消去到命题。

读取时检查声明之间的连接、宇宙参数、字段数量与类型、消去器的动机和分支、安全标记及保存的规则体。在 4.19 的缓存中，[归约器](../../lean4/core-witness.inc)仅对同一族同一宇宙的饱和构造器应用相应分支。4.39 快照没有保存这两种计算规则，检查器保持中性。命题的证明无关性足以使部分例子通过，不能据此推断发生了计算归约。

[本模块样例](WitnessTests.lean)和[跨模块样例](WitnessForward.lean)覆盖嵌套、依赖动机及不支持的第三个字段。v2 共 109 次检查，34 次通过，含 67 个独立改动。v5 共 90 次单条检查，17 次通过，含 69 个独立改动，另跑批量检查。重测时可用 `--prepared` 读取已准备的对应目录。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --witness --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/witness/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --witness --v5 --lean /copy/lean439/bin/lean --save build/witness/v5
```

## 可判定命题

[声明读取器](../../lean4/cache-decision.inc)按类型和计算规则匹配两种 `D : Prop → Type`。`Decidable` 的名称没有特殊权限。两种形状都能在 v2、v5 的自定义样例中检查。

- Lean 4.19 的形式有两个构造器。给定 `p : Prop`，一个接收 `N p`，另一个接收 `p`。`N : Prop → Prop` 必须是能验证的闭常量，实际库中为 `Not`。消去器给每支传入相应的证明。
- 4.39 快照的形式有一个构造器。给定 `p`，先接收 `x : B`，再接收 `h : F x p`。要求 `B : Type`、`F : B → Prop → Prop`，实际库中为 `Bool` 和 `Bool.Reflects`。第二个投影的类型含第一个投影。

先查明外部常量来自当前模块或可达依赖，检查安全性和类型。构造器全部通过后才登记整个族。检查字段期间禁止再开启未经验证的新判定族。应用消去器时核对消去器类型、规则和目标构造器，只在同族的完整应用上计算。此规则不自动证明任意 `p` 可判定。

[本模块](DecisionTests.lean)和[跨模块](DecisionForward.lean)样例覆盖计算、投影、嵌套和依赖动机。`axiomField` 引用了公理，`extra` 含第三个字段，均应失败。v2 检查 160 次，通过 44 次，含 106 个独立改动。v5 检查 141 次，通过 22 次，含 114 个独立改动，另检查批量输出。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --decision --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/decision/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --decision --v5 --lean /copy/lean439/bin/lean --save build/decision/v5
```

检查器从支持的语法节点重建对象，不依赖缓存中的 `Expr.Data`，也不核对不影响 α 转换的绑定名称。它不保证模块中其他声明正确，不验证与该条证明无关的数据或缓存元数据，也不验证归档来源。若同时把类型和证明替换成另一对相符的闭项，类型检查仍会通过。

## 空类型与单元素类型

[汇编读取器](../../lean4/cache-nullary.inc)检查形如 `PEmpty.{u} : Sort u` 和 `PUnit.{u} : Sort u` 的族，也支持固定于 `Type` 的形式。按声明结构检查，用户自定义的名字同样适用。要求没有参数、索引、递归字段或嵌套。构造器数必须为零或一，且唯一的构造器不接收字段。数据结构和此前的命题结构有不同的标记和消去规则。

- 空族的消去器只有动机与主参数。单元素族另有一个分支，核对构造器、分支类型、规则体以及与族和动机对应的层级。内部用空指针表示无宇宙参数，与 Lean 的宇宙零分开。
- [计算规则](../../lean4/core-indexed.inc)先将主参数化到弱头范式。只有得到同一个族、同一层级的构造器，才返回分支。未知的数据变量不能套用单构造器命题的 K 规则。[单元素 η 规则](../../lean4/core-unit.inc)单独比较两个值的类型。两侧必须属于同一个已核查的单元素实例，不能把空类型的两个变量视为相同。v5 还要验证 η 标记。
- [本模块](NullaryTests.lean)和[跨模块](NullaryForward.lean)包含不同宇宙的两次实例化、依赖动机、嵌套归约和保持中性的变量。`unsupportedRec` 包含真正的递归字段。v2 的 203 项中通过 70 项，含 121 项篡改测试。v5 的 180 项中通过 35 项，含 139 项篡改测试。两种格式都要求改坏的证明或声明不能通过。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --nullary --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/nullary/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --nullary --v5 --lean /copy/lean439/bin/lean --save build/nullary/v5
```

## 单个全称证明字段

[汇编实现](../../lean4/cache-singleton.inc)核查形如 `S.{u} (A : Sort u) : Prop` 的声明。唯一构造器接收一个证明字段 `∀ x y : A, R.{u} A x y`。被引用的关系必须有已核查的自反构造器和单个索引。两端的顺序、实例层级和声明身份均须匹配。消去器允许独立的动机层级。投影在具体的构造值上可归约，变量上的投影按其精确实例推导类型。

[本地测试](SingletonTests.lean)和[跨模块测试](SingletonForward.lean)覆盖层级零、不同层级的同名实例、不同结构与关系、字段顺序错误、额外字段和把公理当成关系的情况。v2 共 175 项，接受 48 项，含 111 项变异。v5 共 151 项，接受 24 项，含 119 项变异。所有变异都必须无法通过。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --singleton --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/singleton/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --singleton --v5 --lean /copy/lean439/bin/lean --save build/singleton/v5
```

## 乘积与提升类型

[缓存读取器](../../lean4/cache-product.inc)检查一个或两个类型参数、等量独立字段和唯一构造器。形状取自 `Prod`、`PProd`、`PLift`、`ULift`、`PULift`。v2 与 v5 的 `PProd` 结果宇宙分别为 `max u v 1` 和 `max u v`。每份类型、构造器、消去器及其计算规则都须逐节点匹配。声明内的两个层级名须不同，实际调用则允许两者取同一层级。

[投影](../../lean4/core-record.inc)查找被投影对象的具体实例。它要求模块、家族和应用参数数量匹配，按字段序号选择参数或构造器实参。[消去与结构体等式](../../lean4/core-product.inc)把一个或两个投影交给消去分支，支持被消去项是变量的情况。比较 `Pair.mk z.fst z.snd` 和 `z` 时先验证两侧类型，再比较每个字段。两个字段即使类型相同也不能随意互换。

[直接样例](ProductTests.lean)和[跨模块样例](ProductForward.lean)在 Windows 和 Linux 用同一份缓存复测。v2 含原始及压缩输入的 350 项检查，80 项通过，另 270 项预期拒绝或不支持，包含 254 次变异。v5 共 322 项，40 项通过，另 282 项预期拒绝或不支持，包含 274 次变异。批量检查 30 条应通过的定理与 3 条形状不支持的对照。空前导模块所需的 `lcAny` 和 `lcErased` 仅为 v5 编译器提供内部占位类型，证明检查器不把它们设为公理。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --product --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/product/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --product --v5 --lean /copy/lean439/bin/lean --save build/product/v5
```

## 依赖对与子类型

[读取器](../../lean4/cache-product.inc)识别与 `Sigma`、`PSigma` 和 `Subtype` 相同的声明形状。它逐节点核对参数、构造器、消去器、计算规则和宇宙层级。设第一个参数是 `α`，第二个参数是 `β : α → Sort v`。对一个值 `z`，[投影代码](../../lean4/core-record.inc)先构造 `z.1 : α`，再用它得到 `z.2 : β z.1`。在子类型中，`β z.1` 是一个命题。把这个证明字段改成 `∀ x, β x` 会改变结构，当前实现会拒绝这种替换。

[直接样例](DependentTests.lean)和[跨模块样例](DependentForward.lean)覆盖相同和不同层级、投影、消去、结构体等式与错误字段。4.19 的 v2 输入共做 274 项检查，接受 68 项，包含 188 项变异。4.39 的 v5 输入共做 243 项检查，接受 34 项，包含 200 项变异。所有变异都未通过。v5 单独对整个主样例模块执行 `--all`，共 28 条定理，24 条通过，4 条标为不支持。Windows 和 Linux 均使用同一组样例。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --dependent --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/dependent/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --dependent --v5 --lean /copy/lean439/bin/lean --save build/dependent/v5
```

## 零与后继

[缓存读取器](../../lean4/cache-peano.inc)支持一个无参数、无索引、非互递归的 `N : Type`。第一个构造器 `z : N` 没有字段，另一个构造器 `s : N → N` 恰有一个递归字段。检查器按同模块的声明和完整类型识别该形状。构造器的拼写可以不同，两个形状相同的声明仍然是不同的类型。

给定 `M : N → Sort u`、`a : M z`、`b : ∀ i, M i → M (s i)`，消去器 `R M a b` 的结果类型为 `∀ n, M n`。它的两个计算规则必须分别匹配以下形式。

```text
R M a b z     → a
R M a b (s i) → b i (R M a b i)
```

[归约代码](../../lean4/core-peano.inc)仅对完整应用和该声明的构造器求值，递归时传入前驱。对变量保持原应用。此项支持不包括任意递归类型、二叉树、自然数字面量和通用算术求值。

[主样例](PeanoTests.lean)和[导入样例](PeanoForward.lean)验证递归归约、依赖动机、不同层级和跨模块使用。v2 完成 188 项检查，42 项通过，其余包括 132 个变异样例。v5 完成 168 项检查，21 项通过，其余包括 140 个变异样例。所有变异都被拒绝或标为不支持，包含改变递归头、实参、层级与证明体。v5 的主样例批量检查中有 13 项通过，另有 3 项超出支持范围。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --peano --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/peano/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --peano --v5 --lean /copy/lean439/bin/lean --save build/peano/v5
```

## 自然数索引上的证明

[汇编读取器](../../lean4/cache-order.inc)识别一种递归命题 `R : N → N → Prop`，其中 `N` 必须通过[零与后继](#零与后继)的检查。固定参数是起点 `n`，变化的索引是终点 `k`。两个构造器必须具有下列类型。类型名与构造器名可变，后继必须来自同一个 `N` 的第二个构造器。即使只用第一支，整个声明也要检查。

```text
base : ∀ n, R n n
more : ∀ n k, R n k → R n (succ k)
```

对给定起点 `n`，归纳命题 `M : ∀ k, R n k → Prop` 可以依赖终点和证明本身。检查器核对消去器的参数、两个分支、主证明及返回类型。对 4.19 的原始缓存和压缩缓存，还要核对两个规则的完整右端，再允许[内核](../../lean4/core-peano.inc)执行以下计算。主证明未知时保持原式。

```text
rec n M b s n (base n)     ↦ b
rec n M b s (succ k) (more n k h) ↦ s k h (rec n M b s k h)
```

4.39 的这类 v5 缓存没有保存计算规则。该路径要求规则表为空，只用通过检查的消去器类型，不能依赖上面两条计算等式。此处仅支持向 `Prop` 的消去。

[OrderTests.lean](OrderTests.lean)涵盖传递性、依赖归纳、反向推理和两个不同的自然数类型。每步跳两次、起点固定为零、原地递归、缺少或增加构造器、用普通定义代替后继的六例均不接受。[OrderForward.lean](OrderForward.lean)另测七条跨模块证明，包含在本地为外部 `N` 定义关系与互相转换两个关系。按[分支测试](branches.py)使用 `--order` 选择该组。

```sh
python3 tests/core-check/branches.py --order build/lean4/lean-cache-check --prepared build/order/v2
python3 tests/core-check/branches.py --order build/lean4/lean-v5-check --v5 --prepared build/order/v5
```

4.19 共 499 项，64 次通过，435 次拒绝或不支持，含 409 次独立篡改。4.39 共 384 项，32 次通过，352 次拒绝或不支持，含 331 次独立篡改。两组的改坏样本均未通过。调用次数包含不同输入格式及不同依赖配置下的复验。

## 可选值、链表与和类型

[汇编读取器](../../lean4/cache-variant.inc)对照类型、两个构造器、消去器和两条计算规则的完整表达式。表中使用常见的类型名说明形状。自定义类型即使同名，也要通过相同检查。

| 无索引的类型 | 第一个构造器 | 第二个构造器 | 消去时第二个分支得到的参数 |
| --- | --- | --- | --- |
| `Option α` | `none` | `some x` | `x` |
| `List α` | `nil` | `cons x xs` | `x`、`xs`、对 `xs` 的递归结果 |
| `Sum α β` | `inl x` | `inr y` | `y` |
| `PSum α β` | `inl x` | `inr y` | `y` |

前三类的参数属于 `Type`，`PSum` 的参数可属于任意 `Sort`。后两类的左分支接收 `x`。两级形参和动机层级必须有不同的名字，实际使用时允许实例化到相同层级。所有声明、构造器和规则都要对应同一模块中的同一类型。两个构造器的字段数量和顺序固定，只有链表的尾部可以递归。

[归约器](../../lean4/core-variant.inc)只对完整应用计算，主项是变量时保留原表达式。链表规则把 `rec A M n c (cons A x xs)` 归约到 `c x xs (rec A M n c xs)`。构造递归应用时先保留尾部引用。只有分支需要递归结果时才继续归约。二叉树、互递归、交换字段、额外构造器和更高的结果宇宙都超出了这里的范围。

[本地样例](VariantTests.lean)和[跨模块样例](VariantForward.lean)包含依赖消去、不同实例的同名构造器、左右分支、折叠和拒绝测试。v2 运行 472 次，接受 78 次，含 374 次独立篡改。v5 运行 447 次，接受 39 次，含 398 次独立篡改。所有篡改均被拒绝或标为不支持。另用 v5 批量检查主模块，29 条通过、5 条不支持。v5 编译器在空前导模块中需要 `lcAny` 和 `lcErased` 占位符，检查器不会使用这些公理。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --variant --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/variant/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --variant --v5 --lean /copy/lean439/bin/lean --save build/variant/v5
```

## 单字段运算与谓词

[声明检查](../../lean4/cache-operation.inc)支持一个类型参数、一个构造器、一个字段的非递归结构。类型、构造器、消去器和计算规则要使用同一组参数和字段。逐层核对绑定变量的位置、所属模块、宇宙和安全标志。下表中的标准库名字只用于说明形状。

| 参数与结构的宇宙 | 允许的字段类型 | 对应样例 |
| --- | --- | --- |
| `A : Sort u`，结构属于 `Sort (max 1 u)` | `A` | `Inhabited` |
| `A : Type u`，结构属于 `Type u` | `A`、`A → A`、`A → A → A` | `Zero`、`Neg`、`Mul` |
| 同上 | `A → Prop`、`A → A → Prop` | `Set`、`LT`、`LE` |
| 同上 | `A → B`、`A → A → B` | 返回自然数的度量、`BEq` |
| 同上 | `C.{u} A` | 用链表存储元素的 `Array` |

`B` 必须解析到已经检查的无宇宙参数、两个或三个构造器的数据类型，例如 `Bool`、`Nat` 或 `Ordering`。`C` 限于已检查的可选值或链表形状。准备外部字段时不登记尚未核查完的结构，禁止循环引用。投影时用实际的 `A` 实例化构造器记录的字段类型。结构 η 与中性值的消去复用[乘积规则](../../lean4/core-product.inc)。存在第二个字段、参数位置错误和更高阶字段时，这组规则不能应用。

[本地测试](OperationTests.lean)和[跨模块测试](OperationForward.lean)同时检查合法输入、未支持的结构及被修改的文件。v2 原始文件和归档共 616 项，通过 112 项，含 478 次独立修改。v5 分片共 587 项，通过 56 项，含 518 次独立修改。所有修改均被拒绝或标为暂不支持。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --operation --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/operation/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --operation --v5 --lean /copy/lean439/bin/lean --save build/operation/v5
```

## 双参数单字段结构

[双参数规则](../../lean4/cache-dual.inc)将参数和构造器字段分开计数。`R A B` 有两个参数，`R.mk A B f` 有三个实参，`R.rec A B M k z` 则有五个。只有字段 0 可供投影。验证时逐一匹配构造器、依赖动机的分支、计算规则右端和消去器的参数位置。两个形式宇宙必须不同，即使这次给定的实际层级相同。

| 参数 | 结果 | 字段类型 |
| --- | --- | --- |
| `A : Type u`，`B : Type v` | `Sort (max (u+1) (v+1))` | `B → A → Prop`、`A → B → Prop`、`A → B → B`、`A → B → A`、`A → B` |
| `A : outParam (Type u)`，`B : Type v` | 同上 | `B → A → Prop` |
| `A : Sort u`，`B : Sort v` | `Sort (max 1 u v)` | `A → B`，其中零个或一个参数的类型可由透明恒等定义标记 |

例如 `Membership` 的构造器与结构使用 `outParam`，保存的消去器使用展开后的参数类型。检查器沿导入图查找标记定义，核对它恰有一个宇宙形式参数、精确的层级、类型 `Sort w → Sort w` 和函数体 `fun X => X`，再用内核核对类型。不能用公理替代它。`semiOutParam` 也走这一路径。对 `Sort (max 1 u v)` 的两种结合顺序分别检查。

对于 `x : R A B`，字段类型中松散的 `#0` 表示 `B`，`#1` 表示 `A`。[投影检查](../../lean4/core-record.inc)把两者[同时代入](../../lean4/expr-instantiate.inc)，经过内部绑定时提升对应的变量。构造器上的投影则直接取得末尾的 `f`。结构 η 比较仍要求主体类型、声明、实际参数和投影都匹配。

[本地测试](DualTests.lean)中有 34 条通过和 4 条暂不支持。[跨模块测试](DualForward.lean)的 6 条在依赖可见时通过，缺少依赖时均不能通过。v2 原始文件和归档共 751 项，通过 92 项，含 639 次独立修改。v5 分片共 731 项，通过 46 项，含 675 次独立修改。修改参数次序、标记定义、宇宙、字段数、投影序号、两个函数的顺序或消去规则均不能通过。

```sh
python3 -B tests/core-check/branches.py build/lean4/lean-cache-check --dual --lean /copy/lean419/bin/lean --leantar /copy/bin/leantar --save build/dual/v2
python3 -B tests/core-check/branches.py build/lean4/lean-v5-check --dual --v5 --lean /copy/lean439/bin/lean --save build/dual/v5
```

## 重复的声明查找

[名称查找表](../../lean4/cache-resolve.inc)只在当前根定理的验证期间有效。512 个槽分别保存调用模块视图、该视图内的序列化名字地址、提供者和原始记录位置。首次查找仍检查名字链、可达性和唯一性。命中需要两个键完全相同，槽冲突时重新扫描。构造器与父声明之间的反向引用要求提供者在本模块。失败的查找不会进入表中。

表中不保存验证结论、替换后的类型或证明对象。每次引用仍要检查活跃路径、实际宇宙参数、声明形状和证明。批量模式在下一条根定理之前清空表。扫描预算只扣除实际扫描的名字槽，在减法前检查余额，避免候选规则失败后额度回绕。读取期间必须保持文件和导入关系不变。

第 80 阶段为多模块 v5 批量检查增加[图内名称索引](../../lean4/cache-names.inc)，每个候选需核对来源、可达性和完整名称。若无法完整建表则回到原有的线性查找。索引只保存声明的位置，单条根定理的解析缓存仍然按上述规则清空。内核对重建常量改用编号定位，并在取类型前核对对象身份。固定的 4.19 样本仍有 412 / 1,612 通过。

## 测试结果

[relations.py](relations.py) 对自定义关系、结构中的蕴含和跨模块调用做了 191 次检查，96 次通过，95 次拒绝或不支持，包括 73 处独立修改。下面一组命令生成包含原始和归档输入的可复制测试目录。省去 `--leantar` 时仅测原始输入。

```sh
python3 tests/core-check/relations.py build/lean4/lean-cache-check --lean /path/to/lean --leantar /path/to/leantar --save relation-samples
python3 tests/core-check/relations.py build/lean4/lean-cache-check --prepared relation-samples
LEAN_PATH=relation-samples build/lean4/lean-cache-check relation-samples/RelationForward.olean chained --lean-path
```

[imported.py](imported.py) 从固定的六个 Mathlib 归档恢复模块，另指定 Lean 4.19.0 的 Init、Init.Prelude、Init.Core 和 Init.PropLemmas。对每个根只传入其余九个模块的映射。Init 提供导入边，计数覆盖另外九个模块。通过集合[逐条锁定](imported-passed.tsv)，仅用于回归测试。该清单不进入产品。

| 显式提供依赖，两个平台结果相同 | 第 28 阶段 | 第 29 阶段 | 第 41 阶段 | 第 44 阶段 | 第 45 阶段 | 第 46 阶段 | 第 51 阶段 | 第 52 阶段 | 第 60 阶段 | 第 67 阶段 | 第 68 阶段 | 第 79 阶段 | 第 82 阶段 | 第 83 阶段 | 第 86 阶段 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 六个 Mathlib 模块 | 7 / 817 | 36 / 817 | 47 / 817 | 49 / 817 | 79 / 817 | 91 / 817 | 94 / 817 | 95 / 817 | 97 / 817 | 105 / 817 | 105 / 817 | 108 / 817 | 113 / 817 | 116 / 817 | 116 / 817 |
| 三个 Init 子模块 | 20 / 795 | 114 / 795 | 144 / 795 | 167 / 795 | 203 / 795 | 234 / 795 | 239 / 795 | 250 / 795 | 266 / 795 | 273 / 795 | 274 / 795 | 304 / 795 | 314 / 795 | 316 / 795 | 319 / 795 |

第 44 阶段中，Mathlib.Logic.Basic 通过 35 条，Equiv.Defs 通过 7 条，Function.Basic 通过 5 条，Lemmas 通过 2 条。Nonempty 和 Unique 尚无通过项。817 条记录在原始和压缩输入上的判定全部一致。该测试只给出十个固定模块。自动搜索完整导入图和不提供外部依赖的结果另计。

第 45 阶段中，Mathlib.Logic.Basic 通过 57 条，Nonempty 通过 8 条，Equiv.Defs、Function.Basic、Lemmas 和 Unique 分别为 7、5、2 和 0 条。Init.Prelude 通过 25 条，Core 通过 113 条，PropLemmas 通过 65 条。旧版通过的 216 条全部保留。

第 46 阶段保留全部 282 条通过项。Mathlib.Logic.Basic 增至 64 条，Function.Basic 增至 10 条，其余四个模块不变。Init.Prelude、Core、PropLemmas 分别为 29、125、80 条。

第 51 阶段保留了第 46 阶段的 325 项。新增的 8 项中有 5 项涉及 `PUnit`，另外 3 项分别是 `ofBoolUsing_eq_false`、`ne_true_of_eq_false` 和 `of_decide_eq_false`。六个 Mathlib 模块中 Equiv.Defs 增至 10 条，另外五个模块不变。三个 Init 子模块分别通过 31、128、80 条。

第 52 阶段新增 `Mathlib.Logic.Nonempty` 的 `subsingleton_of_not_nonempty` 和 `Init.Core` 的 11 条，包含 `Subsingleton.elim` 和 `Subsingleton.helim`。合计保留 333 条并增加 12 条。两种 Mathlib 输入的逐条结果仍一致。

第 60 阶段保留此前全部 345 项并增加 18 项。`Mathlib.Logic.Nonempty` 中新增 `nonempty_plift` 和 `nonempty_ulift`。`Init.Prelude`、`Init.Core` 和 `Init.PropLemmas` 分别通过 35、151 和 80 条。Windows 与 Linux 均通过 363 项，两种 Mathlib 输入逐条一致。

第 67 阶段增加 15 条，通过数达到 378。三个 Init 模块分别通过 36、157 和 80 条。六个 Mathlib 模块增加 8 条，原始文件和压缩归档的逐条结果相同。

第 68 阶段增加 `Init.Core` 中的 `Nat.succ.inj`。固定输入通过 379 条，包含 105 条 Mathlib 和 274 条 Init 定理。

第 79 阶段增加 33 条。六个 Mathlib 模块新增 `Function.isPartialInv_left`、`nonempty_psum`、`nonempty_sum`。`Init.Prelude` 新增 12 条，`Init.Core` 新增 18 条。旧的 379 条全部保留，总计通过 412 / 1,612。

第 82 阶段保留此前的 412 条，新增 15 条，通过 427 / 1,612。Mathlib 新增 `Nonempty.elim_to_inhabited`、`PUnit.default_eq_unit`、`Pi.default_apply`、`Pi.default_def` 和 `Unique.mk'._proof_1`。Init 新增 10 条，包括 `Array.mk.inj` 和 `Task.pure.inj`。六个 Mathlib 模块的 817 对原始与归档结果仍一致。不提供外部依赖时仅通过 4 条。

第 83 阶段通过 432 / 1,612 条，保留原有 427 条。新增 `Init.PropLemmas` 中的 `ne_of_mem_of_not_mem`、`ne_of_mem_of_not_mem'` 和 `Mathlib.Logic.Basic` 中的 `Membership.mem.ne_of_not_mem`、`Membership.mem.ne_of_not_mem'`、`forall_mem_comm`。

第 86 阶段通过 435 / 1,612 条，保留原有 432 条。新增 `Init.Prelude` 中的 `Nat.le_refl`、`Nat.le_step`、`Nat.le_succ`。

[native.py](native.py) 用官方 Lean 4.19 编译[结构样例](RecordTests.lean)、[跨模块样例](RecordForward.lean)等，再清空可执行文件搜索路径，独立验证 81 次。36 次通过，39 次拒绝或不支持，6 次输入错误。包括 72 个模块的跨位图字边界测试、传递导入、包优先级、循环和重名，以及对索引、类型、构造器、结构元数据、定义体的 28 项单独修改。两平台可共用同一份样例。

```sh
python3 tests/core-check/native.py build/lean4/lean-cache-check --lean /path/to/lean --save fixtures
python3 tests/core-check/native.py build/lean4/lean-cache-check --prepared fixtures
```

[cache.sh](cache.sh) 核对固定提交和 leantar 版本，检查二进制的未解析符号和动态加载段，再用官方 Lean 编译 [cacheCases.lean](cacheCases.lean)。[cache.py](cache.py) 使用数值与 JSON 两类 trace 生成 LTAR、LTR2 两种归档。归档测试在只含待测文件的临时目录中运行，清空 PATH，并确认目录中没有生成解压文件。

168 次调用中，64 次通过，68 次拒绝或不支持，36 次报告输入错误。三种输入格式各验证 17 条原始定理。覆盖一次引用、多层依赖、共享引用、数值和符号宇宙、两个宇宙实参换序。可用同类型的已检查安全定义替换定理引用。替换定义体或设置不允许的安全标记后，原始与压缩输入都被拒绝。测试也覆盖缺失引用、重名、损坏的名称、自引用、双向依赖环及不匹配的宇宙实参。用正式版 Lean 编译 33 条串联定理，原始和压缩模块均通过前 32 层的检查，拒绝第 33 层。

[imports.sh](imports.sh) 另用固定 Lean 编译三个无 Prelude 依赖的模块，形成根、中间和叶三层真实缓存。16 次端到端调用覆盖直接引用、传递引用、符号宇宙以及 `.olean`、LTAR 混用；拒绝缺少中间或叶模块、用未导入逻辑名注入相同映像、重复逻辑名、跨模块同名声明、截断缓存和等长篡改产生的导入环。官方 Lean 只生成测试缓存，产品命令在清空外部搜索路径后独立读取并检查。

`CacheCore.usesEqual` 把两个宇宙参数都实例化为 1。即便参数值相同会掩盖原始声明中的层级错误，篡改后的通用证明仍在第一轮检查被拒绝。`CacheCore.usesPerm` 按 v、u 传递宇宙参数，通过后再把缓存中的顺序换成 u、v，原始模块和压缩模块均会被拒绝。

`CacheCore.twoLevels` 同时声明 `α : Sort u` 与 `β : Sort v`。仅把证明中的第一个绑定域改成 `Sort v`，保持声明类型不变，原始和压缩模块都被拒绝。将声明参数表清空或只留下 v 也会被拒绝。测试还覆盖重复参数与循环链表。另由官方 Lean 编译两条分别含 64 和 65 个宇宙参数的有效定理。检查器通过前者，按资源上限拒绝后者。

反例分别替换证明或期望类型，并在原始模块和重新压缩的归档上复测。其他反例包括把函数体的变量从假设改成命题、以 Sort 1 冒充命题、引用未支持的常量、变量越界、循环指针、格式或提交标记错误以及文件截断。测试不把超时、崩溃或内部所有权错误算作正常拒绝。

## 真实发布缓存

`make test-cache-check-init LEAN=/path/to/lean` 检查正式版 `Init.Core` 的 `imp_intro` 和 `Init.PropLemmas` 的 `forall_imp`。引用其他常量的 `imp_self` 目前会被拒绝。

`make test-cache-check-real` 使用[固定清单](../../mathlib4/catalog-full-corpus.tsv)中的六个 Mathlib.Logic 模块。依赖与下载命令见[接续说明](../../CONTINUE_HERE.md)。官方工具只负责解包出对照输入和枚举定理名称。每条定理分别由汇编命令从 .olean 和 .ltar 独立重建检查。817 条记录的返回码和诊断均一致。仅给单模块时，两种输入分别通过 `BAll.imp_left`、`BAll.imp_right`、`Fact.out` 和 `Fact.elim`，其余 813 条均引用外部声明。这是新内核的专项检查。旧的带签名重放结果单独保留。

```sh
build/lean4/lean-cache-check "$LTAR_CORPUS/77630a22038b946a.ltar" BAll.imp_left
build/lean4/lean-cache-check "$LTAR_CORPUS/77630a22038b946a.ltar" BAll.imp_right
build/lean4/lean-cache-check "$LTAR_CORPUS/77630a22038b946a.ltar" Fact.out
build/lean4/lean-cache-check "$LTAR_CORPUS/77630a22038b946a.ltar" Fact.elim
```

## 对缓存依赖的独立统计

[统计脚本](dependencies.py)只分析固定版本、经校验的测试输入，遍历声明类型和证明体中可达的 Expr.const 与 Expr.proj，以保留字符串和数字区别的名称分量序列识别声明。按一条定理引用的名称集合计数，直接引用同一名称多次只计一次。统计不追踪传递依赖，也不判定证明正确性。

| 输入 | 定理数 | 含外部引用 | 仅含本模块引用 | 没有引用 | 其中引用外部 Eq |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1,471 个工具链模块 | 48,940 | 48,756 | 182 | 2 | 44,227 |
| 6 个 Mathlib.Logic 模块 | 817 | 813 | 2 | 2 | 549 |

`make test-cache-dependencies` 复验工具链一行，`make test-cache-check-real` 复验 Mathlib 一行。仅含本模块引用的定理都至少依赖一项非定理声明。Mathlib 中两条分别为 `Fact.out` 和 `Fact.elim`，两者都依赖归纳类型 `Fact`。工具链中没有引用的两条是 `imp_intro` 和 `forall_imp`。
