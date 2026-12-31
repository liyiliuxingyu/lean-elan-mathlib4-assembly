# 按名字提取 Intel 指令

## 同一段 Lean 代码的两种汇编

Lean 4 用 Lean 实现了大部分编译器，内核与运行时还有 C++ 等代码。这里用的 C 后端先把可执行定义编译成 C，再用目标平台的 C 编译器生成机器码。Elan 的上游实现使用 Rust。Mathlib 中的证明在生成可执行代码时通常会被擦除，原始声明及证明仍要从模块和证明项核对。

```text
Basic.lean  →  Basic.c  →  gcc -S  →  Compiler.s  →  as  →  ViaText.o
                  ↓
                gcc -c  →  Direct.o  →  lean-object --image  →  Recovered.s
                              ↑                                      ↓
                        逐字节比较  ←  Again.o  ←  lean-assemble
```

图中 `lean-object` 与 `lean-assemble` 指对应平台的完整对象工具。第一种文本由编译器生成，第二种由已有目标文件恢复。目标文件通常不包含原来的局部标签、宏和注释。普通反汇编列表也不足以重现符号表、节对齐、展开信息和重定位。项目使用 `.image64` 逐条重新编码可执行部分，保留其它部分的原始布局，再校验完整文件。不同工具、参数和构建环境的输出可能不同。

新增的 [lean-slice](lean-slice.s) 用汇编读取已知格式的 COFF 或 ELF 目标文件，直接输出所选函数的指令片段，使用与整文件工具相同的布局检查、解码、编码和渲染实现。输入无需预先生成函数目录或逐字节清单。两种宿主都能处理两种格式。

## 运行与边界

```text
lean-slice INPUT.o SYMBOL NEW.inc [ORIGIN]
```

- 参数是原始目标文件、区分大小写的完整链接符号名、新文件和可选的八位十六进制起始偏移。符号限 1 至 4096 个可打印非空格 ASCII 字符。省略偏移会保留原文件位置。输出是 `.image64` 格式的指令行，不含文件头、节表或封装程序。
- 支持已校验布局的 x86-64 可重定位对象。输入文件上限 16 MiB，单个函数上限 256 KiB。ELF 接受已定义的 `STT_FUNC` 和非零 `st_size`。Clang COFF 用以符号命名、从偏移零开始的独立 `.text$SYMBOL` COMDAT 节长度。GNU COFF 的 `.text` 可以包含多个函数，需要 `.pdata` 中匹配的起止位置、有效的 `.xdata` 位置及每行三条对应节符号的 `ADDR32NB` 重定位。实现见[函数边界](../lean4/function-range.inc)。
- 工具不以相邻符号推断结尾。缺少边界、同名多重定义、长度溢出、指令无法按原字节重新编码、片段与代码重定位相交、输出文件已经存在等情况都拒绝。退出码 0 表示成功，1 表示输入输出或格式错误，2 表示用法错误。
- 只处理可信构建输入。调整行首偏移不会改变指令中的地址或立即数。即使没有重定位，分支也可能离开函数，RIP 相对寻址、线程存储、间接调用和调用约定仍可能需要外部环境。完整程序需要额外验证，不能用这个命令自动判断任意代码是否能独立运行。

## 构建工具

从仓库根目录用 GNU binutils 和 Python 3.11 以上运行。Windows 的可选 `--tools` 用本次生成的对象工具和链接器做自举对照。各输出目录必须是新目录。

```bat
python -B windows/build_elf_link.py --out seed
python -B windows/build_slice.py --out slice-win --tools seed/Native
python -B tests/slice/check.py slice-win/Native/lean-slice.exe
```

```sh
make -C linux -j2 test-slice scalar-images elf-link
build/lean4/lean-slice --help
```

[边界测试](../tests/slice/check.py)验证六次成功提取、三个已占用的输出和另外 36 个拒绝。新版解码器同时覆盖带 FS 或 GS 段前缀的 64 位内存源算术。Alpine 上直接用项目重建的 `leanc` 指向 GCC，默认生成的 `Rebuilt.c` 目标中含两处 `sub rdx, qword ptr fs:[40]`。保留原始保护代码，核对完整机器码。

## 固定实验

