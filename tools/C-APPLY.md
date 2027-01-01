# 从 Lean 闭包调用到可执行程序里的机器码

`lean-c-apply` 是用 x86-64 汇编编写的小型编译器，处理 Lean 生成的部分指针函数。给它一段符合约定的 C 定义，可以直接生成 Windows COFF 或 Linux ELF 目标文件。也可以让它从目标文件恢复 Intel 语法的 GNU 汇编，随后再把汇编还原成相同的目标文件。固定输入来自 Lean 4.39.0-nightly-2026-12-19。详见[实测记录](../tests/apply/results.json)。

## 先看编号 3290

在完整解压的本地 `LeanAsm-Apply` 目录双击 `Pick.cmd`，输入 `3290`。此行来自 `Mathlib.Algebra.Group.Translate` 的 `lp_mathlib_translate___redArg`。如果只看最后一次调用，就会漏掉这个函数的关键一步。

1. 从首个参数的第 2 号字段读取闭包。字段从 0 编号，对象头占 8 字节，因此地址偏移是 24。
2. `lean_inc` 保留这个字段，再用 `lean_dec_ref` 释放父对象的一个引用。删除前一个操作会导致后续调用无法保证字段存活。包内的 `Example/Invalid.c` 就是这个拒绝样例。
3. `lean_apply_2` 用取出的闭包接收两个实参，返回值保存在临时栈槽里。下一次 `lean_apply_1` 会把这个结果传给另一个闭包。
4. 打开 `Index.html`，在“目标指令”中切换“.o 占位字节”和“链接后机器码”。前者在 E8 后保留四个零字节。后者按本次实测的映像计算相对位移，即目标地址减去下一条指令的地址。页面还给出该函数链接后的 SHA-256。

| 其他编号 | 可观察的行为 |
| ---: | --- |
| 7682 | Mathlib 的函数组合及三次调用 |
| 7480 | 连续七次闭包调用 |
| 6290 | 字段借用、保留和作为实参传入的标记整数 |
| 1516 | 16 个实参加上闭包本身 |
| 6929 | 接受 23 个指针参数，观察两个平台的栈位置 |

页面可以离线使用，解压数据需要支持 DecompressionStream 的浏览器。它按索引提取保存的原始 C、目标和汇编，每次下载保留原字节。命令行程序执行实际编译。使用同一份 C 的两条路径可以交叉核对。

## 直接使用

在解压目录打开 PowerShell。使用新的输出文件名，工具会拒绝覆盖已有文件。下例从 512 条一批的第 006 批中提取编号 3290。

```powershell
$tool = ".\Windows\lean-c-apply.exe"
& $tool --pick 218 .\C\C006.batch Translate.c
& $tool --coff Translate.c Win.o
& $tool --asm-coff Translate.c Direct.s
& $tool --recover Win.o FromObject.s
& $tool --assemble FromObject.s Again.o
fc.exe /b Win.o Again.o
fc.exe /b Direct.s FromObject.s
```

在 Linux x86-64 下可用以下命令。两个宿主编译器均能输出两种格式。

```sh
x=./Linux/lean-c-apply
"$x" --pick 218 C/C006.batch Translate.c
"$x" --elf Translate.c Linux.o
"$x" --recover Linux.o FromObject.s
"$x" --assemble FromObject.s Again.o
cmp Linux.o Again.o
```

要生成程序，还须按对应 ABI 链入 Lean 运行时，并提供符合类型和所有权约定的调用方。`--recover` 只读取本编译器规定的目标格式。它重建实际指令和重定位所需的符号，无法从机器码推回原始变量名、注释、Lean 证明或被优化消去的定义。网页下载的 C 来自经过哈希核对的输入。

## 本地自测

Windows 双击 `Win7-Test.cmd`，或在命令提示符中运行 `Win7-Test.cmd --batch --full`。快速模式每种格式抽取 1,471 个函数，完整模式检查每种格式的 9,663 个函数。Linux 运行 `sh Linux.sh`。两端的脚本均从字段文件重建本平台和另一平台的工具，核对文件摘要并测试拒绝路径。所有输出写入新目录。

Windows 兼容包面向 Windows 7 SP1 x64，已在 Windows 11 x64 上执行并静态复核 26 个 PE 文件、3 个系统 DLL 和 55 个不同导入。尚无 Windows 7 实机结果。链接完整 Lean 运行时的实验程序独立存放，其导入包括 `GetSystemTimePreciseAsFileTime`、`WaitOnAddress` 和 `WakeByAddressSingle`，不在该兼容包的验收范围内。

## 编译器支持的范围

- [汇编入口](../lean4/lean-c-apply.s)接收一个可信、独立的 Lean 生成 C 定义。要求 `LEAN_EXPORT lean_object*`、生成器的参数名及 `_start` 格式。只处理直线代码。
- [解析器](../lean4/apply-parse.inc)支持 0 到 32 个指针参数，最多 32 个产生值的操作和 48 步，至少调用一次。允许 `lean_apply_1` 到 `lean_apply_16`，合计最多移动 80 个包含闭包在内的操作数。允许 `lean_ctor_get` 的字段号 0 到 254、`lean_box` 的值 0 到 255，以及 inc、dec 和对应的 ref 形式。
- 参数开始时各有一个可用引用。投影借用所属对象的字段，父链失效后未额外保留的字段不可读。消耗引用需要可用的持有计数。标记值可重用，却不能当作堆对象或闭包。这些局部约束无法证明外部参数的实际类型或对象大小。
- [指令生成与读取](../lean4/apply-code.inc)保留 Win64 的四个寄存器参数或 System V 的六个寄存器参数，区分传入栈参数、传出栈参数和中间结果。[目标文件实现](../lean4/apply-object.inc)按第一次引用顺序分配外部符号。Windows 生成 .pdata 和 .xdata，Linux 使用 R_X86_64_PLT32 与 −4 加数。
- 每个输入片段最多 64 KiB。一批最多 512 条、整个文件不超过 4 MiB。批量记录用小端 u32 表示紧随的数据长度。`--pick` 可从更长的记录序列选择一条。返回码 2 表示参数错误，3 表示文件错误，4 表示不支持或数据不合法，5 表示大小超限。

