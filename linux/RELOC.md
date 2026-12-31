# 把重定位表还原成可检查的汇编记录

`lean-reloc` 处理可信的 Windows AMD64 COFF 和 Linux x86-64 ELF 可重定位文件。Windows 和 Linux 共用[汇编主程序](lean-reloc.s)与[记录编解码器](../lean4/reloc-records.inc)。把一份目标导出为文本，再从文本重建原文件，无需原始 C、编译器汇编、符号清单或原目标文件的副本。格式沿用文件布局，修改时需要同时满足节范围、记录和代码的约束。

## 第一次运行

在 Linux 仓库根目录运行以下命令。选一个可写的空目录存放生成物。要对照旧清单，可额外生成原来的 .image64 文件。

```sh
make -C linux -j2 test-reloc scalar-images
mkdir one
build/lean4/lean-reloc dump build/lean4/reloc.o one/Reloc.s
build/lean4/lean-reloc build one/Reloc.s one/Reloc.o
build/lean4/lean-reloc check build/lean4/reloc.o one/Reloc.s
cmp build/lean4/reloc.o one/Reloc.o
build/lean4/lean-object-scalar --image build/lean4/reloc.o one/Prior.s
python3 -B tests/reloc/verify.py build/lean4/reloc.o one/Reloc.s --prior one/Prior.s
```

Windows 开发环境准备好 Python 和 MinGW-w64 GNU as、ld 后，可在命令提示符中运行下列命令。也可以在构建时用 `--tools` 指定已有的 lean-object-elf.exe、lean-assemble-elf.exe、lean-link.exe 所在目录，额外验证引导结果。

```bat
python -B windows/build_reloc.py --out reloc-win
python -B tests/reloc/check.py reloc-win\lean-reloc.exe
reloc-win\lean-reloc.exe dump reloc-win\reloc.o New.s
reloc-win\lean-reloc.exe build New.s New.o
reloc-win\lean-reloc.exe check reloc-win\reloc.o New.s
fc.exe /b reloc-win\reloc.o New.o
python -B tests/reloc/verify.py New.o New.s
```

`dump` 在写文件前重新组装并比较全部字节。`build` 重新导出并比较全部文本，连注释也必须与重建的对象相符。`check` 只读，比较原对象和指定文本。成功返回 0，文件错误、格式不支持、输出路径已占用或比对不符返回 1，命令用法错误返回 2。上限为 16 MiB 目标和 96 MiB 文本。只在可写目录中指定新的输出文件。对外部输入应另行检查来源和可信摘要。一次成功的回装证明这一对输入彼此一致，不能证明代码的正确性或来源。

## 从一个字节观察链接

在 [LeanAsm-Reloc 离线包](../tests/reloc/README.txt) 中打开 Index.html，切换求和位和进位。网页会展示真实文件中取出的字段，并能保存四份完整调用方汇编。用 Windows 的 `Win7-Test.cmd` 或 Linux 的 `sh Linux.sh` 实际重组工具和运行对应平台的样本。

[入口程序](../tests/reloc/Entry.s)用两条 LEA 同时引用两个符号，再用 CALL 选择其中一个。两份调用方链接前的 CALL 都是 `e8 00 00 00 00`。以下是求和位时的调用记录。

```text
00000110	.reloc 00000001 00000033 0000000a REL32	# lp_mathlib_Bool_xor3
00000198	.reloc 00000001 0000002e 00000002 fffffffffffffffc PLT32	# lp_mathlib_Bool_xor3
```

第一行来自 Windows，第二行来自 Linux。把调用目标改为 `lp_mathlib_Bool_carry` 后，两个平台各自的调用方 .o 只有一个字节变化。文本中需要同步更新重定位行和代码行的 fixup 注释。

| 观察位置 | Windows | Linux |
| --- | --- | --- |
| .o 中变化的文件偏移 | 0x114 | 0x1a4 |
| 符号索引，十进制 | 10 → 11 | 2 → 3 |
| 链接后调用求和位 | e8 39 00 00 00 | e8 2d 00 00 00 |
| 链接后调用进位 | e8 5f 00 00 00 | e8 53 00 00 00 |

目标函数来自 Clang 编译的真实 Mathlib.Data.Bool.Basic 模块。自测重建完整 Basic.o，再用 [lean-slice](SLICE.md) 提取两段指令，填入[模板](../tests/reloc/Functions.s)的两个空位。第一段 36 字节，后接 2 字节 UD2，第二个入口因此靠后 38 字节。两个平台的相对位移都相差 38，Windows 成品还改变了一个 PE 校验和字节。不要直接运行未填充的模板。

输入依次为 000 至 111，输出依次写入第 0 至 7 位。求和位掩码为 150，进位掩码为 232，各自为对应进程的预期退出码。逐位提取后，求和位加两倍进位等于三个输入之和。开发对照见[四个成品和完整对象的摘要](../tests/reloc/expected.json)。Windows 的脚本实际运行 PE 并比较两份 ELF，Linux 脚本实际运行 ELF。Windows 7 x64 仅完成静态检查，仍需在目标机运行自测。

## 文本字段

