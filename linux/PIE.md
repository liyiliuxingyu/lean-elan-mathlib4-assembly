# 从 ELF 目标重新链接 Linux 版 Lean

第 144 阶段增加一个用 x86-64 汇编实现的固定布局链接器。可以在 Windows x64 或 Linux x86-64 上生成相同的 Linux 成品。使用同一组已核定的目标文件、归档和布局时，输出与开发时保留的 LLVM 参考程序逐字节一致。

## 两个起点

- 已有离线包时，小包先读 [README.txt](../tests/pie/README.txt)。Windows 运行 `Win7-Test.cmd --batch`，Linux 运行 `sh Linux.sh`。完整版先读 [FULL.txt](../tests/pie/FULL.txt)，分别运行 `Full.cmd --batch` 和 `sh Full.sh`。每次创建新目录，保留日志和输出。Windows 7 x64 仅检查小包的 7 个 PE 和提供自测程序，尚待实机测试。
- 源码仓库包含程序、开发工具、测试、脚本和[对照数据](../tests/pie/results.json)。大体积库、离线包和固定布局留在构建机。仅使用源码也可以编译链接器和检验重定位计算。用 `PIE_KIT` 指定另行准备的解压目录，增加真实输入测试。

```sh
make -C linux -j2 test-pie
make -C linux -j2 test-pie PIE_KIT=/absolute/path/LeanAsm-PIE
build/lean4/lean-link-pie --help
```

Windows 使用 MinGW 的 as、ld 和 Python 3.12。`--tools` 指向[第 141 阶段](ELF-LINK.md)中的 Windows 子目录，提供它后会从刚编出的 COFF 再导出汇编，重组两份目标并重新链接，核对两个 EXE。只用 GNU 工具构建时可以省去该选项。

```powershell
python -B windows/build_pie.py --out pie-win --tools "$ELFKit\Windows"
python -B tests/pie/check.py --linker pie-win/lean-link-pie.exe
python -B tests/pie/check.py --linker pie-win/Native/lean-link-pie.exe --kit "$PieKit" --builder "$PieKit\Windows\lean-fixed.exe" --assembler "$PieKit\Windows\lean-assemble-elf.exe"
```

## 一个调用是如何连起来的

[Entry.s](../tests/pie/Entry.s) 枚举三个布尔参数，[Data.s](../tests/pie/Data.s) 提供常量与线程变量。第三个输入是由 [lean-fixed](../tools/FIXED.md) 从样本恢复的索引静态库，其中包含 `Mathlib.Data.Bool.Basic` 的真实目标。示例的 11 条重定位包括 2 对 TLS 记录，合起来对应 9 处指令或指令序列。

| 位置 | 链接器的操作 | 核对值 |
| --- | --- | --- |
| `0x137A` | 计算要调用的 `lp_mathlib_Bool_xor3` 相对下一条指令的位移 | `0x1420 − 0x137F = 0xA1`，写入 `A1 00 00 00` |
| `0x1398` | 对可直接绑定的 MOV 改用 LEA | 目标 `expected` 位于 `0x350` |
| `0x13A1` | ADD 仍经全局偏移表间接取址 | 同一符号的 GOT 槽位于 `0x25A0` |
| `0x13BB` 和 `0x13CE` | 将 TLSGD、TLSLD 及各自的 PLT32 伙伴转换为固定长度的线程相对指令 | `mask` 位于线程指针减 4 字节 |
| `0x13F4` | 跳到汇编生成的 write 跳板 | `0x1460` 处再经 `0x25C0` 槽位转到系统库 |

从 `.a` 选出的函数长 36 字节。示例在 x86-64 musl 上实际执行，按 000 到 111 的顺序将真假值放到第 0 至第 7 位，结果为 `0x96`。进程用 150 作为预期退出值，驱动脚本核对输出文本和退出值后返回 0。没有 musl 加载器时，Linux 脚本明确标出跳过执行，仍会核对 ELF。

## 固定布局包含什么

1. [开发工具](pie_layout.py)在匹配的 LLVM 版本上执行参考链接。它读取输入 ELF 的节表、符号、重定位、GNU 归档成员和链接映射，逐段解释输入指令和参考指令之间的差异。记录每个输入的 SHA-256、选中的节与目的位置、逐符号的地址及 GOT 槽，以及参考程序中代码区前后的字节。符号绑定由参考程序和重定位公式反推得到。布局不保存成品的 `.text`、`.init`、`.fini` 和 `.plt` 字节。
2. [汇编入口](lean-link-pie.s)核对核定的 8 个布局之一、输入数量与摘要。[文件操作](pie-io.inc)分开处理两个平台。[归档与目标读取](pie-input.inc)从实际输入取得各个代码节。[重定位实现](pie-rela.inc)逐条处理 PC32、PLT32、TLSGD、TLSLD、DTPOFF32 和 REX_GOTPCRELX，生成 PLT 头和每个 16 字节跳板，并填入节间空隙。
3. 汇编程序比对整个 ELF 的 SHA-256 后才创建新文件。完整包再独立核对 7 份成品。现有文件、同长度的输入改动、顺序错误和未知布局都在拒绝测试之列。只处理可信的固定版本输入。
4. 生成新布局仍需参考链接。节的选取、符号解析和非执行区内容依赖参考结果，运行动态程序仍需对应的加载器和库。这个阶段解决了固定输入的末端链接。源码变更、任意新模块和一般动态链接超出当前支持范围。