## 从源码复验

源码仓库保留工具和结果。大体积的原始语料、系统工具链、静态库、二进制离线包和运行记录独立保存。新目录名在执行前须不存在。Windows 构建使用 GNU x86-64 MinGW 的 as 和 ld，Linux 使用 GNU Make、as、ld。可选的实验脚本使用 Python 3.10 或更新版本。

```powershell
python -B windows/build_apply.py --out out-win
```

```sh
make -C linux -j2 call-fields mix-fields apply-fields
python3 -B tests/apply/cases_apply.py "$IR" "$SYMBOLS" inputs
python3 -B tests/apply/verify_apply.py build/lean4/lean-c-apply inputs objects
python3 -B tests/apply/limits_apply.py build/lean4/lean-c-apply inputs negative-tests
python3 -B tests/apply/run_apply.py inputs objects abi-run --elf
```

`IR` 指向同版本的 Windows 生成语料，内含 LeanSDK、Mathlib、Packages 的索引目录。`SYMBOLS` 提供第 132 阶段的 Functions.tsv 和 Modules.tsv。输入扫描逐模块检查摘要。已生成的 inputs 必须包含 Apply.tsv、Stats.json 和 C000.batch 到 C018.batch。对每个函数，[独立复验器](../tests/apply/verify_apply.py)按 C 操作重新编码所有机器指令、符号、节头、展开和重定位，比较整个对象。测试也会比较直接输出与恢复的汇编。

[边界测试](../tests/apply/limits_apply.py)包含旧的 ELF 代码偏移 704。此格式的实际代码从 1088 开始。即使自产自读能够通过，错误的节头也会被独立编码和链接测试发现。Windows 和 Linux 均通过 13 个有效调用以及 227 个负例。

## 区分两类运行结果

**受控调用**使用[独立的汇编探针](../tests/apply/ApplyTest.s)。每个函数运行十种状态，检查调用顺序、传入的每个值、栈对齐、返回值和计数变化。每条路径都有 96,630 次试验、123,830 次闭包调用和 32,088 次实际进入释放慢路径。Windows 还用 Clang 和 GCC 编译同样的 C 作为对照。可用 `groups_apply.py inputs c-source` 导出五组原始 C，按 Block00.o 至 Block04.o 编译，并给 run_apply.py 传入 `--controls` 和对应的输出目录。编译使用固定 SDK 的 lean.h、C11、-O2、-DNDEBUG 和 -fno-ident。

**完整 Lean 运行时**使用真实分配器和闭包应用接口，闭包及输入由[专用驱动](../tests/apply/Live.c)按函数生成。独占、共享各执行一次，后者额外检查剩余引用。每个程序得到 19,326 次试验、24,766 次回调和 109,824 个新对象。验证的是传参和引用语义。它没有检查这些符号对应的数学定理。

```sh
python3 -B tests/apply/live_apply.py inputs objects live elf
python3 -B tools/apply_archive.py elf "$BASE166" inputs/Apply.tsv objects filtered --external
```

将上述命令的 elf 改成 coff 即可准备 Windows 数据。`BASE166` 指向[第 166 阶段的 libLeanAsm.a](C-INIT-LINK.md)。[归档工具](apply_archive.py)在副本中给旧实现换名，保留原节和展开关联，并将存活的代码及数据引用改为未定义外部符号。此次对照实验使用 `--external`，把新函数放在单独的 Functions.a 或重汇编的 Recovered.o 中，并放在 LeanFiltered.a 之前链接。未指定此选项时生成纳入这些函数的静态库，完整应用的验收须另做。

在 live 目录中，用同一版本的 lean.h 和生成的 Arity.inc 编译 Live.c。将 Table.s 汇编为 Table.o，引用相邻的 Fixture.bin。按第 166 阶段的平台约定，把 Live.o、Table.o、上述二选一的函数实现、LeanFiltered.a、核心与运行库链接起来，保留 lld 的链接映射。Linux 同样要使用第 166 阶段处理过的平台入口。执行结果应逐字匹配 Expected.txt，Windows 文本输出按 LF 对比。对两份程序分别运行下面的命令，Windows 去掉 `--elf`。

```sh
python3 -B tests/apply/verify_live.py PROGRAM PROGRAM.map inputs objects image-check --elf
```

[映像复验器](../tests/apply/verify_live.py)读取 PE 或 PIE 中实际的指针表，校验所有入口和调用位移，并重新比较每个函数的完整机器码。两种平台各有 17,197 个调用重定位，其中 12,383 个通向闭包应用，4,814 个通向条件释放。Linux 使用 GNU as 做离线探针的交叉重建，完整运行时的 .s 路径使用 LLVM 汇编器。Windows 在完整运行时的 .s 路径使用 GNU as。

两端的直接对象映像复验结果分别作为下列命令中的 image-win 和 image-linux。验证脚本需要支持 DecompressionStream 的 Node.js。

```sh
python3 -B tests/apply/apply_catalog.py inputs objects image-win image-linux tests/apply/kit/Index.html.in Index.html
node tests/apply/verify_downloads.mjs Index.html inputs objects
```

本阶段新增的 9,663 个函数与前五批无重名。直接转换累计 328,591 / 517,741，约 63.47%。剩余 189,150 个定义仍需覆盖。该统计不把由外部编译器生成的全量汇编再次计入。
