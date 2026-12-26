# 从目标文件恢复可重新组装的汇编

同一个 Lean 模块可以用两条路线生成 Intel 汇编。保留了 C 时，直接让 Clang 输出 `.s` 即可。若手里只有本项目导出的 `.o`，可以读取指令、符号和重定位，重新构造一份 `.s`。两份文本的局部标签、对齐指令和注释可能不同。这里要求重新组装的目标文件匹配输入，再检查静态库和链接结果。

```text
.lean → Lean 4 → .c → Clang -S → .s → 汇编器 → .o → 链接器 → EXE / ELF
                        └─ Clang -c ──────────→ .o
                                               ├─ llvm-objdump -dr → 阅读清单
                                               └─ recover_object.py → 新 .s → 新 .o → 逐字节检查
```

Lean 4 的编译器大量使用 Lean 自身编写，上游内核和运行时还包含 C++。C 是本实验采用的代码生成后端。目标文件里已经有机器指令和待链接的数据，C 编译器不需要再把 `.o` 当作 C 源码读取。早期的[手写 UInt64 生成器](../lean4/UINT64-COMPILER.md)可以绕开 C 和外部汇编器，直接编码它支持的指令。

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

## 指令对照测试

开发测试可以同时检查 Windows 和 Linux 的真实指令流。在已有 GNU as、MinGW GCC、LLVM 23 导入库和 DLL 的开发环境中运行以下命令。将 `$llvmLib` 设为本地 `libLLVM-23.dll.a` 的路径，并使系统能找到相应的 DLL。[提取器](../tests/export/decoder_sections.py)按已验证的模块表读取归档成员和单独的程序入口。[对照程序](../tests/export/decoder_check.c)只在测试时链接 LLVM。

```powershell
as --64 --defsym LEANASM_COFF=1 lean4/amd64-decode.inc -o build/decoder.o
gcc -O3 tests/export/decoder_check.c build/decoder.o $llvmLib -o build/decoder-check.exe
python -B tests/export/decoder_sections.py build/native-win build/windows-code.bin
python -B tests/export/decoder_sections.py build/native-linux build/linux-code.bin
build/decoder-check.exe build/windows-code.bin x86_64-w64-windows-gnu
build/decoder-check.exe build/linux-code.bin x86_64-unknown-linux-musl
```

| 目标 | 非空代码节 | 指令 | 不同编码 | 规范为 nop 的不同编码 | 已拒绝的截断输入 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows | 625,062 | 83,353,896 | 461,072 | 13 | 2,663,211 |
| Linux | 625,062 | 84,051,520 | 459,274 | 13 | 2,641,146 |

两边分别去重。每条指令都核对长度和 Intel 文本。多字节填充用 `nop` 加长度表示，写出源码时生成 `.nops 长度`。每种编码还会把可读长度从零逐步增加到原长度减一，所有不完整输入均应失败。指令流的对照本身不检验 ELF 或 COFF 的符号重建。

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
