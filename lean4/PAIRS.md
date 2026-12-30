# 两个 Lean 模块，一次跨文件调用

第 126 阶段的 `lean-c-pair` 用 x86-64 汇编读取两个由 Lean 4.39 生成的 C 文件。以符号变化为例，`Mathlib.Data.List.SignVariations` 要判断两个符号是否不同，其中需要的相等判断实现在 `Mathlib.Basic.Sign.Defs`。只给调用方无法得到这段指令。把定义方也交给读取器，就可以编译这条调用链。

## 先看结果

完整解压本阶段的 `LeanAsm-Pairs.zip`。便携自测不需要 Lean、GCC、Python 或网络。Windows x64 在 `LeanAsm-Pairs` 目录打开命令提示符，运行以下命令。

```bat
Win7-Test.cmd --batch
Windows\Different.exe 1 2
Windows\Nonzero.exe 0
Windows\TraceFailure.exe 1
Windows\TraceSuccess.exe 2
```

四行结果依次为 1、0、1、0。Linux x86-64 使用 `sh Test-Pairs.sh`，随后可以执行 `./Linux/Different 1 2` 等。Windows 7 x64 已做静态检查，仍需在目标系统运行[便携自测](../windows/Pairs-Test.cmd)。

| 程序 | 调用方 | 定义方 | 返回 1 的条件 |
| --- | --- | --- | --- |
| Different | Mathlib.Data.List.SignVariations | Mathlib.Basic.Sign.Defs | 两个符号不同 |
| Nonzero | Mathlib.Data.List.SignVariations | Mathlib.Basic.Sign.Defs | 符号非零 |
| TraceFailure | Mathlib.Tactic.DefEqAbuse | Lean.Message | 跟踪状态是失败 |
| TraceSuccess | Mathlib.Tactic.DefEqAbuse | Lean.Message | 跟踪状态是成功 |

符号的 0、1、2 分别代表零、负和正。跟踪状态的 0、1、2 分别代表成功、失败和异常。包内 `Cases.tsv` 给出上游导出的完整名称。一次运行一个标量谓词，尚未实现通用的链表或跟踪分析。

## 从两个输入生成一个目标文件

以下命令从两个完整模块中选择需要的函数。输出路径必须是新文件。

```sh
tool=./Linux/lean-c-pair
name=lp_mathlib_List_signVariations___redArg___lam__0
a=Mathlib/Data/List/SignVariations.c
b=Mathlib/Basic/Sign/Defs.c
"$tool" --asm "$name" "$a" "$b" > Compare.s
"$tool" --object "$name" "$a" "$b" Compare.o
"$tool" --program "$name" "$a" "$b" Compare
./Compare 1 2
```

[导入检查](c-pair.inc)要求调用方存在完整的标量声明，定义方有相符的导出声明和实现。逐项检查返回宽度、参数、顺序和函数体。[调用检查](c-scalar.inc)重查实参。两个文件内都能再调用本地函数，只允许从第一个文件向第二个文件导入。每次最多访问 32 个函数定义。第一份输入可以用 `-` 从标准输入读取，第二份必须是路径，每份最多 2 MiB。重复定义、缺失导入、跨文件逆向调用和递归调用会失败。

生成的函数在同一个目标文件中按依赖顺序排列。只处理[固定后端](../verification/inventory/README.md)输出的部分无装箱整数函数。读取器没有 C 预处理器，不会执行输入文本或使用其中的机器地址。早期的 [UInt64](FROM-C.md)、[标量](SCALAR.md)与[局部跳转](FLOW.md)工具仍可单独构建。

## 完整模块与单函数的区别

[完整复验](../windows/Pairs-Full.cmd)接收一个含 Lean 4.39、Lean-Builder 和 LeanELF-Windows-x64 的完整包目录。它在新目录里编译四个 Lean 源文件，先比较输出的 C，再为每个模块生成 AMD64 COFF 和 ELF64 两份目标。每份都按三条路径比对。

| 文件 | 生成过程 |
| --- | --- |
| Direct.o | 用配套 Clang 编译整个 C 文件 |
| FromCompiler.o | Clang 输出 Clang.s，再用配套汇编器组装 |
| Rebuilt.o | 用本工程的汇编工具读取 Direct.o，输出 Code.s，再组装 |

八组对照中每组的三个文件逐字节一致。原始符号、节、重定位和布局都参与比较。Clang.s 和 Code.s 服务于不同汇编器，文本可以不同。Listing.txt 用于阅读指令。手写读取器的四个例子只选取所需函数，使用独立的入口和代码生成规则，另与 C 函数逐项比较运行结果。编译时擦除的证明不能从 `.o` 取回。

## 从源码复查

```sh
make -C linux -j2 c-flow c-pair lean-assembly
make -C linux test-c-pair PAIR_OUT=/tmp/new-pair-results
python3 -B tests/uint64/scalar/check_pairs.py build/lean4/lean-c-pair build/lean4/lean \
  --ir "$MODULES" --out "$NEW" --cc cc --include "$INCLUDE" --objcopy objcopy
```

Windows 在已配置 GNU 汇编器和链接器的环境运行 `python -B windows/build_c_u64.py --pair --out Pair --tools BIN`。BIN 提供带链接器的汇编工具。用 [check_pair_bounds.py](../tests/uint64/scalar/check_pair_bounds.py) 比较 56 组异常输入、两份文件各自的长度限制、提供方代码变更与 32 个定义的调用链。输出目录须为新路径。

上例的 MODULES 可指向解压后的实验包。INCLUDE 为固定工具链中含 lean/lean.h 的目录。带上 `--flow build/lean4/lean-c-flow` 可在一次测试中加入此前的单文件样本，此时需要按模块路径准备全部 87 份 C 文件。对多个互不重叠的根目录可重复指定 `--ir`。测试先核对输入文件和函数体摘要，再分别编译调用方和定义方。汇编目标只改导出名称并检查代码段未变。

[限定清单](../tests/uint64/scalar/LIBRARY.tsv)中的 216 个标量导出已有 204 个通过，分布在 81 个模块。Mathlib 命名空间占 157 个导出、62 个模块。原清单保留最初的状态，由[测试程序](../tests/uint64/scalar/check_pairs.py)逐项核对后续增量。其余 12 个写入 Remaining.tsv。每个平台的 106,582,299 次结果对比包含本次增量的 66,304 次。额外字节取值用于测试参数截断和调用约定，合法枚举组合有 18 组。