## 重建规模

| 程序 | 取用对象 | 可执行输入节 | 代码重定位 | PLT 入口 | 文件字节 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `lean` | 2,865 | 313,695 | 8,639,620 | 390 | 348,171,504 |
| `lake` | 3,027 | 333,130 | 9,326,445 | 388 | 370,758,520 |
| `leanir` | 2,864 | 313,940 | 8,649,374 | 388 | 348,483,184 |
| `leanchecker` | 2,867 | 314,599 | 8,657,350 | 388 | 348,813,496 |
| `leanexport` | 2,869 | 315,147 | 8,677,448 | 388 | 349,413,192 |
| `leanc` | 2,864 | 313,725 | 8,640,691 | 388 | 348,205,240 |
| `everything` | 12,091 | 190,076 | 7,567,187 | 205 | 262,999,472 |

按成品分别累计，共读取 1,471,513,170 字节输入代码，写入 60,158,115 处代码重定位，生成 2,535 个 PLT 入口。459,622 次 MOV 可以改用 LEA。不同程序可复用相同模块，这些总数包含复用。七份布局合计 990,490,024 字节，其中 891,145,488 字节来自非执行区。完整包另有 12,120 个模块、172 个运行支持对象和 3 个启动对象的汇编。

## 重新生成对照和离线包

需要固定版本的工具链、[库与运行支持](../tools/FIXED.md)、[Alpine 输入清单](alpine-packages.tsv)和 [musl 1.2.5 源码](https://musl.libc.org/releases/musl-1.2.5.tar.gz)中的 COPYRIGHT。`Inputs` 由 [runtime_inputs.py](runtime_inputs.py) 准备。`Native` 和 `Support` 可用第 142 阶段 Linux 完整包的 `lean-fixed Modules Native` 和 `lean-fixed --images Runtime Support` 重建，其中包括 dso-handle.o 和 Everything.o。开发工具使用已核定的 Windows LLVM 文件哈希。保存每份完整参考文件和链接图需要额外磁盘空间。

```powershell
python -B linux/runtime_inputs.py --cache "$Cache" --out Inputs
python -B linux/pie_layout.py --native Native --runtime Support --inputs Inputs --clang-dir "$LLVM" --out Profiles
```

只生成一份对照时加 `--program shell` 等选项。生成完整包时保留全部七份。`$LinuxTools` 指向在 Linux 上构建的 `build/lean4`，需要 `lean-link-pie` 和 `link-pie.o`。包生成器以第 142 阶段固定版本的 Linux 离线包为输入，校验其整包和内部清单。每个压缩包必须选择新文件名。

```powershell
$common = @("--fixed", "LeanAsm-Fixed-Linux.zip", "--inputs", "Inputs", "--windows", "pie-win", "--linux", "$LinuxTools", "--clang-dir", "$LLVM")
python -B tools/pie_package.py @common --out LeanAsm-PIE.zip
python -B tools/pie_package.py @common --profiles Profiles --copyright "$Musl\COPYRIGHT" --out LeanAsm-PIE-Build.zip
```

## 实际运行的依赖

使用 x86-64 musl 环境、与开发清单匹配的动态库、固定版本 Lean 的 include/lean 和 lib/lean/Init 及相应模块记录。`leanc` 是 C 编译器驱动程序，这批固定输入的默认编译器为占位符，调用时显式设置 `LEAN_CC`。核对脚本还使用 GNU as、Python 3 和常用 shell 命令。脚本需要一个新的输出目录。解压或从 Windows 复制后请检查程序的执行权限。

```sh
LEAN_CC=/usr/bin/gcc sh tests/pie/sdk.sh "$BIN" "$LEAN_SYSROOT" results-pie
```

[核对脚本](../tests/pie/sdk.sh)运行 Lean 和 Lake，核对从 Lean 生成的 C 及 GCC 直接编译和先发出汇编再组装的结果。它拒绝错误证明，使用 leanexport 和 leanchecker 分别导出并回放 `check_id` 和 `Nat.add_comm`，使用 leanir 生成 IR 和 C，最后比较 everything 的 264 组输入以及非法输入的退出码。编译器生成的机器码和证明回放是两项独立检查。
