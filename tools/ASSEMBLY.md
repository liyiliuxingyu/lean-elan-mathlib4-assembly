# 仅从汇编重建 Lean、Lake 与 Mathlib 程序

从已经导出的 `.s` 开始，构建机不再需要用 Lean、C 或 C++ 编译这些项目单元。链接时仍使用工具链和平台库。这里记录的是编译器生成的汇编和少量手写入口。[便携版手写编译器](../lean4/UINT64-COMPILER.md)有独立的测试范围。

若已有 `Native`，也可用[从目标文件恢复的汇编包](RECOVERY.md)。它与这里的模块 ZIP 使用同一格式。下文的运行时、重建和链接步骤适用于两种来源。

使用 `lean-object` 还原的 `PortableRecovery` 归档时，可以直接用[手写汇编建库程序](PACK.md)，省去下文 LLVM 预组装和生成归档索引两步。运行时、求解器和最终链接步骤保持不变。

每个平台有两份 ZIP。除了汇编，只保留清单、校验值及许可等文本，不装入已有的目标文件或二进制库。[验收记录](../tests/export/ASSEMBLY-RESULTS.json)列出四个 ZIP、两个静态库、十个驱动目标和十六个程序的摘要。大文件放在本地交付目录，Git 里保存生成步骤和测试结果。

| 输入 | Windows x64 | Linux x86-64 |
| --- | ---: | ---: |
| Lean SDK / 依赖 / Mathlib | 2,890 / 427 / 8,803 | 2,890 / 427 / 8,803 |
| 静态库成员 / 单独驱动 | 12,115 / 5 | 12,115 / 5 |
| 另附运行时、求解器、入口与示例 | 174 | 172 |
| 字节一致的可执行文件 | 9 | 7 |

`Lean` 代码里的证明通常会在生成 C 之前被擦除。要核查证明，请保留相应版本的 `.olean` 等文件，并使用[内核复核](../windows/README.md)。相同的可执行文件摘要只反映编译与链接结果。

## 从一个模块开始

本文用 PowerShell，从仓库根目录执行。实测环境为 Windows x64、Python 3.11 以上、MSYS2 CLANG64 的 Clang/LLVM 23.1.7。Linux 目标在 Windows 交叉构建。先把路径指向自己的副本，输出用新目录。每条命令成功后再继续。只组装可信来源的输入，先从独立的可信记录核对 ZIP 的 SHA-256。

```powershell
$llvm = '../copy/clang64/bin'
$art = '../example'
$d = '../from-assembly'
$target = 'Windows'  # 或 Linux
$src = "$art/$target/LeanAsm-$target-x64-Assembly.zip"
$rt = "$art/$target/Runtime-Assembly.zip"
$res = "$d/$target"
$ref = (Get-Content -Raw tests/export/ASSEMBLY-RESULTS.json | ConvertFrom-Json).results.$target
$hash = $ref.source_archive.sha256
$rtHash = $ref.runtime_archive.sha256

python -B tools/assembly_only.py check $src --sha256 $hash
python -B tools/assembly_only.py restore $src --sha256 $hash --module Mathlib.Data.UInt `
    --out "$res/UInt" --clang-dir $llvm
```

在 `UInt` 中依次读 `code.s`、`code.o` 和 `code.disasm.txt`。前者是可直接汇编的源文件，最后一份由 `llvm-objdump -dr` 生成，列出指令和重定位。反汇编通常无法还原原有的宏、指令别名、标签、注释和段指令。[多格式包](README.md)还提供 `.lean` 和 `.c`。

## 重建静态库

对每个平台分别执行上面的变量设置和以下命令。两个目标的对象与缓存分开存放。脚本逐个验证目标文件。AMD64 COFF 比较前将时间戳归零，ELF64 原样比较。最后重建归档索引并检查成员、顺序和完整库的摘要。

```powershell
# 选做。使用同一份可信的 LLVM DLL 在进程内批量汇编，预填充缓存。
python -B tools/preassemble.py $src --sha256 $hash --llvm "$llvm/libLLVM-23.dll" `
    --cache "$res/cache" --jobs 2

# 没有预填充的部分使用 clang -cc1as。中途停止可复用已核对的缓存。
python -B tools/assembly_only.py restore $src --sha256 $hash --clang-dir $llvm `
    --cache "$res/cache" --out "$res/Native" --jobs 2
