# 从 Lean 的 UInt64 定义编译到 x86-64

如需从 Lean 生成的 C 开始，请用独立的 [lean-c-u64](FROM-C.md)。以下路线直接读取 Lean 定义。

`lean-u64-compile [FILE|-]` 从文件或标准输入读取一组按依赖顺序排列的 Lean 定义，将 GNU x86-64 汇编写到标准输出。解析、局部变量解析、常量转换和机器指令选择均由本仓库的手写汇编执行。Linux 上最后一个定义对应的函数以 `lean_u64_eval` 导出，接受 System V AMD64 ABI 的 0 至 6 个 UInt64 参数，用 RAX 返回 UInt64。该入口可以直接同汇编调用程序链接，无需 Lean 运行时。

```sh
make
printf '%s\n' 'def mix (x y : UInt64) : UInt64 := (x - y) * 3 + x' |
  build/lean4/lean-u64-compile > mix.s
as --64 -o mix.o mix.s
```

也可直接运行 `build/lean4/lean --compile-u64-o examples/Mix.lean native.o`，跳过外部汇编步骤。[Linux](../linux/README.md) 写出 ELF64，[Windows](../windows/README.md) 写出 AMD64 COFF。两种实现均拒绝覆盖已有文件。下文寄存器例子采用 Linux 调用约定。

## 直接生成可执行程序

小型编译器和链接器都用手写 x86-64 汇编实现。给出源文件时，`--compile-u64-exe` 在内存中生成目标文件并写出独立程序。给出本编译器的目标文件时，`--link-u64-o` 先完成与 `--disassemble-u64-o` 相同的校验，再用同一段机器码生成程序。两个入口都可从 `-` 读取。如果指定输出文件名，程序只创建新文件。第 72 阶段也支持输出到 `-`，此时必须将标准输出重定向到二进制文件或管道。交互终端不能直接显示程序字节。重定向由 shell 打开文件，会按其规则处理已有文件和权限。建议直接给出新文件名。在 Windows 命令提示符中，从便携包目录运行以下命令。

```bat
bin\lean.exe --compile-u64-exe examples\Mix.lean direct.exe
bin\lean.exe --link-u64-o examples\Mix.o linked.exe
fc /b direct.exe linked.exe
linked.exe 7 2
```

Linux 便携包中可使用以下命令。

```sh
bin/lean --compile-u64-exe examples/Mix.lean direct
bin/lean --link-u64-o examples/Mix.o linked
cmp direct linked
./linked 7 2
```

两种写法产生逐字节相同的本机程序。这里 `mix 7 2` 返回 `(7 - 2) * 3 + 7 = 22`。命令行按最后一个定义的参数顺序传入 0 到 6 个十进制 UInt64。只接受 ASCII 数字，允许前导零。程序成功时在标准输出写出无符号结果和换行，退出码为 0。参数数量不符、符号、空串及超出 2⁶⁴ − 1 的数会使程序向标准错误输出提示并返回 2。写入错误返回 1。拒绝的输入不会被当作机器码运行，请自行审查要运行的源码及程序。

[公共启动代码](uint64-program.inc)解析参数并打印结果。可执行文件从偏移 4096 起逐字节保留目标文件的有效代码。[Windows](../windows/uint64-image.inc) 写 PE32+，只导入 KERNEL32 和 SHELL32 的 6 个函数。它保留 Win64 包装函数的展开信息，另给启动例程生成一项展开记录。指向入口的地址有 DIR64 重定位，代码段只读可执行。[Linux](../linux/uint64-image.inc) 写静态位置无关 ELF64，不依赖动态加载器或 libc，声明不可执行的栈。

两个入口都面向同一平台、单个 UInt64 模块和其中已解析的内部调用。不能把 Lean-Builder 的 `Program.o`、随意的 COFF/ELF 库或需要外部符号的模块交给这个链接器。一般 Lean 项目仍使用[完整编译链](../windows/BUILDER.md)。[回归测试](../tests/uint64/program.py)逐字节比较两条生成路径、目标文件代码区和输出，覆盖所有元数、算术边界、损坏数据及已有文件。

## 从直接生成的目标文件还原汇编

```sh
build/lean4/lean --disassemble-u64-o native.o > recovered.s
build/lean4/lean --compile-u64 examples/Mix.lean > expected.s
cmp expected.s recovered.s
as --64 -o recovered.o recovered.s
```

