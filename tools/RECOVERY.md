# 从目标文件恢复可重新组装的汇编

同一个 Lean 模块可以用两条路线生成 Intel 汇编。保留了 C 时，直接让 Clang 输出 `.s` 即可。若手里只有本项目导出的 `.o`，可以读取指令、符号和重定位，重新构造一份 `.s`。两份文本的局部标签、对齐指令和注释可能不同。这里要求重新组装的目标文件匹配输入，再检查静态库和链接结果。

```text
.lean → Lean 4 → .c → Clang -S → .s → 汇编器 → .o → 链接器 → EXE / ELF
                        └─ Clang -c ──────────→ .o
                                               ├─ llvm-objdump -dr → 阅读清单
                                               ├─ recover_object.py → 新 .s → 新 .o → 逐字节检查
                                               └─ lean-object → 新 .s → lean-assemble → 新 .o
```

Lean 4 的编译器大量使用 Lean 自身编写，上游内核和运行时还包含 C++。C 是本实验采用的代码生成后端。目标文件里已经有机器指令和待链接的数据，C 编译器不需要再把 `.o` 当作 C 源码读取。早期的[手写 UInt64 生成器](../lean4/UINT64-COMPILER.md)可以绕开 C 和外部汇编器，直接编码它支持的指令。

Windows 整合包中可在 `Lean-Builder` 目录执行 `LeanAsmBuild.exe --via-object examples\Probe.lean NewOutput`。它先让 Lean 输出 C，再直接编译为 `Direct.obj`，经便携程序还原、组装和比对后用新目标文件链接。若已有项目生成的 AMD64 COFF，只需 `LeanAsmBuild.exe --roundtrip example.o Rebuilt`，同目录放置 `lean-object.exe` 和 `lean-assemble.exe` 即可。这一步不会链接或调用 Clang。有关输入范围请看[驱动说明](../windows/BUILDER.md)。

## 先试一个文件

以下命令从仓库根目录运行，输入应来自可信的工作副本。示例使用 Windows x64、Python 3.11 以上和 MSYS2 CLANG64 的 LLVM 23.1.7。采用新输出目录。命令不会运行输入代码。Linux 目标在同一台 Windows 主机交叉处理。

```powershell
$bin = '../copy/clang64/bin'
$llvm = "$bin/libLLVM-23.dll"
python -B tools/recover_object.py object build/UInt.o --llvm $llvm --out build/recovered
Get-Content build/recovered/RECOVERY.json
Get-Content build/recovered/code.s -TotalCount 45
```

输入格式从文件头识别。`--sha256` 可固定原始目标文件的摘要。`--clang-dir` 指向 `clang` 和 `llvm-objdump` 的目录，默认使用 LLVM 动态库所在目录。输出只有在重新组装和比对成功后才会放入目标目录。

| 文件 | 内容 |
| --- | --- |
| `code.s` | 带符号的 Intel 语法汇编，可编辑和重新组装 |
| `code.o` | Clang 集成汇编器从 `code.s` 组装的目标文件 |
| `code.disasm.txt` | 从新目标文件生成的机器码与重定位清单 |
| `RECOVERY.json` | 输入、输出和汇编文本的摘要，指令计数和比较结论 |

COFF 比较仅将头部偏移 4 至 7 的时间戳清零。`raw_equal` 表示原始输入与保存的输出是否逐字节相同。Linux ELF64 没有归一化步骤。全量测试中使用的 Windows 输入已统一时间戳，恢复后的文件也逐字节相同。

## 从两个平台的 Native 目录批量恢复