```

使用定长文本包时，可用[纯汇编建库器](PACK.md#从运行时汇编直接建库)直接生成 `Support`，跳过下面对应平台的运行时组装步骤。它同时支持两个目标格式。继续使用相应的链接命令，模块库放在 `Native`。

## Windows x64

用 `$target = 'Windows'` 对应的变量和输出。运行时归档含 77 个 Lean 运行时单元、92 个求解器单元及 5 个额外入口或辅助文件。链接时仍需要 CLANG64 的链接器、启动文件与配套库。

```powershell
python -B windows/assembly_suite.py assemble $rt --sha256 $rtHash --clang-dir $llvm `
    --out "$res/Support" --jobs 2
python -B windows/assembly_suite.py link --native "$res/Native" --support "$res/Support" `
    --clang-dir $llvm --out "$res/Linked" --program all
```

`lean`、`LakeMain`、`LeanChecker`、`LeanExport`、`LeanIR`、`Leanc`、`Everything`、`ReplayModules` 和 `Solver` 的 EXE 均与参考文件逐字节一致。本机测试覆盖 19 个命令、264 个输入、输出 Intel 汇编、SAT 求解和有效及无效证明。只要更换了工具链或初次导出的源码，就应重新生成参考结果。需要携带缓存、动态库和自测的运行目录时，见[完整包](../windows/COMPLETE.md)。

## Linux x86-64

切换到 `$target = 'Linux'` 对应的变量和输出，准备[固定的 Alpine 输入](../linux/FULL.md#从汇编归档恢复)。缓存已有 18 个 APK 和 CaDiCaL 源码时可移除 `--fetch`。

```powershell
python -B linux/runtime_inputs.py --cache ../copy/downloads --out "$res/inputs" --fetch
python -B linux/runtime_bundle.py --restore $rt --sha256 $rtHash --clang-dir $llvm --out "$res/Support"
python -B linux/runtime_link.py --program all --inputs "$res/inputs" --native "$res/Native" `
    --runtime "$res/Support" --example-zip $rt --clang-dir $llvm --out "$res/Linked"
```

七个 ELF 程序均与通过 Alpine 虚拟机测试的版本相同。Linux 包另需 musl 等动态库。运行时的纯汇编包省去了 SDK 头文件，要分发带开发头的目录可按[完整包步骤](../linux/FULL.md#从还原的汇编生成完整包)使用 `--reference-zip` 从 `Runtime.zip` 另取开发头和自测文本。

## 生成这些输入

先按[模块导出](README.md)、[Windows 运行时](../windows/RUNTIME.md)及[Linux 运行时](../linux/FULL.md)生成对应平台的带多种格式的归档和已核验的链接结果。`$full` 指向对应平台的输入目录，`$src` 和 `$rt` 是尚不存在的输出文件。Windows 的 `--build` 指向九个已通过对照测试的链接目录的共同父目录。

```powershell
$full = "../full/$target"
python -B tools/assembly_only.py pack --native "$full/Native" --sdk "$full/LeanSDK-$target-x64.zip" `
    --packages "$full/Packages-$target-x64.zip" --mathlib "$full/Mathlib-$target-x64.zip" --out $src

# Windows 运行时
python -B windows/assembly_suite.py pack --runtime "$full/runtime" --solver "$full/solver" `
    --native "$full/Native" --build "$full/build" --out $rt
# Linux 运行时（在切换到 Linux 变量后单独执行）
python -B linux/runtime_bundle.py --pack-sources "$full/Runtime.zip" --out $rt
```

运行 `python -B tests/export/assembly_sources.py` 检查输入范围、归档、输入范围和缓存等约束。
