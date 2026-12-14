# 从 Lean 缓存检查一条闭证明

`lean-cache-check FILE THEOREM` 读取一个 Lean 4.19.0 的 `.olean` 模块，或从 leantar 0.1.15 的 `.ltar` 归档中解码模块。它按全名定位声明，要求记录属于定理，重新构造声明类型和证明的表达式树，再由汇编内核检查声明类型属于 Prop、证明符合声明类型。检查程序是 Linux x86-64 静态可执行文件。运行时不需要安装 Lean 或 leantar。

## 构建与复现

在仓库根目录执行以下命令。准备测试样本需要官方 Lean、leantar、Python 3 和 GNU Binutils。下例使用默认构建目录。

```sh
make cache-check
make test-cache-check-oracle LEAN=/path/to/lean LEANTAR=/path/to/leantar

build/lean4/lean-cache-check build/lean4/cache-oracle/CacheCases.olean CacheCore.apply
build/lean4/lean-cache-check build/lean4/cache-oracle/CacheCases.ltar CacheCore.apply
build/lean4/lean-cache-check build/lean4/cache-oracle/Modern.ltar CacheCore.localStep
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

声明类型与证明共享 65,536 个展开节点的上限，沿表达式及宇宙指针的递归深度上限为 256 层。重建时重复引用的子树会重复计数。汇编内核本身还有深度、工作量和宇宙大小限制。

命令只检查所选文件中的指定定理。它不解析被引用常量的环境，不跟随导入，不支持待求解的宇宙元变量，也未实现完整的 Lean 类型转换规则。只要证明引用其他声明，即使声明同在这个文件中，也会在当前片段外。退出码 1 本身不能证明一个命题为假。

检查器从支持的语法节点重建对象，不依赖缓存中的 `Expr.Data`，也不核对不影响 α 转换的绑定名称。它不保证模块中其他声明正确，不验证与该条证明无关的数据或缓存元数据，也不验证归档来源。若同时把类型和证明替换成另一对相符的闭项，类型检查仍会通过。

## 测试结果

[cache.sh](cache.sh) 核对固定提交和 leantar 版本，检查二进制的未解析符号和动态加载段，再用官方 Lean 编译 [cacheCases.lean](cacheCases.lean)。[cache.py](cache.py) 使用数值与 JSON 两类 trace 生成 LTAR、LTR2 两种归档。归档测试在只含待测文件的临时目录中运行，清空 PATH，并确认目录中没有生成解压文件。

103 次调用中，35 次通过，32 次返回拒绝或不支持，36 次报告输入错误。每一种输入格式均成功检查 10 条不同的原始定理，覆盖带隐式参数的函数、复合应用、局部绑定、依赖谓词、具体宇宙与符号宇宙。另有两次通过来自 64 个宇宙参数的边界测试，两次来自同时替换声明类型和证明的正对照，一次来自更改绑定名和缓存计算字段的正对照。

`CacheCore.twoLevels` 同时声明 `α : Sort u` 与 `β : Sort v`。仅把证明中的第一个绑定域改成 `Sort v`，保持声明类型不变，原始和压缩模块都被拒绝。将声明参数表清空或只留下 v 也会被拒绝。测试还覆盖重复参数与循环链表。另由官方 Lean 编译两条分别含 64 和 65 个宇宙参数的有效定理。检查器通过前者，按资源上限拒绝后者。

反例分别替换证明或期望类型，并在原始模块和重新压缩的归档上复测。其他反例包括把函数体的变量从假设改成命题、以 Sort 1 冒充命题、引用常量、变量越界、循环指针、格式或提交标记错误以及文件截断。测试不把超时、崩溃或内部所有权错误算作正常拒绝。

## 真实发布缓存

`make test-cache-check-init LEAN=/path/to/lean` 检查正式版 `Init.Core` 的 `imp_intro` 和 `Init.PropLemmas` 的 `forall_imp`。引用其他常量的 `imp_self` 目前会被拒绝。

`make test-cache-check-real` 使用 [固定清单](../../mathlib4/catalog-full-corpus.tsv) 中的六个 Mathlib.Logic 模块。依赖与下载命令见[接续说明](../../CONTINUE_HERE.md)。官方工具只负责解包出对照输入和枚举定理名称。每条定理分别由静态汇编命令从 .olean 和 .ltar 独立重建检查。817 条记录的返回码和诊断均一致。两种输入分别通过 `BAll.imp_left` 与 `BAll.imp_right`，其余 815 条均在现有重建范围之外。这是新内核的专项检查。旧的带签名重放结果单独保留。

```sh
build/lean4/lean-cache-check "$LTAR_CORPUS/77630a22038b946a.ltar" BAll.imp_left
build/lean4/lean-cache-check "$LTAR_CORPUS/77630a22038b946a.ltar" BAll.imp_right
```