`--disassemble-u64-o FILE|-` 从文件或标准输入读取同一平台的原生输出，把 GNU as 的 Intel 语法文本写到标准输出。它只读取数据，不执行输入。格式或指令不受支持时退出码为 1，用法或读写错误为 2。完整校验通过后才开始输出。汇编文本上限为 4 MiB。

[读取器](uint64-decode.inc)重建并核对节表、导出和填充，Windows 还核对展开记录及重定位。它复用[写入器](uint64-x64.inc)的指令片段，读取常量和栈位移，跟踪两条分支的栈深和汇合点，并按相对调用地址查找已读出的同元数定义。最后一个定义作为入口。测试要求还原文本与从同一源码直接生成的汇编逐字节相同，重新组装和链接后再比较 64 组结果。链接器和汇编器可以选择不同的指令编码及节布局，外部 GNU as 重新组装的目标文件无需逐字节相同。下文的 `--assemble-u64` 直接重建本项目的文件布局。

适用范围限于本项目 `--compile-u64-o` 的格式和指令集合。文件名相同也可能来自其他工具。Lean-Builder 生成的目标文件可用 `lean-object` 和 `lean-assemble` [恢复并重新组装](../tools/RECOVERY.md)。对于其他工具生成的目标文件，可用 `llvm-objdump -dr --x86-asm-syntax=intel` 阅读机器指令和重定位，或从 C 用 `clang -S -masm=intel` 生成汇编。以上过程都不能找回原 Lean 源码中的名称、注释或已擦除的证明。

## 把汇编写回目标文件

`--assemble-u64 INPUT OUTPUT` 把小型编译器的规范汇编还原为原生 `.o`。Windows 便携包中，下面的程序输出 `22`。

```bat
bin\lean.exe --assemble-u64 examples\Mix.s Rebuilt.o
fc /b examples\Mix.o Rebuilt.o
bin\lean.exe --link-u64-o Rebuilt.o Rebuilt.exe
Rebuilt.exe 7 2
```

Linux 便携包中，可运行以下命令。

```sh
bin/lean --assemble-u64 examples/Mix.s rebuilt.o
cmp examples/Mix.o rebuilt.o
bin/lean --link-u64-o rebuilt.o ./rebuilt
./rebuilt 7 2
```

将 `examples/Mix.s` 复制成新文件，把 `movabs rax, 0x0000000000000003` 中最后一位改成 `5`，再组装并链接到另一个新文件。对 `7 2` 的结果变为 `(7 - 2) * 5 + 7 = 32`。也可以将修改后的 `.s` 拖到 Windows 的 [Build-UInt64.cmd](../windows/Build-UInt64.cmd)，在新目录运行 `Program.exe 7 2`。

输入可以是 `--compile-u64` 或 `--disassemble-u64-o` 输出的本平台规范文本。保留缩进、标签、寄存器、指令片段和 16 位小写十六进制数字。支持 UTF-8（可有文件头）和 LF 或 CRLF 换行。输入上限为 4 MiB。不能直接处理完整 Lean 编译链的 `Program.s` 或任意 GNU 汇编。

[汇编器](uint64-assemble.inc)按编译器的指令片段编码，解析常量、栈偏移、函数标签和分支标签。然后[目标文件读取器](uint64-decode.inc)核对栈深、已定义的函数、调用元数、跳转边界和平台入口。只有重新解码后全文与规范化的输入一致，才写出文件。这样不会把错误的标签或不平衡的栈交给链接器。Windows 的目标文件还会生成相同的 `.xdata`、`.pdata` 及重定位。独立[用例](../tests/uint64/assemble.py)核对修改常量和运算后的代码，拒绝多余指令、截断文本、越界位移和错误调用。

指定 `-` 可用标准输入或重定向的二进制输出。已存在的目标不会覆盖。拒绝的汇编返回 1，用法或读写错误返回 2。请仅运行自己审查过的程序。

## 多进制整数

