# 独立汇编内核和命令行

本阶段在 Linux x86-64 上从 GNU 汇编构建一个可运行的 Lean 4.19.0 子集。源码、缓存和编译三条路径各有明确的输入范围。构建命令从仓库根目录运行。

```sh
make lean-assembly cache-check
build/lean4/lean --version
build/lean4/lean tests/frontend/core/accept.lean
build/lean4/lean tests/frontend/accept/goal-combinators.lean
build/lean4/lean --compile-u64 tests/uint64/modules/let-branch.lean > /tmp/word.s
as --64 /tmp/word.s -o /tmp/word.o
```

| 入口 | 处理的输入 | 当前边界 |
| --- | --- | --- |
| `lean`，首个词为 `theorem` | [命题逻辑和策略](../lean/frontend/README.md) | 使用受限命题检查器，未将策略证明翻译成新内核的 Expr |
| `lean`，首个词为 `example` 或 `def` | [闭合依赖类型及已验定义](../lean/frontend/CORE.md) | 同一文件可以透明引用先前已验的非递归定义。没有全局声明环境 |
| `lean --compile-u64` | [UInt64 函数](UINT64-COMPILER.md) | 输出 GNU 汇编，需汇编器和链接器生成可执行程序 |
| `lean --compile-u64-o` | 同一 UInt64 子集 | 直接写出本机的可链接目标文件 |
| `lean --disassemble-u64-o` | 上一行直接生成的目标文件 | 读取并检查本平台格式，恢复 GNU 汇编 |
| `lean-cache-check ROOT THEOREM [MODULE=FILE ...]` | [指定缓存中的一条定理](../tests/core-check/cache.md) | 文件可为原始模块或单模块压缩归档。显式提供最多 31 个依赖，或改用 `--lean-path` 读取普通导入图，含根最多 1,024 个模块 |

`lean` 的三种模式链接在同一个静态 ELF 中，不启动外部 Lean。命题与依赖类型两种语法暂时不能混排。检查器不会在错误后换用另一个解析器重试。为单独验证各部分，仍提供 `lean-check`、`lean-core-check`、`lean-u64-compile` 三个命令。Elan 安装测试把统一命令装到本地工具链的 `bin/lean`，清空可搜索的系统命令路径后分别检查正确与错误源码、编译函数，再运行生成的 ELF。

## 运行时

