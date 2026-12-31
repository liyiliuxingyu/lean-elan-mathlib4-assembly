# 按模块名查看、重建和核对完整对象

第 150 阶段工具叫 `lean-table`。示例中的 .s 是项目的 x86-64 汇编清单，首行标明 `.table64 COFF` 或 `.table64 ELF`。它既能描述指令，也能保留通常由汇编器决定的节布局、符号编号、字符串偏移和重定位顺序。用随附工具回装可以逐字节比较原始 .o。程序的链接和运行仍需匹配的依赖、入口及链接器。

## 先在自己的电脑试一个模块

1. 在[验收表](../tests/tables/results.json)中检查本地压缩包的外层 SHA-256。选择含有目标系统名称的文件。Windows x64 可以使用两种包，Linux x86-64 也可以。将完整目录解压到短的、可写的路径，每套建议预留 9 GB 空间。保留随附许可和 Notices.zip。
2. 在现代浏览器中离线打开包内 Index.html。可以按 Lean 模块名、源文件路径或摘要查找。以 `Mathlib.Data.Bool.Basic` 为例，两个平台都对应 Modules/07355.s。单包页面只显示本包的记录，合并页面可直接切换同一编号。无浏览器时也可打开 UTF-8 的 Catalog.tsv。
3. 在 Windows 将选中的 .s 拖到 Rebuild.cmd。它生成新的 Object-* 目录和 Result.o、Result.s、SHA256.txt。脚本先核对重新导出的 .s，再显示 Result.o 的摘要，与索引里原始 .o 的 SHA-256 对照。双击 Win7-Test.cmd 可以自动核对随包样例，命令行运行可附加 `--batch`。
4. 在 Linux 上运行 `sh Linux.sh`。如有需要先运行 `chmod +x Tools/Linux/lean-table`。可用 `sha256sum -c SHA256SUMS.txt` 额外核对包内全部文件。自测会在新的 Tables-* 目录写入逐件结果和 Report.txt。成功退出码为 0。

| 目标包 | .s | 解压后字节数 | 自测样例 | 07355.o 的字节数 | 节数 | 重定位 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LeanAsm-Tables-Windows.zip | 16,709 | 6,224,532,202 | 8 | 7,521 | 36 | 68 |
| LeanAsm-Tables-Linux.zip | 12,295 | 5,640,602,774 | 7 | 8,072 | 40 | 53 |

每个平台有 8,803 个 Mathlib、2,890 个 Lean SDK 和 427 个依赖包模块，合计 12,120 对。此外 Windows 包有 174 个运行库单元、785 个 Elan 单元、3,627 个库成员和 3 个启动对象，Linux 包有 172 个运行库单元和 3 个启动对象。库成员按库名、成员名与归档偏移区分。另有 10,371 个 Windows 短导入成员按[第 148 阶段的 .import 格式](../windows/LIBRARY.md)保留。

Windows 7 SP1 x64 的静态 PE 检查覆盖 lean-table.exe 和 VerifyAssembly.exe，合计 2 个系统 DLL、21 个不同的导入函数。本机及 Linux 客体都已通过两个包的样例。Windows 7 x64 尚未实机执行，请用解压目录的 Win7-Test.cmd 复核。包内的命令行自测不需要 Python 和浏览器。批量脚本和项目构建环境另有依赖。

## 重建整套目录

以下命令从仓库根目录运行。假设相邻的 Windows 和 Linux 包分别解压为 LeanAsm-Tables-Windows 与 LeanAsm-Tables-Linux。两个入口都会使用包内与宿主匹配的汇编工具。批量脚本使用 Python 3.10 或更高版本，只依赖标准库。可用环境变量 LEANASM_PYTHON 指定 Windows 上的解释器。请使用可信、未改动的解压目录和包外的新输出位置。

```bat
windows\Restore-Tables.cmd ..\LeanAsm-Tables-Windows ..\RestoredWindows
windows\Restore-Tables.cmd ..\LeanAsm-Tables-Linux ..\RestoredLinux
```

```sh
sh linux/Restore-Tables.sh ../LeanAsm-Tables-Windows ../RestoredWindows
sh linux/Restore-Tables.sh ../LeanAsm-Tables-Linux ../RestoredLinux
```

在原命令末尾加 `--resume` 将重新计算并核对已有对象，补齐缺失文件。若任一已有文件不匹配，工具会报错并保留该文件。不要手工更改 Objects.txt。选择不同模块请另建目录。两种宿主都可直接运行 [table_restore.py](table_restore.py)，例如只重建一对同名模块。

```sh
python -B tools/table_restore.py ../LeanAsm-Tables-Windows ../OneWindows --only Mathlib.Data.Bool.Basic
python -B tools/table_restore.py ../LeanAsm-Tables-Linux ../OneLinux --only Linux/07355
```

`--only` 支持多个精确名称或索引键。默认单线程，`--jobs` 可指定 1 到 4，两个脚本默认用 2。程序验证目录的原始索引和宿主工具，按清单分批执行 build-all，将结果再次 dump-all，比较全部文本，再逐件核对对象大小、摘要和落盘内容。输出对应的 Modules/07355.o 等文件，并写入 SHA256SUMS.txt。批量恢复过的两个目标目录的 SHA256SUMS.txt 自身摘要如下。

| 目标 | 清单 SHA-256 |
| --- | --- |
| Windows | `66511454fdde6bfba2d9ca209c5046706167da8492f77ab423073b215f902104` |
| Linux | `9eebe4932cbc45c2c127fac3826cab5a9ac1158011751bad26d4dec9a7d43231` |