编译 UInt64 源文件时可以使用[自然数的四种写法](https://lean-lang.org/doc/reference/latest/Terms/Numeric-Literals/)。十进制不需要前缀。二进制、八进制和十六进制以 `0b`、`0o` 和 `0x` 开头。前缀字母和十六进制数字都可以用大写或小写。单独的前导零不改变进制。以下各项都表示同一个 UInt64 值。

| 十进制 | 二进制 | 八进制 | 十六进制 |
| --- | --- | --- | --- |
| `255` | `0b1111_1111` | `0o377` | `0xFF` |
| `4_660` | `0B0001_0010_0011_0100` | `0O11_064` | `0X12_34` |

数字之间或完整前缀之后可以有一条或多条下划线。每段下划线后必须紧跟该进制的数字。十进制开头有一个特例，跟官方 Lean 一样，`0_1` 被拒绝，`00_1` 和 `0x_1` 都表示 1。`0x_FF` 和 `1_2__3` 有效，`0_xff`、`0b102`、`0o8`、`0x` 和 `12_` 会被拒绝。

[JoinBytes.lean](../examples/JoinBytes.lean) 保留两个参数的低八位，把第一个参数移到高八位。输入十进制的 18 和 52，即十六进制的 `12` 和 `34`，返回 `0x1234` 对应的 4660。生成程序的命令行参数仍用十进制，输入格式与先前版本兼容。

```lean
def joinBytes (hi lo : UInt64) : UInt64 :=
  let upper : UInt64 := hi &&& 0xFF
  (upper <<< (0b0000_1000 : UInt64)) ||| (lo &&& 0o377)
```

[词法分析器](../lean/frontend/lexer.s)逐位将已读数值乘以进制，再加上当前数字。乘法的高位或加法的进位一旦非零，就记录原字面量超出了 64 位。即使后面的数字使低 64 位变成零，也会保留这个信息。因此下文对超大字面量的限制适用于所有进制。只为 UInt64 编译入口启用这段代码。

[测试程序](../tests/uint64/numerals.py)将多进制字面量和对应十进制对照值分别编译，检查汇编里的常数、目标文件、重组结果和真实程序输出。可追加 `--official` 和上游 Lean 的路径来复核数值。

## 运算和语法

例如调用者将 7、2 分别放在 RDI、RSI 并调用 `lean_u64_eval`，返回值为 22。变量引用按最近的同名局部绑定或形参解析。在接受的源码中，加减乘的中间值及整数字面量按模 2⁶⁴ 计算。无符号除法与取余保留 Lean 对零除数的约定，`x / 0 = 0`、`x % 0 = x`。乘除及取余优先于加减，同级运算从左向右结合。程序先检查整个文件，再开始输出。每条定义可以调用已经检查过的定义；编译器给这些函数分配内部标签，在同一对象中直接生成函数调用。每次调用按 System V 要求对齐栈，形参保存在各自栈帧中，嵌套调用结束后仍可使用。

```text
file       = definition { definition }
definition = "def" name { "(" name { name } ":" "UInt64" ")" }
             ":" "UInt64" ":=" expr
expr       = arithmetic
           | "let" name [ ":" "UInt64" ] ":=" expr separator expr
           | "if" arithmetic relation arithmetic "then" expr "else" expr
separator  = ";" | 同级缩进的新行
relation   = "=" | "==" | "≠" | "!=" | "<" | "≤" | "<=" | ">" | "≥" | ">="
arithmetic = 使用下表的前缀和中缀运算符组合原子
atom       = local | parameter | numeral | "(" expr [ ":" "UInt64" ] ")" | call
call       = earlierName { separatedArgument }
argument   = local | parameter | numeral | earlierNullaryName | "(" expr ")"
```

## 不经过 C 的区间判断

[Window.lean](../examples/Window.lean) 对一个左闭右开的区间做无符号判断。下界比上界大时，区间跨过 `2^64 - 1` 后从 0 开始。两个端点相同表示空集。

```lean
def inWindow (x lo hi : UInt64) : UInt64 :=
  if (lo ≤ x ∧ x < hi) ∨ (hi < lo ∧ (x ≥ lo ∨ ¬ hi ≤ x)) then 1 else 0
```

在源码根目录使用新目录保存文件，Windows 构建可以这样做。

```bat
set "DRIVER=build\windows\bin\lean.exe"
mkdir build\range
"%DRIVER%" --compile-u64-o examples\Window.lean build\range\First.o
"%DRIVER%" --disassemble-u64-o build\range\First.o > build\range\Window.s
"%DRIVER%" --assemble-u64 build\range\Window.s build\range\Second.o
fc /b build\range\First.o build\range\Second.o
"%DRIVER%" --link-u64-o build\range\Second.o build\range\Window.exe
build\range\Window.exe 0 18446744073709551615 1
build\range\Window.exe 1 18446744073709551615 1
```

第一组返回文本 `1`，第二组返回文本 `0`。Linux 下，使用 `build/lean4/lean`、正斜杠和 `cmp`。

比较先于取反，取反先于合取，合取先于析取。编译器按括号里的嵌套关系识别 `(x + 1) < y` 和 `(x < y ∨ x = z)`。预读时跳过注释，恢复当前词法位置，所有预读仍计入解析预算。单次比较的取反使用互补条件跳转。合取的左侧为假或析取的左侧为真时，右侧在运行时跳过。编译时仍检查两边并生成代码。

[条件测试](../tests/uint64/conditions.py)覆盖 14 个函数、每个 32 组输入，核对源码生成的汇编、目标文件、重组输出和链接程序。28 个错误条件分别检查三种输出模式。可以给脚本传入 `--official` 和固定 Lean 4.39 副本中的程序路径，逐项对照 448 个返回值。

换用完整的 [WindowMain.lean](../examples/WindowMain.lean) 时，入口负责读取三个十进制数并调用同一个函数。用现代 Windows [构建器](../windows/BUILDER.md) 的 `--via-object` 生成 C、COFF 和可重组汇编。把其中的 `Program.c` 交给 `--from-c-via-object` 可以只重跑 C 之后的步骤。两种工具的目标格式都可以是 COFF，节、符号、调用约定和运行时依赖各有不同，比较结果时应在同一条路线内逐字节检查。

### 重建区间实验包

[运行说明](../tests/uint64/window/README.txt)列出独立的 Windows、Linux 测试和经 C 的两条构建命令。离线页逐条解释 Windows 的 `Window.s`。它只模拟这个函数的比较与跳转，实际编译和执行请用随包脚本。

1. 分别建立 `Windows` 和 `Linux` 目录，各复制本版对应平台的 `bin/lean.exe` 或 `bin/lean`。在这两个平台上分别对 `examples/Window.lean` 使用 `--compile-u64-o`、`--compile-u64` 和 `--compile-u64-exe`，把产物命名为 `Window.o`、`Window.s` 和 `Window.exe` 或 `Window`，放入相应目录。用命令提示符或 POSIX shell 将汇编文本重定向到新文件。
2. 在现代 Windows 上由完整版的 `Lean-Builder\LeanAsmBuild.exe --via-object examples\WindowMain.lean Official` 生成对照文件。取两平台的输出到同一个临时目录，保留子目录名。设置 `D` 为该目录，`LEAN_COPY` 为固定 Lean 4.39 副本的根目录。
3. 在源码根目录生成新包。脚本检查目标格式、证据和样例的一致性，保留固定时间戳及 Linux 执行权限。两个平台都应解压后重新执行各自的测试。

```bat
python -B tests\uint64\window\pack.py --windows "%D%\Windows" --linux "%D%\Linux" ^
  --official "%D%\Official" --toolchain "%LEAN_COPY%" --output "%D%\LeanAsm-Window.zip"
```

## 局部绑定与条件分支

下例对两个无符号整数求绝对差。交换两个实参，应得到相同的结果。

```lean
def wordDistance (x y : UInt64) : UInt64 :=
  let a := if x < y then y else x
  let b := if x < y then x else y
  a - b
```

`let` 的初值只求一次。新变量从绑定体起可见，初值仍可引用外层同名变量。局部变量可以遮蔽形参或较早定义的函数，离开作用域后恢复原绑定。编译器按生成代码的栈深度计算相对 RBP 的位置，包括已算出的左操作数和之前的调用参数。绑定体结束时，结果覆盖初值槽，栈上只留一个值。可用分号显式分隔初值与绑定体，或按示例将 `let` 和绑定体分别写在缩进相同的两行，行首只允许空格。

`if` 的条件支持无符号比较以及由 `¬`、`∧`、`∨` 和括号组成的复合条件。生成的条件跳转在运行时只执行选中的分支，编译时两个分支都必须通过检查。条件两侧至少有一侧能确定为 UInt64，另一侧可以直接写数字。未标注类型的 `let` 也要求初值能确定为 UInt64。纯数值初值可写成 `let k : UInt64 := 7; k`。直接含超出 UInt64 范围的字面量的初值或比较暂不接受。比较仅用于分支条件，独立 Bool 返回值、依赖式条件和完整缩进语法尚未实现。嵌入运算符或调用参数的 `let`、`if` 需要用括号包住。

## 运算符

运算符优先级来自固定版 Lean 的 `Init/Notation.lean`。数值越大，结合越紧。表中的中缀运算符都是左结合。

| 运算 | 写法 | 优先级 |
| --- | --- | ---: |
| 按位或 | `\|\|\|` | 55 |
| 按位异或 | `^^^` | 58 |
| 按位与 | `&&&` | 60 |
| 加、减 | `+`、`-` | 65 |
| 乘、除、余 | `*`、`/`、`%` | 70 |
| 左移、逻辑右移 | `<<<`、`>>>` | 75 |
| 前缀取负 | `-` | 75 |
| 按位取反 | `~~~` | 100 |

移位计数按 64 取余。例如 UInt64 的 1 左移 65 位得到 2；最高位为 1 的数逻辑右移 64 位仍为原值。下面的函数取两个输入的低八位，再组合为一个结果。调用 `packBytes 4660 43981 255 8` 返回 52532。

```lean
def packBytes (x y m n : UInt64) : UInt64 :=
  (x &&& m) ||| ((y &&& m) <<< n)
```

参数、已声明的 UInt64 常量或函数结果，以及显式标注的 `(e : UInt64)` 均有确定的类型。移位可接受两个这样的操作数，或其中一个配一个整数字面量。例如 `x <<< 8` 可编译。若将含未标注移位字面量的表达式再放入二元运算，编译器要求另一侧具有确定的类型。可在每个掩码和移位计数上直接写明类型，仓库的 [packBytes 测试](../tests/uint64/modules/bit-pack.lean) 给出了可编译的写法。在官方 Lean 中部分混合表达式的数值会被推断为 Nat，当前前端也会拒绝一部分官方可以推导的表达式。

固定版的编译器有一个可复现的字面量边界。设 `x = 2`，官方解释器和 C 后端对 `x &&& (0 - 18446744073709551618)` 均返回 0。若将同一个十进制数字先单独定义为 UInt64 常量 `k`，再计算 `x &&& (0 - k)`，两者均返回 2。汇编编译器支持命名常量的写法。对于二元减、除或取余，若任一操作数的表达式中直接含有大于 2⁶⁴−1 的字面量，当前编译器会拒绝该式，即使字面量带有类型标注。调用已声明的 UInt64 函数或引用已声明常量可作为独立操作数。该限制也适用于普通算术定义。

输入可含空白、行注释与嵌套普通块注释。名称使用共享前端支持的 ASCII 标识符，定义不得重名于默认 Init 的根声明。无效标识符、未知局部变量、类型不符、未实现的语法和超过资源上限的输入均报告错误。输入上限为 1 MiB，汇编文本缓冲上限为 4 MiB，另有共享前端的递归和工作量上限。一个文件最多有 8,192 条定义。对同文件较早定义的调用必须提供全部显式参数。参数之间需要空白或注释，嵌套应用可用括号。递归、向前引用、偏应用、跨文件链接、通用类型推导和 Lean 对象 ABI 待实现。

`make test-uint64-compiler` 检查静态组装、调用、拒绝输入及输出错误。另用 `make test-uint64-compiler-oracle LEAN=/path/to/lean` 将生成的机器码运行结果与固定官方版本逐值比较。42 个文件各接受 64 组输入，包含 0、2⁶³、2⁶⁴−1。2,688 个原生返回值均与固定官方版本一致。双方均拒绝 15 个位运算错误示例和 19 个局部绑定与条件分支错误示例。上述超大字面量减法仅官方接受。另有超深括号、局部绑定和条件分支递归上限测试。测试也包含大于 2¹²⁸ 的源代码字面量、各移位边界、重复绑定名、六个参数寄存器的传递顺序和嵌套运算。

下例中，`compose 2 3` 的结果为 19。最终入口使用 RDI、RSI 接收两个数。

```lean
def incWord (x : UInt64) : UInt64 := x + 1
def sqWord (x : UInt64) : UInt64 := x * x
def compose (x y : UInt64) : UInt64 := sqWord (incWord x) + incWord (sqWord y)
```

多定义对照覆盖单行声明、零参数常量、六个寄存器参数的重排、形参遮蔽既有函数名、调用后继续使用先前参数，以及不同表达式栈深度下的调用。独立测试保存官方 Lean 的逐组输出摘要；输入不完整、向前引用、重定义、参数过少或过多均须拒绝且标准输出为空。

`make test-uint64-bit-matrix LEAN=/path/to/lean` 另外对 610 个表达式先比较源码是否被接受，再将双方均接受的每个函数在三组输入上执行。428 个表达式被双方接受，1,284 个值逐项相同。34 个被双方拒绝，其余 148 个仅由官方接受。

`make test-uint64-control-matrix LEAN=/path/to/lean` 将比较、分支和绑定同混合类型的算术、移位、嵌套表达式组合。1,200 个表达式中，双方均接受 926 个，2,778 个求值结果逐项相同。34 个被双方拒绝，240 个仅官方接受。未标注的移位字面量有时让比较的另一侧或另一个分支被推断为 Nat。当前编译器保守拒绝了部分可以由官方推断类型的组合。
