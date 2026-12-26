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
