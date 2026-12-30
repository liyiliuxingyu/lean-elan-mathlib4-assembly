# 在目标文件中查找 Lean 函数

`lean-span` 是一个手写 x86-64 汇编程序。Windows 与 Linux 版都能读取本项目的 AMD64 COFF 和 ELF64 目标文件。运行时只读文件，不运行输入代码。它按符号表区分函数名，给出文件偏移、代码长度、重定位数和代码字节的 SHA-256。

## 从一个符号开始

解压 LeanAsm-Span.zip 后，在解压目录打开命令行。单独运行 `Win7-Test.cmd` 或 `sh Test-Span.sh` 也能看到下面的结果。

```console
Windows\lean-span.exe --table Windows\Basic.o
Windows\lean-span.exe --find xor3 Linux\Basic.o
Windows\lean-span.exe --show lp_mathlib_Bool_xor3 Windows\Basic.o
./Linux/lean-span --show lp_mathlib_Bool_xor3 Linux/Basic.o
```

`--find` 对公开符号名做区分大小写的子串搜索，可以同时看到直接入口和装箱入口。`--show` 只接受精确名称。表格各列用十进制，附加转储的第一列用十六进制，都是从文件起点 0 算起的字节偏移，不能当作加载地址。

| Mathlib.Data.Bool.Basic 中的 Bool.xor3 | Windows | Linux |
| --- | ---: | ---: |
| 文件偏移 | 1631 | 208 |
| 代码长度 | 36 | 36 |
| 指令数 | 16 | 16 |
| 代码重定位数 | 0 | 0 |

两个目标的生成 C 相同，定义从 `Basic.c` 的第 76 行开始。两边的调用约定不同，长度相同的指令序列也会用到不同的寄存器。包中 `Compiler.s` 来自编译器，`Recovered.s` 从完整目标文件恢复。`Listing.txt` 便于阅读。重组需要节、符号和重定位等信息，单独取出函数代码不能代替整个目标文件。

## 文件范围和验收

- [主程序](lean-span.s) 在两个系统上共用读取逻辑与 SHA-256。文件最多 8 MiB，单个名称最多 4,095 个 ASCII 字符，每个文件最多 4,096 个匹配布局的函数。输出缓冲区为 8 MiB。只有全部解析完成才写出结果。
- [COFF](span-coff.inc) 读取 AMD64 外部函数的主符号，跳过辅助表项。固定导出的函数从专属 `.text$名称` 节的起点开始，以该节原始数据长度计算。COFF 函数类型本身没有给出通用的函数长度。
- [ELF](span-elf.inc) 核对 ELF64 小端、可重定位文件、x86-64、全局函数类型与专属 `.text.名称` 节。要求函数覆盖全节。以 RELA 节的目标编号归集重定位数量。
- [公共输出](span-output.inc) 核对节名、符号名、长度、范围和重复项。输入限于可信的项目导出，不支持任意编译器的共享代码节、可执行文件或混合目标格式。工具不替代链接器，不保证所有无关节均有效。代码摘要不包含重定位内容、外部依赖、其它节或链接后的地址。

固定库包含 2,890 个 SDK 模块、427 个外部依赖模块和 8,803 个 Mathlib 模块。两个目标各 12,120 份文件，各 517,741 个公开函数标签。初始化、装箱、命令入口和辅助函数也在其中。跨模块有重名，使用模块与符号组成的二元组查询。此计数与 Lean 定理数量、手写编译器的支持数量分开统计。

[索引生成器](../tools/span_catalog.py) 核对固定版的模块与标签清单。在每个模块内把生成 C 的函数体、编译器的汇编标签、LLVM 反汇编、原始目标及 `lean-span` 的行相互对应，按顺序核对每条指令的字节与所有代码重定位的数量。检查了 Windows 的 81,210,327 条和 Linux 的 81,987,339 条指令。37,539 对函数具有相同的链接前代码字节，其中 10,326 对在两边的代码节都没有重定位。仅凭这些字节不能推出调用行为等价。

## 自行重建

在项目根目录运行以下命令。使用新输出目录，Windows 需要 GNU binutils 和 Python，Linux 的检查需要 Python。两平台的本机程序自身不需要 Python。

```console
python -B windows/build_span.py --out build/span
python -B tests/span/check.py build/span/lean-span.exe --out build/check-span
make -C linux span
python3 -B tests/span/check.py build/lean4/lean-span --out build/check-span-linux
```

Windows 构建加 `--tools` 并指定含 `lean-object.exe`、`lean-assemble.exe` 和 `lean-link.exe` 的目录，会从两份汇编再重建程序并逐字节核对结果。[自测](../tests/span/check.py) 使用两种文件结构，覆盖 120 个范围样例的三种输出，另测 18 个无效文件、3 个超限、4 个未命中、8 个用法错误和缺失文件。Windows 7 x64 只做静态兼容检查，仍需在目标机运行自测。

复验全库需要从早期完整导出解压的六个目录。在下例的 `EXPORT` 下，Windows 和 Linux 各有 LeanSDK-index、Packages-index、Mathlib-index，均包含原始的 INDEX.tsv、SYMBOLS.tsv 和模块文件。单独的演示包只含示例。去掉最后两个筛选参数可核对全部模块。

```console
python -B tools/span_catalog.py --root EXPORT --tool build/span/lean-span.exe --out build/paired.tsv --group Mathlib --module Mathlib.Data.Bool.Basic
```