`Native` 的来源见[静态库说明](README.md#静态库)。它包含 `libLeanAsm.a`、五个程序入口、`NATIVE.json`、`MODULES.tsv` 与许可证。恢复汇编时不读取原始 `.lean`、`.c`、`.s` 或反汇编清单。处理工具在写入 ZIP 前会用 LLVM 逐个重新组装和比对。`--sha256` 在此模式下固定 `NATIVE.json` 的摘要。

```powershell
python -B tools/recover_object.py native build/native-win --llvm $llvm --out build/w/LeanAsm-Windows-x64-FromObjects.zip
python -B tools/recover_object.py native build/native-linux --llvm $llvm --out build/l/LeanAsm-Linux-x64-FromObjects.zip
```

两份 ZIP 均兼容[第 53 阶段的汇编恢复与链接工具](ASSEMBLY.md)。以下选用 Windows。Linux 换用对应 ZIP、输出目录和运行时。供选择的 `preassemble.py` 使用独立的空缓存批量组装，可省去逐模块启动 Clang 的开销。只对可信的汇编执行此步骤。复验本次发布的包时，从[验证记录](../tests/export/OBJECT-RESULTS.json)读取预期摘要。自行生成的包请先单独核验来源和摘要。

```powershell
$zip = 'build/w/LeanAsm-Windows-x64-FromObjects.zip'
$h = (Get-Content tests/export/OBJECT-RESULTS.json -Raw | ConvertFrom-Json).results.Windows.archive_sha256
python -B tools/assembly_only.py check $zip --sha256 $h
python -B tools/assembly_only.py restore $zip --sha256 $h --clang-dir $bin --module Mathlib.Data.UInt --out build/w/one
python -B tools/preassemble.py $zip --sha256 $h --cache build/w/cache --llvm $llvm --jobs 2
python -B tools/assembly_only.py restore $zip --sha256 $h --cache build/w/cache --clang-dir $bin --out build/w/Native
```

按[汇编重建说明](ASSEMBLY.md)分别用新生成的 `Native` 和对应平台的运行时链接，输出放到 `build/w/Linked` 与 `build/l/Linked`。运行下面的检查。两边都应包含 `one` 中的 UInt 小样。

```powershell
python -B tests/export/recover_object_check.py --llvm $llvm
python -B tests/export/recovery_report.py --windows build/w --linux build/l --out build/result.json
```

## 用 Windows 汇编驱动批量恢复

只处理一个模块时，直接使用 [Lean-Builder](../windows/BUILDER.md#从目标文件还原) 的 `--recover`。批量验收时，用下面的脚本调度同一个驱动。它检查原始归档并拆出每个 COFF，开独立进程还原，再逐个核对原件、输入副本和输出。不要向它提供不可信的目标或缓存。初次验证时使用空目录。驱动会使用整合包内的 LLVM，独立复验还要准备上文的 `$bin`、`$llvm` 和[运行时输入](ASSEMBLY.md)。

```powershell
$builder = 'build/drop/Lean-Builder/LeanAsmBuild.exe'
$zip = 'build/native-check/LeanAsm-Windows-x64-FromObjects.zip'
python -B windows/recover_modules.py --builder $builder --native build/native-win --out $zip --jobs 2 --cache build/native-check/recovery
$h = (Get-FileHash -Algorithm SHA256 $zip).Hash.ToLowerInvariant()
python -B tools/assembly_only.py restore $zip --sha256 $h --clang-dir $bin --module Mathlib.Data.UInt --out build/native-check/one
python -B tools/preassemble.py $zip --sha256 $h --cache build/native-check/cache --llvm $llvm --jobs 2
python -B tools/assembly_only.py restore $zip --sha256 $h --cache build/native-check/cache --clang-dir $bin --out build/native-check/Native
python -B windows/assembly_suite.py link --support build/support-win --native build/native-check/Native --clang-dir $bin --out build/native-check/Linked --program all
python -B tests/export/native_recovery_report.py --windows build/native-check --builder $builder --probe build/probe-check/TESTS.json --everything build/everything-check/TESTS.json --out build/result-native.json
```

两份 `TESTS.json` 由[编译测试](../windows/BUILDER.md#从工作副本构建)生成。自行生成的摘要只能核对后续读取是否一致。复验发布件时先对照[本次验收记录](../tests/export/NATIVE-RECOVERY.json)中的 `result.archive_sha256`。它和上一节的归档由两个不同的恢复程序生成，各有自己的摘要。验收要求静态库和最终程序完全相同。

## 便携版还原与独立验证

[lean-object.exe](../windows/lean-object.s) 通过 Win32 读取原文件，使用[汇编解码器](../lean4/amd64-decode.inc)获取指令边界、助记符和操作数。它和 Lean-Builder 共用 [COFF 解析](../windows/recover-coff.inc)及[符号处理](../windows/recover-code.inc)。普通文本输出只需便携程序，支持 Unicode 路径，输出文件必须为新文件。`-` 表示标准输出。便携版示例可在 cmd 中运行。

```bat
bin\lean-object.exe examples\Demo.o new.s
fc /b examples\Demo.s new.s
```

只用于本项目固定工具链生成的可信 LLVM AMD64 COFF 模块。输入上限 128 MiB，输出空间上限 512 MiB。工具按文件格式读取数据，不会加载输入代码。遇到无法识别的编码、越界引用或不在指令边界上的跳转会报错。它只覆盖指定构建的指令与目标布局，不能用于任意 EXE、DLL、独立汇编器或任意编译选项生成的文件。输入不符合约定时，即使产生文本也需要独立复验。

在现代 Windows 开发机上，给[批量脚本](../windows/recover_modules.py)指定 `--portable-llvm`。子进程的 PATH 只包含系统目录。父进程用 LLVM 23 汇编每份输出并同原件比较，只有 COFF 时间戳会被归零。以下命令沿用上节的 `$bin`、`$llvm`、支持文件和已验收的 `$zip`，使用另一套空输出目录。

```powershell
$portable = 'build/windows/bin/lean-object.exe'
$recovered = 'build/portable-check/LeanAsm-Windows-x64-FromObjects.zip'
python -B windows/recover_modules.py --builder $portable --portable-llvm $llvm --native build/native-win --out $recovered --jobs 2
$hash = (Get-FileHash -Algorithm SHA256 $recovered).Hash.ToLowerInvariant()
python -B tools/assembly_only.py restore $recovered --sha256 $hash --clang-dir $bin --module Mathlib.Data.UInt --out build/portable-check/one
python -B tools/preassemble.py $recovered --sha256 $hash --llvm $llvm --cache build/portable-check/cache --jobs 2
python -B tools/assembly_only.py restore $recovered --sha256 $hash --cache build/portable-check/cache --clang-dir $bin --out build/portable-check/Native
python -B windows/assembly_suite.py link --support build/support-win --native build/portable-check/Native --clang-dir $bin --out build/portable-check/Linked --program all
python -B tests/export/portable_recovery_report.py --windows build/portable-check --exe $portable --reference $zip --out build/result-portable.json
```

[本次验收](../tests/export/PORTABLE-WINDOWS.json)中的 `same_sources` 为 12,120。每份汇编源码的 SHA-256 都与第 58 阶段单独用 LLVM 解码的版本相同。ZIP 中记录了不同程序的指纹，因此两个归档的整体摘要不同。静态库及 9 个程序都与原基线完全一致。两轮汇编均在现代 Windows 上运行。Windows 7 x64 只做便携版静态检查，附 `Win7-Test.cmd` 供实机复测。

## Windows 便携汇编器

运行时可只使用 [lean-object.exe](../windows/lean-object.s) 和 [lean-assemble.exe](../windows/lean-assemble.s)，两个程序均由手写 x86-64 汇编构建。对本项目可信的 Lean-Builder 模块，在便携包目录下用 cmd 试一次。

```bat
bin\lean-object.exe examples\Demo.o restored.s
bin\lean-assemble.exe restored.s rebuilt.o
bin\lean-assemble.exe --check restored.s examples\Demo.o
fc /b examples\Demo.o rebuilt.o
```

`--check` 不创建输出，只忽略 COFF 头第 4 到 7 字节的时间戳，偏移从零计。成功返回 0，不能读写、文本不受支持或内容不同都返回 1。写入时始终把时间戳归零，示例的原始时间戳恰好也是零。拖放脚本 [Object-To-Asm.cmd](../windows/Object-To-Asm.cmd) 会自动比对，另一个脚本 [Asm-To-Object.cmd](../windows/Asm-To-Object.cmd) 在程序所在目录新建目标文件。两个程序不会加载或运行输入中的代码。

### 输入约定

- 只处理 `lean-object` 输出的 Intel 语法，以及本项目 Windows 完整驱动 `--recover` 的同格式 `Program.s`。保留制表符、操作数间距和段标记，接受 LF、CRLF 和开头可选的 UTF-8 BOM。通用 `clang -S` 输出、UInt64 小编译器的 `Mix.s` 和任意 MASM/GAS 源码不在此范围内。
- [编码表](../lean4/amd64-forms.inc)描述支持的寄存器、操作数宽度、寻址、前缀和指令形式。[编码器](../lean4/amd64-encode.inc)单独返回待解析的分支或 RIP 表达式。`.nops` 保留填充长度，`{disp32}` 保留近跳转。短跳转越界会报错。`.Lbranch` 名字里的数字不参与计算，真实标签地址来自指令长度。
- [指令与数据解析](../windows/coff-directives.inc)区分声明顺序、物理布局和 `.Lsec` 指明的节头顺序。[名字表](../lean4/asm-strings.inc)按反向字节排序并共享后缀。[布局和重定位](../windows/coff-layout.inc)处理 COMDAT 与关联节、符号表、节校验值、`REL32`、`ADDR64`、`ADDR32NB` 和地址显著性表。代码节不接受 `.byte` 等替代机器指令的指示符。
- 单文件上限为 128 MiB，输出空间取 128 MiB 与“源文件长度两倍加 64 KiB”中的较小值。最多 32,767 个节、262,144 个名称和同样数量的待修正位置。原始节内容合计最多 16 MiB，`.file` 的文件名限 1 到 18 个可打印 ASCII 字符。超限或不符合规范时应保留原文件，使用原工具链复查。
- [回归测试](../windows/check.py)包含 38 个拒绝样例。正例修改了条件跳转和内存偏移，并在标签前插入指令，确认重新编码后的跳转距离随之变化。另以单字节变更检查 `--check` 是否误报一致。

### 全量复验

沿用上节的 `$recovered`、`$hash` 和 `$bin`。`$hash` 应与 [Windows 便携还原结果](../tests/export/PORTABLE-WINDOWS.json)中的 `result.archive_sha256` 一致。`$dir` 选用新目录。[批量运行程序](assemble_portable.py)逐个检查输入，只给每个子进程一份汇编文本，核对新目标文件的完整 SHA-256 后才保存。无旧缓存复用。`--cache-only` 禁止还原时通过 clang 补编遗漏的目标。后续核对反汇编、生成归档索引和链接仍用工具链中的程序。

```powershell
$asm = 'build/windows/bin/lean-assemble.exe'
$dir = 'build/assembled-win'
python -B tools/assemble_portable.py $recovered --sha256 $hash --exe $asm --cache "$dir/cache" --jobs 3
python -B tools/assembly_only.py restore $recovered --sha256 $hash --cache-only --cache "$dir/cache" --clang-dir $bin --module Mathlib.Data.UInt --out "$dir/one"
python -B tools/assembly_only.py restore $recovered --sha256 $hash --cache-only --cache "$dir/cache" --clang-dir $bin --out "$dir/Native"
python -B windows/assembly_suite.py link --support build/support-win --native "$dir/Native" --clang-dir $bin --out "$dir/Linked" --program all
python -B tests/export/portable_assembler_report.py --windows $dir --exe $asm --archive $recovered --out build/assembled-win.json
```

[本次复验结果](../tests/export/ASSEMBLED-WINDOWS.json)包含写回器和还原器各自的摘要、输入包、模块表、库、样例与 9 个程序的摘要。两个纯汇编程序覆盖目标模块的双向转换。整个 Lean 工具链的构建、证明检查及上游运行时仍有其他依赖。

## Linux 便携版还原

[Linux 命令](../linux/lean-object.s)与 Windows 共用[解码器](../lean4/amd64-decode.inc)及[指令遍历](../lean4/recover-x64.inc)。[符号处理](../linux/recover-symbols.inc)将同节标签按地址排序，并根据函数编号重新打开共享常量池。[节输出](../linux/recover-sections.inc)将数据、符号和 RELA 按偏移合并。代码里的 `@PLT`、`@GOTPCREL` 和显式加数在还原时保留。汇编语法针对 LLVM 23，不能保证由其他汇编器生成相同的 ELF 字节。

下面的 `--reference` 指向第 57 阶段的 Linux 恢复归档。[批量脚本](../linux/recover_modules.py)先用 [OBJECT-RESULTS.json](../tests/export/OBJECT-RESULTS.json) 校验它的摘要，再取清单里的逐模块哈希。每个模块的正文都来自 `lean-object` 的标准输出。该过程可在没有 LLVM 的 Linux x86-64 环境运行。

```sh
make -C linux test-linux-object
python3 -B linux/recover_modules.py --native build/native-linux --exe build/lean4/lean-object --reference build/l/LeanAsm-Linux-x64-FromObjects.zip --out build/portable-linux/LeanAsm-Linux-x64-FromObjects.zip --jobs 2
```

在开发机上独立复验时，先把上节的 `$recovered` 指到新的 Linux 归档，重新计算 `$hash`。将 `one`、`cache` 和 `Native` 的目录改到 `build/portable-linux`，依次执行上节的单模块恢复、预组装和全库恢复。按[Linux 运行时链接步骤](ASSEMBLY.md)将 7 个程序全部生成到 `build/portable-linux/Linked`，再运行下方命令。请使用打包时的同一份 Linux 可执行文件，记录中包含其 SHA-256。

```sh
python3 -B tests/export/portable_recovery_report.py --linux build/portable-linux --exe build/lean4/lean-object --reference build/l/LeanAsm-Linux-x64-FromObjects.zip --out build/result-portable-linux.json
```

[实测](../tests/export/PORTABLE-LINUX.json)中，12,120 个模块的汇编 SHA-256 逐个相同，合计 3,039,784,085 字节。每个 ELF 目标文件、静态库和 7 个程序全部与基线一致。

## Linux 便携汇编器

```sh
make -C linux test-linux-assembler
bin/lean-assemble examples/Demo.s roundtrip.o
cmp examples/Demo.o roundtrip.o
bin/lean-assemble --check examples/Demo.s examples/Demo.o
```

第一行在源码树运行，后三行在便携包内运行。输出文件必须不存在。和 Windows 版一样，输入须为 `lean-object` 写出的规范 Intel 汇编，接受 CRLF、可选的 UTF-8 BOM 和省略末尾换行。每个输入最多 128 MiB，节内容工作区为 16 MiB，另有四块各 1 MiB 的常量池空间。`--check` 比较 ELF 的全部字节。修改指令长度时须更新函数的 `.size`，分支位移由实际标签地址计算。

[指示符解析](../linux/elf-directives.inc)可多次打开同一常量池。[符号与修正](../linux/elf-fixups.inc)处理节符号、局部引用、显式加数以及 PLT 和 GOT 引用。[布局](../linux/elf-layout.inc)分别计算段表索引和物理存放顺序，生成符号、RELA、地址显著性与字符串表。[测试](../tests/export/linux_assembler_check.py)会更改跳转、内存位移和指令数量，核对重读的文本，并检查损坏输入、非法命令、拒绝覆盖及比较失败。

完整复验以新目录 `build/assembled-linux` 和上节生成的归档为例。`hash` 从已核对的 [Linux 归档记录](../tests/export/PORTABLE-LINUX.json) 的 `result.archive_sha256` 取得。

```sh
asm=build/lean4/lean-assemble
dir=build/assembled-linux
recovered=build/portable-linux/LeanAsm-Linux-x64-FromObjects.zip
python3 -B tools/assemble_portable.py "$recovered" --sha256 "$hash" --exe "$asm" --cache "$dir/cache" --jobs 1
```

可把整个 `cache` 复制到开发机，再按[全量复验](#全量复验)的两个 `restore` 命令生成 `one` 和 `Native`。指定 Linux 归档和上述目录，保留 `--cache-only`。按[Linux 运行时链接步骤](ASSEMBLY.md)在 `$dir/Linked` 重建所有程序。最后使用同一个汇编器文件进行审计。

```sh
python3 -B tests/export/portable_assembler_report.py --linux "$dir" --exe "$asm" --archive "$recovered" --out build/assembled-linux.json
```

[结果](../tests/export/ASSEMBLED-LINUX.json)包含汇编器摘要、输入归档、全部模块的计数、复验样例、静态库和 7 个可执行文件的摘要。

## 指令对照测试

开发测试可以同时检查 Windows 和 Linux 的真实指令流。在已有 GNU as、MinGW GCC、LLVM 23 导入库和 DLL 的开发环境中运行以下命令。将 `$llvmLib` 设为本地 `libLLVM-23.dll.a` 的路径，并使系统能找到相应的 DLL。[提取器](../tests/export/decoder_sections.py)按已验证的模块表读取归档成员和单独的程序入口。[对照程序](../tests/export/decoder_check.c)只在测试时链接 LLVM。

```powershell
as --64 --defsym LEANASM_COFF=1 lean4/amd64-decode.inc -o build/decoder.o
as --64 --defsym LEANASM_COFF=1 lean4/amd64-encode.inc -o build/encoder.o
gcc -O3 -DTEST_ENCODER tests/export/decoder_check.c build/decoder.o build/encoder.o $llvmLib -o build/decoder-check.exe
python -B tests/export/decoder_sections.py build/native-win build/windows-code.bin
python -B tests/export/decoder_sections.py build/native-linux build/linux-code.bin
build/decoder-check.exe build/windows-code.bin x86_64-w64-windows-gnu
build/decoder-check.exe build/linux-code.bin x86_64-unknown-linux-musl
```

| 目标 | 非空代码节 | 指令 | 不同编码 | 规范为 nop 的不同编码 | 已拒绝的截断输入 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows | 625,062 | 83,353,896 | 461,072 | 13 | 2,663,211 |
| Linux | 625,062 | 84,051,520 | 459,274 | 13 | 2,641,146 |

两边分别去重。每条指令都核对长度和 Intel 文本。启用 `TEST_ENCODER` 后还会对全部 167,405,416 条指令逐条重新编码，要求与原机器码完全一致。多字节填充用 `nop` 加长度表示，写出源码时生成 `.nops 长度`。每种编码还会把可读长度从零逐步增加到原长度减一，所有不完整输入均应失败。指令流的对照本身不检验 ELF 或 COFF 的符号重建。

## 内核、运行时与求解器的指令

[逐条回编函数](../lean4/amd64-render.inc)接收机器码，输出一行 Intel 指令。它会调用同一套手写编码器核对长度和每个字节。无法精确表达时返回失败，调用方不能把指令悄悄换成数据。开发测试可以单独运行，不需要下载 Lean 或 LLVM。

```powershell
as --64 --defsym LEANASM_COFF=1 lean4/amd64-decode.inc -o build/decoder.o
as --64 --defsym LEANASM_COFF=1 lean4/amd64-encode.inc -o build/encoder.o
as --64 --defsym LEANASM_COFF=1 lean4/amd64-render.inc -o build/render.o
gcc -Wall -Wextra -Werror -O3 tests/export/render_check.c build/decoder.o build/encoder.o build/render.o -o build/render-check.exe
build/render-check.exe
```

例如 `48 8B 80 00 00 00 00` 解码为 `mov rax, qword ptr [rax]`。去掉四个零字节后，普通汇编器也能表示相同的寻址方式。如果这里是供链接器填写的 COFF `SECREL` 字段，删掉四个字节就会破坏重定位。回编时使用 `{disp32} mov rax, qword ptr [rax]` 保留它。类似地，`rex64 jmp r12` 保留间接跳转的 REX.W 位。Linux 动态 TLS 的 `data16 lea` 与 `data16 data16 rex64 call` 保留链接器预期的指令长度。这里的数字跳转操作数表示相对于下一条指令的字节距离。

要对照发布时的三个归档，把 `$assembly` 设为含 `Windows/Runtime`、`Windows/Solver` 和 `Linux/Runtime` 的目录。[提取器](../tests/export/runtime_sections.py)检查归档的 SHA-256，按单元读取非空可执行节。Linux 归档中的三个重复入口和单独的 Everything 示例不计入编译单元。

```powershell
python -B tests/export/runtime_sections.py $assembly build/runtime-code
gcc -O3 -DTEST_ENCODER -DTEST_RENDER tests/export/decoder_check.c build/decoder.o build/encoder.o build/render.o $llvmLib -o build/runtime-check.exe
build/runtime-check.exe build/runtime-code/lean.bin x86_64-w64-windows-gnu
build/runtime-check.exe build/runtime-code/solver.bin x86_64-w64-windows-gnu
build/runtime-check.exe build/runtime-code/elf.bin x86_64-unknown-linux-musl
```

| 归档 | 单元 | 非空代码节 | 代码字节 | 逐条回编 | 拒绝截断输入 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows Lean C++ | 77 | 3,687 | 818,174 | 221,106 | 116,132 |
| Windows CaDiCaL | 92 | 2,642 | 1,156,272 | 293,149 | 207,523 |
| Linux Lean、CaDiCaL、Platform.c | 170 | 4,511 | 1,877,683 | 484,505 | 276,185 |

两个平台的 CaDiCaL 各有 3 个单元没有非空代码节。三个归档共核对 998,760 条指令，包括前缀和对齐填充。还用同一个 `runtime-check.exe` 复测了上面两批 Lean 指令流。这项测试只比较指令，整份目标文件还要核对节表、符号、重定位和异常处理数据。

### Elan 和向量指令

要复测 Elan 的指令，给 `runtime_sections.py` 增加 `--elan` 并使用新的输出目录。它还会读取 `Windows/Elan/Sources/Elan-Windows-x64-Inspect.zip`。对 `elan.bin` 运行相同的 `runtime-check.exe`，目标为 `x86_64-w64-windows-gnu`。这批文件有 2,449 个非空代码节、6,584,302 个代码字节、1,589,777 条指令，拒绝了 1,035,275 个截断输入。测试只解码和写回字节，不执行被检查的向量指令。

[扩展表](../lean4/amd64-extended.inc)同时为[解码器](../lean4/amd64-decode-ext.inc)和[编码器](../lean4/amd64-encode-ext.inc)提供操作码、寄存器位置、内存宽度和立即数约束，包含两字节和三字节 VEX 编码。相同文本可能对应不同编码，只有重新编码后还原原字节的指令才能导出。`rep` 的显式字符串操作数和制表符需要保留。

### Windows 链接依赖的指令和数据

第 88 阶段逐个检查了[固定清单](../windows/lean-rebuild.json)中的 32 个启动对象和库。14,001 个成员中有 3,041 个含代码、589 个只含数据、10,371 个是短导入记录。含代码的成员有 8,700 个非空代码节，共 9,311,852 字节。这一数目包含嵌在代码节里的常量。全部 3,041 份 `.s` 在 Windows 重新写出后与原目标文件逐字节相同，包括时间戳。九个程序实际引用其中 1,142 个含代码的成员。其余成员也参加了回编。

在项目根目录复验时将以下路径换成自己的物理副本。导出目录必须是新目录，`Toolchain` 指带有 `lib` 目录的配套工具链。开发脚本要用 Python，便携程序本身只用手写汇编。

```powershell
python -B windows/build.py --out build/win
python -B windows/lean_inputs.py E:/Toolchain build/win/bin/lean-object.exe build/win/bin/lean-assemble.exe E:/Export/Code
python -B tests/export/lean_inputs_check.py --sources E:/Export/Code
```

[导出器](../windows/lean_inputs.py)校验输入文件摘要，按归档顺序生成 `uNNNNN.s`、`CODE.tsv` 和 `CODE.json`。编号包含未导出的数据成员，因此存在空号。[结果记录](../tests/export/LINK-CODE.json)中 `instruction_rows` 是 2,299,517 行可回编的指令文本，包含对齐和单列的前缀。它不能直接用作 CPU 执行的指令数。`typed_rows` 是附加的 600 行内嵌数据。`--image` 不接受以 `.hex` 代写未识别指令的做法。

- [x87 表](../lean4/amd64-x87.inc)、[隐含操作数](../lean4/amd64-literals.inc)和[扩展表](../lean4/amd64-extended.inc)覆盖了这批输入中的 x87、MMX、SSE、BMI、XOP 和 VEX 指令。`addr32`、`ds`、`data16` 和 `{disp8}` 保留部分等价编码的前缀和位移宽度。
- [EVEX 表](../lean4/amd64-evex.inc)按位宽、掩码类型和内存操作数约束选择编码。`{evex}` 明确指定 EVEX。部分 `vmovq` 内存操作用 `{load}` 或 `{store}` 选择另一个可用操作码。`{k1}` 至 `{k7}` 和 `{z}` 写在目标操作数后。按 [Intel SDM 第 2 卷第 2 章](https://cdrdv2-public.intel.com/843847/253666-sdm-vol-2a-dec-24.pdf#page=71)，这批形式按实际内存元组宽度缩放有符号八位位移。偏移不能整除或商超出范围时使用四字节位移。内嵌广播、舍入和 SAE 不在此表支持范围内。
- [专用常量表](../lean4/image-inline.inc)只记录 14 个指定成员的长度、完整文件 SHA-256 和数据区间。7 个文件含说明文字，3 个含跳转表，4 个含浮点数。`.asciz` 表示以零结束的字符串，`.long` 表示表项，`.8byte` 和 `.tfloat` 逐位表示 64 位和 80 位常量，`.word` 表示两字节填充。这里的 `.tfloat` 直接写十六进制位型。14 个文件合计 2,913 字节此类数据。回编会同时核对区间、类型和完整文件摘要，因此这些文件不能改动。它们与原有可编辑的 MinGW `.quad` 规则分开。
- 两个平台的 `examples/Vector.obj` 和 `examples/Vector.s` 使用同一组 16 行样例。只检查编码及文件，绝不执行样例。使用 `lean-assemble --check examples/Vector.s examples/Vector.obj` 可在不支持 AVX-512 的处理器上复核。生成的文本适用于本项目汇编器，不能直接假设 GAS 接受所有标记。

## 整份运行时目标文件的回编

便携版有两种输出。普通模式为 Lean 导出的模块重建符号指令、局部标签和重定位。`--image` 模式针对本项目运行时使用的 x64 COFF 与 ELF 可重定位文件。它按文件偏移输出指令，原样保留节布局、符号、重定位、异常处理数据及 COFF 时间戳。两个平台均可处理这两种文件。输出格式仍与原目标文件相同。

```powershell
# 在 Windows 便携版目录运行。Linux 可用相同参数并省略 .exe。
bin/lean-object.exe --image examples/Demo.o ImageDemo.s
bin/lean-assemble.exe --check ImageDemo.s examples/Demo.o
bin/lean-assemble.exe ImageDemo.s ImageDemo.o
```

Windows 也可把文件拖到 [Object-Image.cmd](../windows/Object-Image.cmd)。`MATCH: identical object image.` 表示每个字节均已核对。把导出的文本中 `je` 改成 `jne`，另存后再组装。Windows 示例的文件偏移 `0xdf` 从 `74` 变成 `75`，Linux 示例的对应位置是 `0x43`。比较改后的文件时应看到 `MISMATCH`。程序拒绝覆盖旧文件。

### 读懂 .image64 文本

```text
000000dc	.code 00000004	# .text$x
000000dc	test	rcx, rcx
000000df	je	17
000000e1	mov	rax, qword ptr [rip]	# fixup 000000e4 REL32 item
```

- 开头的 `.image64 COFF` 或 `.image64 ELF` 选择容器格式。列间为制表符。第一列是八位小写十六进制文件偏移。`.code` 后为节编号，`.endcode` 结束一节。除整文件锁定的 14 份混合数据样本外，指令可在原长度内等长替换。下一行的偏移必须精确对应。
- 跳转位移按下一条指令计算。示例里的 `17` 是十进制字节数。`fixup` 注释给出重定位字段的文件偏移、类型及目标名称。修改注释不会改变实际重定位表。
- `.hex` 每行保存至多 32 个非代码字节，涵盖目标文件头、节表、数据、字符串、符号和重定位等。`.end` 的偏移就是完整文件大小。禁止在指令区使用 `.hex`，禁止把可执行节伪装成数据行。汇编器完成后再次解析真实节表，逐节比对所有代码区间。遇到无法逐字节回编的机器指令时，导出会失败。
- MinGW 某些 x87 函数在首个代码节里把浮点常量放在函数前。只有第一个节无重定位，符号表在文件记录后给出从零连续排列的 8 字节标签、外部函数入口和对应的首条 RIP 相对 `fld` 时，才将至多 64 字节的前缀输出为 `.quad 0x` 加 16 位十六进制数。汇编器只允许这些行出现在对应节的开头，并在写回后对照符号表和第一条指令重新检查长度。[测试](../tests/export/image_check.py)涵盖常量编辑、错误宽度和用指令替换常量的反例。
- 这是本项目专用的定长文本格式。使用 [lean-assemble](../lean4/image-build.inc) 组装，输入上限为 128 MiB 文本。目标文件上限为 16 MiB，最多 32,767 个节。只处理可信的固定构建。支持的节及重定位布局见[解析器](../lean4/image-layout.inc)。这套检查不能保证用户修改后的代码运行安全或符合原有的异常展开、类型与调用约定。

[小型回归](../tests/export/image_check.py)使用仓库自带的两个示例，核对标准输出、中文路径、BOM、CRLF、拒绝覆盖、单字节修改、明确支持的 UD2、非法区间和损坏的对象。它会在写回之前移走原始文件，以验证文本足以重建全部内容。

### 从静态库和入口文件导出

先按[从汇编恢复运行时](ASSEMBLY.md)准备对应平台的 `Support`。`$bin` 指向便携包内的 bin 目录。以下命令以 Windows 工具处理 Windows 输入，将 `--target` 换成 `linux` 并指定对应的 `Support` 即可处理 Linux 文件。

```powershell
python -B tools/runtime_images.py --target windows --support "$res/Support" `
    --reader "$bin/lean-object.exe" --assembler "$bin/lean-assemble.exe" --out "$res/Images"
```

[导出工具](runtime_images.py)核对[固定输入的 SHA-256](image-inputs.json)，依次处理三个库的成员和独立入口。Python 读取归档、调度与比较结果。指令解码、回编、节布局检查和目标文件写入都由 x64 汇编程序完成。`UNITS.tsv` 将源文件名对应到可回编的文本，例如两个平台的 `lean/kernel/type_checker.cpp` 都对应 `Core/u015.s`。`Metadata` 保留构建说明与许可证。导出目录不包含原始目标文件和旧的静态库索引。

| [整文件验收](../tests/export/IMAGE-RESULTS.json) | 目标文件 | 非空代码节 | 指令 | 代码重定位 | 目标字节 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows COFF | 174 | 6,446 | 537,715 | 54,565 | 7,196,817 |
| Linux ELF | 172 | 4,529 | 486,107 | 49,153 | 5,895,944 |

每个平台都含核心库 41 个、运行时库 34 个、CaDiCaL 92 个成员。另有 Windows 7 个、Linux 5 个单独输入。相对前面的 339 个编译单元，新增了 Windows 的 Everything、ReplayModules、Solver、replay_budget 和 utf8，以及 Linux 的 Everything 和 dso-handle。总共 8 个文件没有非空代码节。Windows 本机与 Alpine x86-64 虚拟机分别验证了 346 份文本和目标文件，结果逐字节相同。指令数已含前一阶段的 998,760 条。

[Elan 的定长文本](../windows/ELAN-ASSEMBLY.md#从-coff-定长汇编重新组装)另有 609 个 COFF 文件、114,311 处代码重定位。GNU 汇编器可能按生成顺序写入重定位。读取器只在临时空间对乱序表排序以匹配指令，文件内记录顺序保持原样。重叠字段依然报错。Windows 和 Linux 已独立验证这 609 个文件和上表 346 个文件，共 955 个文件。两端生成的同一目标文件的文本和回编结果分别逐字节相同。用 Linux 工具组装 Windows 的这些输入，输出仍是 Windows COFF。

## 验收范围

| 已复核项目 | Windows AMD64 COFF | Linux x86-64 ELF |
| --- | ---: | ---: |
| SDK、依赖及 Mathlib 目标文件 | 12,120 | 12,120 |
| 函数节 | 625,062 | 625,062 |
| 指令 | 83,353,896 | 84,051,520 |
| 全部重定位 | 16,308,189 | 15,058,036 |
| 静态库成员与单独入口 | 12,115 + 5 | 12,115 + 5 |
| 重新链接后与参考文件相同的程序 | 9 | 7 |

- [通用解码](x86_recovery.py)调用 LLVM 的 C 接口，生成直接调用、局部跳转和相对 RIP 寻址表达式。需要较长编码的分支显式保留 `{disp32}`。无法识别指令或目标落在指令内部时停止。代码节不以字节数组代替指令。
- [Windows](../windows/recover_coff.py)按符号表恢复节创建顺序、COMDAT 选择规则和地址意义表。保留异常展开数据，用 `.rva`、`.quad` 等指令恢复指针及重定位。
- [Linux](../linux/recover_elf.py)区分节符号与函数名，恢复 PC 相对、PLT 及 GOT 引用。按函数顺序重新打开合并的常量池。
- 本轮覆盖所选版本和编译选项产生的模块。任意目标文件、已剥离符号的文件、EXE、DLL、共享库及运行时 C++ 对象不在此范围。运行时和求解器仍用[独立汇编包](ASSEMBLY.md)参与链接。验证结果不代表整个上游已手写成汇编。
- 机器指令不能还原源注释、优化前的表达式或已被擦除的证明。复核证明应保留相匹配的 `.lean` 和 `.olean` 数据。