## 从源码构建与测试

仓库包含汇编器源文件、命令行脚本、生成工具、页面模板和[验收记录](../tests/tables/results.json)。上面两份大型包与原始参考数据留在本地。无需这些包即可从仓库构建工具，用自带的正例和反例测试，或转换自己的兼容对象。

```bat
python -B windows/build_reloc.py --table --out table-win
python -B tests/tables/check_tables.py table-win\Native\lean-table.exe
table-win\Native\lean-table.exe dump Example.o Example.s
table-win\Native\lean-table.exe build Example.s Copy.o
table-win\Native\lean-table.exe check Example.o Example.s
fc /b Example.o Copy.o
```

```sh
make -C linux test-table
build/lean4/lean-table dump Example.o Example.s
build/lean4/lean-table build Example.s Copy.o
build/lean4/lean-table check Example.o Example.s
cmp Example.o Copy.o
python3 -B tests/tables/verify_tables.py Example.o Example.s
```

独立检查器可加 `--previous Early.s`，比较同一对象原有的 .typed64 或 .reloc64 的指令与修正说明。单个对象限 32 MiB，汇编清单限 96 MiB。工具只接受当前支持的 AMD64 COFF 和 ELF64 小端可重定位对象。沿用第 149 阶段的[符号字段与辅助记录](../linux/SYMBOL.md)和第 146 阶段的[重定位格式](../linux/RELOC.md)。旧的 lean-symbol 和 lean-reloc 仍可独立使用。

## 头部、节表与名称

指令前为文件偏移。各字段保持固定宽度和原始顺序，下列是两种 07355.s 的节选。

```asm
00000000	.coff64 8664 0024 00000000 00000e61 00000072 0000 0000
0000008c	.coffsec 00000004 60501020 00000028 000005b4 000005dc 0001 =/109	# .text$lp_mathlib_Bool_ofNat
00000000	.elf64 0001 003e 00000001 0000000000001588 00000000 0028 0001
00000fb7	.str 00000001 ".text.lp_mathlib_Bool_carry"
```

- `.coff64` 给出机器类型、节数、时间戳、符号表起点、槽数、可选头长度和标志。`.coffsec` 给出序号、特征、原始长度、数据与重定位偏移、重定位数及八字节名称。上例中 /109 是原文件内的十进制字符串引用，其他数字字段按十六进制读取。
- `.elf64` 保存类型、机器、版本、节表偏移、标志、节数和节名表索引。固定的识别字节及结构大小由汇编器重建。`.elfsec` 保存索引、名称偏移、类型、标志、文件偏移、大小、链接、附加信息、对齐和单项大小。当前支持的对象各节装载地址为零。
- `.strsize` 保存 COFF 字符串表的总字节数。`.str` 使用原始偏移，并生成包括末尾零字节在内的字符串。共享后缀、ELF 的空字符串、COFF 的特殊 7F 首字节和节名称引用都会重新核对。

## 批量格式与复验路径

[分帧脚本](table_stream.py)使用 8 字节的 LEANOBJS 或 LEANTEXT，紧接小端 32 位记录数和 32 位零。每项为小端 32 位长度加原始字节，数量为 1 至 8,192，单个流不超过 192 MiB。记录不携带文件路径。任一项失败则拒绝整批，新输出路径不可已有同名文件。

```sh
python3 -B tools/table_stream.py pack objects Batch.bin First.o Second.o
build/lean4/lean-table dump-all Batch.bin Text.bin
build/lean4/lean-table build-all Text.bin Restored.bin
cmp Batch.bin Restored.bin
python3 -B tools/table_stream.py unpack text Text.bin NewListings
```

完整验收先用 189 批覆盖 29,004 个对象。Windows 和隔离的 Linux x86-64 客体分别执行两个方向。每批 Linux 导出结果的摘要都与 Windows 相同，回装流直接与输入逐字节比较。独立检查器再从二进制验证所有记录，逐组计数。打包前还核验每个清单键、名称与目标格式，包后重新解压并核对各项。用两份正式包运行批量恢复可从文本单独复现同一批对象。

需要复建 ZIP 时使用本地验收资料中的 Metadata.tsv、按四位编号分目录保存的 Objects.dat 和 Texts.dat，以及第 149 阶段的 LeanAsm-Notices.zip。Toolkit 目录按 Tools 相同的 Windows 和 Linux 子目录提供两个已校验的汇编器和 VerifyAssembly.exe。下列命令在新的 Tables-150 目录创建清单，合并页可复制到该目录的同级文件夹打开。

```sh
python -B tools/table_corpus.py derive --root Tables-150 --metadata Metadata.tsv --batches Batches
python -B tools/table_corpus.py index --root Tables-150 --tools Toolkit --notices LeanAsm-Notices.zip --prefix Tables-150/
python -B tools/table_corpus.py zip Tables-150/Windows LeanAsm-Tables-Windows.zip
python -B tools/table_corpus.py zip Tables-150/Linux LeanAsm-Tables-Linux.zip
```

## 还没有解释的字节

本轮共 2,174,071,608 个目标字节，对应 11,841,566,225 个清单字节。4,518,427 个节头和 4,372,603 条字符串已有明确字段。仍有 98,303,015 字节使用 .hex，其中 93,726,407 字节属于非执行节，4,576,608 字节位于布局间隙。保留原始字节足以重新链接，进一步解释其含义需要分别分析数据格式。项目的证明检查覆盖度仍按[独立验收范围](../CONTINUE_HERE.md)统计。