对固定的 `4.39.0-nightly-2026-12-19` 和 Mathlib 副本，使用 [Rebuilt.lean](../examples/Rebuilt.lean) 和 `Mathlib.Data.Bool.Basic` 生成的 C。Windows 使用 MSYS2 MinGW-w64 GCC 16.2.0 与 GNU as 2.47.20260726，Linux 使用 Alpine GCC 14.2.0 与 GNU as 2.44。两种系统各有两个模块、四个优化选项。两份 Clang 对照取自[三元异或样本](../tools/FIXED.md)。包内的 `include` 使用相对路径，从而避免在未优化对象中写入开发机目录。Linux 初测使用 `LEAN_CC=/usr/bin/gcc` 和重建的 `leanc`，包内的可选编译器复验直接运行 GCC。

| 平台 | Clang 对照 | GCC -O0 | GCC -O1 | GCC -O2 | GCC -Os |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows COFF 函数字节 | 36 | 108 | 31 | 27 | 28 |
| Linux ELF 函数字节 | 36 | 107 | 30 | 27 | 33 |

[清单](../tests/slice/expected.json)记录每个目标的两份汇编摘要、原文件偏移、函数机器码以及对应调用对象和可执行文件摘要。两个系统的原生工具各自核对全部 18 份目标文件，总计 6,415 行可执行区汇编。函数大小只说明这组构建的字节数。

Windows 离线包运行 `Win7-Test.cmd --batch`。Linux 运行 `sh Linux.sh`。两端都从汇编恢复提取工具，随后重新还原 18 个对象，从中提取 10 份指令并组装调用对象。Windows 链接十个程序并运行五个 PE，Linux 链接并运行五个 ELF。每个程序按 000 到 111 的顺序执行八次，预期掩码为 150。两端各有五个真实对象的拒绝测试。Win7 x64 仍限静态检查，已验证现代 Windows x64 和离线的 Linux x86-64 虚拟机。

在具有相同 GCC 和 GNU as 的环境可另运行 `From-C.cmd --batch` 或 `sh From-C.sh`。脚本比较编译器直接生成的目标、编译器汇编经 GNU as 生成的目标、基准目标和编译器汇编文本。页面 `Index.html` 的路径演示只实现这十个样本需要的低字节、栈槽和零标志运算。页面不调用可执行文件。

## 重建实验包

[打包工具](../tools/slice_package.py)在 Windows 开发机上使用下列固定输入，先核对摘要，再生成调用片段、对照页面和离线包。它会执行经过摘要检查的工具。准备一个可信的输入目录，结构如下。

- 根目录包含 `Basic.lean`、`Basic.c`、`Rebuilt.c`、对应 SDK 的 `include/lean/` 和三元异或包的 `LICENSES/`。四个头文件的摘要见清单。仓库内提供 `Rebuilt.lean`。
- `Windows/` 和 `Linux/` 保存清单 tools 下列出的程序和各自的 `slice.o`。Windows 使用上述 seed 和 slice-win 产物，Linux 使用 `build/lean4/`。
- `Objects/{Windows,Linux}/{BasicC,Basic0,Basic1,Basic2,Basics,Rebuilt0,Rebuilt1,Rebuilt2,Rebuilts}/` 各放 `Direct.o` 与 `Compiler.s`。从已验证的 Clang 样本取两组 BasicC，其余 16 组的生成命令见 [Windows](../tests/slice/From-C.cmd) 和 [Linux](../tests/slice/From-C.sh)。
- `Templates/` 保存十个调用模板目标，例如 `Windows0.o` 和 `LinuxC.o`。按上表的函数大小给 [xor3.s](../tests/slice/xor3.s) 指定 `FN_BYTES`，Windows 另加 `WIN64=1`。使用各自的 GNU as，例如 `as --64 --defsym WIN64=1 --defsym FN_BYTES=108 -o Templates/Windows0.o tests/slice/xor3.s`。不要执行空模板。打包时从相对调用的落点确定留空范围，并核对填入机器码后的完整对象。

```bat
python -B tools/slice_package.py --inputs data --out LeanAsm-Slice.zip
```

[离线使用说明](../tests/slice/README.txt)列出了所有入口和验证条件。Git 仓库只保存源码、构建方法和小型验证清单。