- [字符串](string-core.md)支持 UTF-8 校验、无效序列替换、字符位置、修改、拼接、列表和字节数组转换、比较、散列及整数格式化。`bin/lean-runtime-check strings` 单独测试这些操作中的核心路径。
- [闭包调用及惰性值](closure.md)支持固定和数组传参，部分应用及多余参数，共享捕获引用和单次求值。可运行 `bin/lean-runtime-check` 进行便携自测。
- [内存管理](standalone-memory.md)使用 Linux 系统调用，负责分配、心跳、跨线程引用计数、常驻标记及迭代释放。对象图可以包含共享节点。
- [自然数](nat-arith.md)以立即数或独立管理的 64 位字数组表示。[数组](array-core.md)在写入前区分独占与共享状态。
- [表达式构造器](expr-construct.s)覆盖 `lean_expr_mk_` 前缀下的 bvar、fvar、mvar、sort、const、app、lambda、forall、let、lit、mdata、proj。它们接管传入引用，按 [Expr.lean](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Expr.lean#L469-L512) 重算缓存字。`lean_expr_data` 借用对象读取缓存字。`l_Lean_mkLet` 保留 nonDep，内核入口按上游把它清零。
- [层级构造器](level-construct.md)保存层级的散列、深度和存在性标志。[二元散列](mix-hash.s)和字符串散列均由汇编实现。
- 两个静态库的内存所有权不同。`liblean-asm-standalone.a` 包含独立分配器、自然数运算和内核，排除依赖 libc++ 的 UTF-8 适配器。`liblean-asm-runtime.a` 供官方 ABI 对照，使用宿主分配器。两个分配器不能相互回收对方的对象。
- 非法的绑定变量下标会使 `idx+1` 超出 20 位。此处直接拒绝并退出 1。固定发行版默认会报告断言并返回计算字段为零的节点，两者在这项越界处理上不同。

## 类型检查

[core-check.s](core-check.s) 提供以下项目内部 API。参数须为由兼容构造器生成的有效无环对象，不能传入未重定位的缓存指针或任意字节。缓存命令先检查指针范围和布局并逐节点重建。

| API | 返回值与所有权 |
| --- | --- |
| `asm_core_infer(term)` | 借用闭项，返回拥有的类型对象，失败返回空指针 |
| `asm_core_check(term, expected)` | 借用两项，先确认期望类型良构，再比较推断类型和期望类型。通过返回 1，否则返回 0 |

缓存检查器内部使用 `asm_core_check_env(term, expected, table, count)`。它借用一份由调用方先行验证的常量表，每条 16 字节，依次存放 Expr.const 对象和该实例的闭类型指针。常量对象必须精确匹配，查表计入内核访问预算。缺项和有松散绑定变量的类型均会被拒绝。此内部入口信任调用方提供的类型声明，不能把未验证的缓存条目直接放入表中。两个公开检查入口始终使用空表，单次检查不修改全局内核状态。

`make test-core-env` 在普通和原子引用计数下交替执行 1,000 轮测试，覆盖同名常量身份、无环境时的拒绝、绑定变量捕获、表范围、应用及对象释放。[缓存读入和验证步骤](../tests/core-check/cache.md)另有端到端测试。

局部环境存放在引入绑定之前的上下文中。查询索引 i 的变量时，将其类型中的松散变量提升 i+1。检查应用时，先把函数类型归约至弱头范式，核对参数类型，再将实参代入余域。检查 let 时先验声明类型和初值，即使正文未引用它也会检查。Π 类型使用 imax，余域属于 Prop 时整个 Π 也属于 Prop。

类型转换支持 α、β、ζ、函数 η 和证明无关性的部分情形。η 展开需要先核对中性函数的定义域。两个不同的证明可以等同，前提是第一项的类型属于 Prop，且第二项的类型与该命题定义相等。普通数据和不同的命题不会因共享某个类型而被判相等。

数值宇宙支持 zero、succ、max、imax，实际构造的数值层级以 1,024 为上限。检查器可比较声明绑定的刚性宇宙参数，遇到含参数的表达式会保留符号。结构比较失败时，由[层级等价检查](core-level.inc)处理至多七个刚性参数。该路径同时用于 Sort 转换和索引归纳族实例比较。参数名按完整结构比较，缓存散列只用于快速排除。暂不求解存在元变量的宇宙约束。见[原理与对照测试](../tests/core-check/README.md#刚性宇宙层级)。

检查器拒绝深度字段已饱和的输入。每次调用为递归检查、归约和层级遍历分配 100,000 次访问预算，并设置相对入口 256 KiB 的递归栈检查线。子程序还有自己的资源开销。这些限制可能拒绝合法项。

缓存入口会检查安全定义的类型和定义体并展开。它还会核对有限的 Prop 归纳声明、构造器类型和字段顺序，建立仅在本次检验中使用的结构表。内部入口 `asm_core_check_env_records` 在 R8 额外接收这张受信表，原有无表入口仍拒绝投影。仅当被投影项的类型以已登记的结构为头时才推导字段类型，只有对登记构造器的投影才做 ι 归约。支持两类字段，分别为参数命题 `Pᵢ` 和蕴含 `Pᵢ → Pⱼ`。

[带索引的关系](cache-indexed.inc)使用独立的有限规则。内部入口 `asm_core_check_env_rules` 使用 R8 指向结构表、R9 指向消去规则表，原入口不提供的表为空。支持同一类型的两个端点和类型随索引变化的两个端点。两种关系都要求唯一构造器只给出自反证明。无参数的空命题和单元素命题可使用各自的依赖消去规则。[归约器](core-indexed.inc)先验证参数个数，再使用已登记的消去规则，区分构造器应用和同端点的受限 K 归约。层级上的 `imax 0 u` 和 `imax u u` 可化简为 `u`。详见[缓存检查](../tests/core-check/cache.md)。一般归纳族、通用递归器、商类型和依赖字段仍待实现。

缓存专用内部入口 `asm_core_check_numbered` 另在 R10 借用已核查的归纳族表。重建常量时，表项 i 使用从 1 开始的 `Name.num anonymous (i+1)`。查表时既要检查编号范围，又要验证表项内的常量与当前对象为同一指针。编号缺失或错误时直接失败。常规入口继续按对象身份顺序查找。缓存入口在证明未通过且 100,000 次访问已用完时返回 -1，供上层归类为暂不支持。该返回值不能发布为已验证的声明。

[单元素类型的 η 规则](core-unit.inc)只接受同一已核查实例的两个值，必须无参数、无索引、仅有一个无字段的构造器。等式的 K 归约会在当前局部环境中检查端点的定义相等性，异构相等先检查端点的类型。详见[等式消去](../tests/core-check/cache.md#普通相等与异构相等的消去)。

带有两个构造器时，[声明表](cache-branch.inc)分别记录类型、两侧构造器以及模块视图。`J_KIND` 区分分支、见证和已有的单支规则，`J_ARITY` 决定是否计算。无字段数据类型的四参应用和旧版命题的六参应用可触发[分支归约](core-branch.inc)。未完全应用、变量和未保存计算规则的情况保持中性。详见[样例和约束](../tests/core-check/cache.md#两个构造器的分支)。

[自然数索引上的证明](cache-order.inc)由 `BR_ORDER` 标记。验证关系前先核对索引所属的零与后继类型。两个分支共享同一个起点，递归分支的终点只允许应用一次原类型的后继。消去器只返回命题。[计算](core-peano.inc)还要求缓存给出并通过两条规则的检查。详见[样例与版本差异](../tests/core-check/cache.md#自然数索引上的证明)。

[三分支枚举与同类型字段](cache-alternatives.inc)由分支描述符中的 `BR_SHAPE` 区分。前者要求三条无字段规则，后者让两支各接收同一外部数据类型的一个值。只有完整应用能计算。[见证归约](core-witness.inc)区分 `J_REFLECT` 使用的分支表和一般见证使用的索引表，两者分别按各自声明的偏移取构造器。详见[案例和反例](../tests/core-check/cache.md#三分支枚举与同类型字段)。

[见证声明](cache-witness.inc)使用单独的 `J_WITNESS` 标记。4.19 的 `J_ARITY` 为 4 或 5，[执行分支](core-witness.inc)取得一个字段或两个依赖字段。4.39 的相应消去器没有保存规则，`J_ARITY` 为 0。详见[见证与依赖字段](../tests/core-check/cache.md#见证与依赖字段)。

[可判定命题](cache-decision.inc)使用 `BR_DATA` 和 `BR_PRED` 保存验证过的外部常量。双构造器时消去器接收五个参数，选中分支后再交给它一个证明。单构造器时 `J_REFLECT` 对应四参消去器，分支接收值和依赖这个值的证明。`REC_REFLECT` 将投影关联至同一声明。详见[测试形状与边界](../tests/core-check/cache.md#可判定命题)。

[乘积与提升类型](cache-product.inc)的实例键包含一个或两个宇宙参数，消去器另有动机层级。字段类型是对应参数。[投影](core-record.inc)验证完整应用和声明所在模块。[结构体等式](core-product.inc)只在恰有一边是完全应用的构造器时尝试，先比较实例与两侧类型，再逐字段比较另一边的投影。消去器可对中性值使用同一组投影。详见[验证边界](../tests/core-check/cache.md#乘积与提升类型)。

[单字段运算与谓词](cache-operation.inc)复用乘积结构的消去和 η 规则。`IX_DOMAIN` 在已核查的构造器类型中借用字段类型，投影时用 `lean_expr_instantiate1` 代入实参。返回另一种数据或包装容器时还要验证外部归纳声明和宇宙。具体限制见[九种形状](../tests/core-check/cache.md#单字段运算与谓词)。

[双参数单字段结构](cache-dual.inc)的参数个数和字段个数分别保存在 `IX_PARAMS` 与 `IX_FIELDS`。构造器投影从末尾字段取值。类型投影使用 `asm_expr_instantiate_pair`，在一次遍历中将 `B` 和 `A` 同时代入松散变量 `#0` 和 `#1`。标记参数的透明定义必须逐项核查。详见[结构限制与反例](../tests/core-check/cache.md#双参数单字段结构)。

[依赖对与子类型](../tests/core-check/cache.md#依赖对与子类型)有两个字段。第二个字段的类型取决于第一个字段的值。内核在检查第二次投影时，把同一对象的第一次投影传入类型族。对任意对象和构造器应用，都必须先匹配模块、声明和实例的参数数量。

[零与后继](core-peano.inc)支持在前驱上递归。[可选值、链表与和类型](core-variant.inc)支持实例化后的分支，其中只有[已核查的链表形状](cache-variant.inc)支持在尾部递归。两个归约器都检查构造器身份，变量上的消去保持中性。完整规则和反例见[缓存检查](../tests/core-check/cache.md#可选值、链表与和类型)。

## 对照

```sh
make test-core-static test-lean-assembly test-installed-assembly-toolchain
make test-expr-construct-oracle test-core-oracle test-core-source-matrix LEAN=/path/to/lean
```

独立测试强制将整个静态库链入无启动文件的 ELF，用 nm 和 readelf 检查未解析符号及动态段，再进行 1,024 轮证明、拒绝、β 归约和对象释放检查。另测共享层级图、1,024 层数值宇宙的嵌套函数及非法下标。

[构造器对照驱动](expr-construct-oracle.c) 分别链接固定版 Lean、汇编构造器与官方分配器、独立汇编静态库。三次运行的 14,649 条记录逐字节相同，涉及对象布局、引用和心跳、全部构造器、含 NUL 的 UTF-8 字符串、大自然数、共享子树与深度饱和。C 仅用来构造输入和观测结果。闭项、源码和缓存另有[内核对照](../tests/core-check/README.md)及[缓存对照](../tests/core-check/cache.md)。