第一行是 `.reloc64 COFF` 或 `.reloc64 ELF`。行首八位十六进制数给出记录自身在文件中的偏移。字段采用小写十六进制，分隔和换行保持 ASCII、制表符、单个空格和 LF 的约定。每条 .reloc 行顺序记录目标节号、节内偏移、符号表下标、ELF 显式加数、类型和对应名称注释。ELF 加数保留 64 位补码，示例的 fffffffffffffffc 是负四。COFF 的隐式加数留在被修改的字节中。符号下标保留原编号，COFF 主记录的辅助槽不能作为目标。

| 格式 | 识别的类型号和文本 |
| --- | --- |
| COFF | 1 ADDR64，2 ADDR32，3 ADDR32NB，4 REL32，11 SECREL |
| ELF RELA | 1 ABS64，2 PC32，4 PLT32，10 ABS32，11 32S，19 TLSGD，20 TLSLD，21 DTPOFF32，23 TPOFF32，42 REX_GOTPCRELX |

COFF 每条记录 10 字节，ELF64 RELA 每条 24 字节。COFF 超过常规容量时，.count 保留计数记录，值包含计数记录本身。原始存储次序与按代码偏移查找的次序分开处理。工具检查写入字段宽度、越界、重叠、无效类型和名称。这里的类型支持指解析和重建，具体链接器可应用的类型另见各自的链接说明。旧 .image64、GNU as 文件和单独的 .inc 片段仍走各自的入口。节头、符号表、字符串表和部分非代码数据继续用 .hex 表示。

## 全量验证

[核对记录](../tests/reloc/results.json)分为三部分。两端的开发测试都覆盖 8 份有效输入及 87 项预期拒绝，含带 65,536 条重定位的 COFF 大表。另取 46 份目标在两个宿主上重建并比较全文，含前一阶段的 18 个 GCC 和 Clang 样本。这些对照不计入下面的全量统计。

| 原始对象 | 文件数 | 代码重定位 | 其他重定位 |
| --- | ---: | ---: | ---: |
| Windows 模块 | 12,120 | 14,493,634 | 1,814,555 |
| Linux 模块 | 12,120 | 14,652,635 | 405,401 |
| Windows 运行支持 | 174 | 54,565 | 24,593 |
| Linux 运行支持 | 172 | 49,153 | 9,238 |
| Windows Elan | 785 | 115,199 | 175,917 |
| 合计 | 25,371 | 29,365,186 | 2,429,704 |

在 Windows 宿主上导出、回装并逐字节对照全部 25,371 个 .o，其中 25,286 个有重定位。独立的 [Python 表解析器](../tests/reloc/verify.py) 从原始表顺序核对了 2,190,061 张非空表中的 31,794,890 条记录，共 529,578,878 字节。Elan 有 87 处相邻记录的节内偏移不递增，导出后原序保留。代码区段连同 fixup 注释逐段对照第 142 阶段的清单。两种核对分别检查文本语义和文件可逆性。

## 按函数检索

从第 132 阶段的 517,741 对公开函数中筛出两端代码区都没有重定位的 24,246 对。对 3,121 个模块分别调用两个目标格式的提取路径。48,492 份 .inc 与旧模块的对应代码段逐字节一致，359,184 行中含 36 行 .nops。10,326 对代码相同，10,505 对等长但内容不同，1,801 对 Windows 较长，1,614 对 Linux 较长。没有重定位只是一项筛选条件，仍需检查调用约定、寄存器、栈、跳转与运行时依赖。

[离线查询](../tests/reloc/Slices.txt)可直接打开 Index.html。使用仓库的[生成脚本](../tools/slice_browser.py)复验时，准备固定版本的函数索引压缩包和 [Native 目录](../tools/FIXED.md)，两端均需包含 libLeanAsm.a、MODULES.tsv 和程序入口。脚本使用 Python 3.10 或更高版本，执行 48,492 次 lean-slice，每次都在临时目录中读取已核对的对象。

```sh
make -C linux slice
python3 -B tools/slice_browser.py --tool build/lean4/lean-slice \
  --index LeanAsm-Function-Index.zip --windows Native-Windows --linux Native-Linux \
  --output LeanAsm-Slices.zip
```

## 生成演示包

[准备脚本](../tests/reloc/prepare.py)把唯一一处直接调用替换为进位函数，保持两个 LEA 引用不变。使用对应平台的 GNU as。下面两行分别在 Windows 和 Linux 开发环境中运行，Basic.o 为该平台的原始 BasicC/Direct.o。

```text
python -B tests/reloc/prepare.py Windows Basic.o Cases/Windows
python3 -B tests/reloc/prepare.py Linux Basic.o Cases/Linux
```

在 Windows 构建机合并两个 Cases 目录。Seed/Windows 和 Seed/Linux 中放置[清单](../tests/reloc/expected.json)的 seeds 列出的 11 份工具目标与 8 个工具。Windows 的链接器和核验器来自[双平台引导套件](ELF-LINK.md)。Linux 使用 `make -C linux reloc elf-link slice` 生成的工具和目标，pack-sha256.o 复制为 sha256.o。输入目录受固定工具链摘要约束。LICENSES 使用与第 145 阶段相同的许可目录。

```bat
python -B tools/reloc_package.py --seed Seed --cases Cases --licenses LICENSES --out LeanAsm-Reloc.zip
```

仓库保存源文件、构建和测试脚本与小型核对数据。离线包和批量目标另行保存。
