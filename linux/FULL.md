# 在 Linux 运行从汇编链接的 Lean 和 Mathlib

[便携版](README.md)是手写汇编工具集。本包运行上游 Lean 4.39.0-nightly-2026-12-19、Lake、leanchecker、leanexport、leanir、leanc 和完整导入 Mathlib 的原生示例。七个程序都用 Linux ELF64 目标文件链接。构建输入、程序摘要和导入范围见[初版结果](../tests/export/LINUX-RESULTS.json)和[重建版结果](../tests/export/LINUX-REBUILT.json)。

如果只链接程序，可以使用[两份仅含汇编和元数据的包](../tools/ASSEMBLY.md#linux-x86-64)。生成完整离线包还要准备模块数据、SDK 头文件和自测用的 C 文本。

## 使用和自测

在 Alpine 3.22 x86-64 环境准备 musl、libgcc、libstdc++、libuv 和 libcrypto3。包内没有这些动态库，加载器是 `/lib/ld-musl-x86_64.so.1`。仅安装 glibc 的系统可在 Alpine 虚拟机中使用。先核对可信来源的 SHA-256，再以普通用户运行。

```sh
tar -xzf LeanAsm-Linux-4.39-x64.tar.gz
cd LeanAsm-Linux-4.39
sh Test-All.sh --verify
bin/lean --version
bin/lean --run examples/Solver.lean
bin/everything 65 98 255
```

[自测](Test-All.sh)核对文件摘要、编译与运行、错误证明、四次增量 SAT 求解，以及导出证明后的内核复核。它还比较解释执行、原生程序与参考算法的 264 个输入及错误参数，核对 `import Mathlib` 生成的 C。如果有 GCC、musl 开发头和 binutils，还会生成 Intel 汇编并检查重新汇编的目标和直接编译的目标。两条 GCC 命令都用 `-masm=intel`，避免不同语法引起局部符号编号和重定位表的差异。

[随包说明](Full-Guide.txt)给出了生成 `Probe.c`、`Probe.s`、`Probe.o` 和反汇编的方法。`leanc` 要指定 `LEAN_CC=gcc`。包内保留运行和编译所需的模块数据，未包含供任意 Lake 项目本机链接的全部库、外部依赖下载环境或 C 工具链。自测可离线执行。只导入和运行可信的模块及程序。

## 从汇编归档恢复

以下命令在仓库根目录运行，使用 Python 3.11 以上版本和同一套 LLVM 的 clang、clang++、llvm-ar、llvm-objdump、llvm-readelf、ld.lld。实测在 Windows x64 上用 MSYS2 CLANG64 23.1.7 交叉构建，在独立 Linux 虚拟机中测试。所有输入都使用副本，路径按实际位置更换。以下使用 PowerShell。

- `../example/Linux` 放置 `LeanSDK-Linux-x64.zip`、`Packages-Linux-x64.zip`、`Mathlib-Linux-x64.zip` 和 `Runtime.zip`。三组 Lean 模块分别有 2,890、427、8,803 个。生成和核查方法见[导出与静态库](../tools/README.md#静态库)。
- `../copy/offline` 是同版本[离线编译器目录](../windows/COMPLETE.md)的副本，含 `OFFLINE.json` 和 `lib/lean`。这里只读取 12,120 个模块的缓存和 IR。不会运行或打包 Windows 的 EXE 和 DLL。
- `../copy/downloads` 放置[版本清单](alpine-packages.tsv)里的 18 个 APK 和 [CaDiCaL 源码包](../tools/cadical_source.py)。只有 `--fetch` 允许下载缺失的文件。已有缓存时去掉该参数。脚本检查每个输入的 SHA-256 和 2,440 个解包文件组成的清单，不安装系统包。
- `../linux-out` 是新目录。各条命令成功后再运行下一条。需要重新链接时使用新的 `--out`，避免混用旧程序。

```powershell
$llvm = '../copy/llvm/bin'
$archives = '../example/Linux'
$d = '../linux-out'
python -B linux/runtime_inputs.py --cache ../copy/downloads --out "$d/inputs" --fetch

python -B tools/native_archive.py --platform linux --clang-dir $llvm `
    --sdk "$archives/LeanSDK-Linux-x64.zip" --packages "$archives/Packages-Linux-x64.zip" `
    --mathlib "$archives/Mathlib-Linux-x64.zip" --out "$d/Native"
python -B linux/runtime_bundle.py --restore "$archives/Runtime.zip" --out "$d/runtime" --clang-dir $llvm

$link = @('--inputs', "$d/inputs", '--native', "$d/Native", '--clang-dir', $llvm)
python -B linux/runtime_link.py @link --program all --runtime "$d/runtime" `
    --example-zip "$archives/Runtime.zip" --out "$d/programs"

python -B linux/package_full.py --inputs "$d/inputs" --native "$d/Native" `
    --modules ../copy/offline --runtime "$d/runtime" --programs "$d/programs" `
    --out "$d/LeanAsm-Linux-4.39" --archive "$d/LeanAsm-Linux-4.39-x64.tar.gz"
python -B linux/package_full.py --verify "$d/LeanAsm-Linux-4.39-x64.tar.gz"
```

`Native` 由 12,115 个模块目标组成的静态库和五个入口目标构成。模块为 x86-64 Linux 生成，运行时和链接器选用 musl。`Init.System.Platform` 的目标以 Linux 平台宏单独重建，先于静态库解析。`Runtime.zip` 恢复时只用汇编生成机器码，逐一比较 170 个单元、三个库、三个入口或平台目标、示例和 [ABI 辅助符号](dso-handle.s)。`--program all` 同时链接七个程序。只需 Lean 可用 `--program lean` 并去掉 `--example-zip`。

每个程序的 `LINK.json` 记录动态库、实际参与链接的模块数和入口。`LINKED.tsv` 标出哪些模块在导入图内。例如完整示例需要 11,542 个模块，链接器实际取出 11,937 个。运行时仍依赖系统启动文件和动态库。不能据此推断任意目标或其他 C 库的 ABI 都兼容。

## 从还原的汇编生成完整包

本次分两步交叉核验。先按[从源码重编](../windows/BOOTSTRAP.md#批量编译和-linux-目标)复现 SDK、依赖和 Mathlib 三个 ZIP，三份与参考输入逐字节一致。再从[现有 ELF 目标文件](../tools/RECOVERY.md)恢复出汇编，以此替代[纯汇编重建流程](../tools/ASSEMBLY.md#linux-x86-64)中的模块包，使用对应的 SHA-256。静态库、五个独立入口和七个可执行程序均与基准相同。

使用该流程产生的 `$res/inputs`、`Native`、`Support` 和 `Linked`，以及 Windows 上重建的 `Lean-4.39` 工作副本。`--reference-zip` 读取完整 `Runtime.zip` 的运行时清单和示例链接记录，只从中取四个 SDK 头文件与自测用的 `Everything.c`。检查头文件和 C 文件的 SHA-256 后再写入，`version.h` 的目标平台更新为 Linux。它不会从参考包复制目标文件或链接程序。

```powershell
$kit = "$res/LeanAsm-Linux-4.39"
$archive = "$res/LeanAsm-Linux-4.39-x64.tar.gz"
python -B linux/package_full.py --inputs "$res/inputs" --native "$res/Native" `
    --modules ../copy/rebuilt/Lean-4.39 --runtime "$res/Support" --programs "$res/Linked" `
    --reference-zip "$archives/Runtime.zip" --out $kit --archive $archive
python -B tests/export/linux_runtime.py
```

在断网的 Alpine 3.22 x86-64 虚拟机中运行 `sh Test-All.sh --verify`。本次用 QEMU 串口保存完整输出，包含虚拟机脚本在自测成功后打印的 `LINUX-LEAN-PASS` 和 `ASSEMBLY-TEST-RC=0`。[复核脚本](../tests/export/linux_rebuild_report.py)读取这一格式的日志，同时重新遍历压缩包、比对离线目录清单、链接记录与七个程序的摘要。

```powershell
python -B tests/export/linux_rebuild_report.py --archive $archive --folder $kit `
    --log "$res/QEMU.log" --out "$res/result.json"
```

## 从上游源码生成 Runtime.zip

沿用上面的输入、`Native` 和 `$link`，改用新的输出目录。`../copy/lean4` 是上游提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a` 的源码副本，`../copy/tc` 含同版本的 C 头文件，`../copy/Everything.c` 来自用对应的离线 Lean 编译 [Everything.lean](../tests/export/Everything.lean)。脚本验证它的摘要。

```powershell
python -B linux/runtime_export.py --inputs "$d/inputs" --source ../copy/lean4 `
    --toolchain ../copy/tc --sdk "$archives/LeanSDK-Linux-x64.zip" --clang-dir $llvm `
    --out "$d/from-source" --jobs 2
python -B linux/runtime_link.py @link --program all --runtime "$d/from-source" `
    --driver-c ../copy/Everything.c --toolchain ../copy/tc --out "$d/first"
python -B linux/runtime_bundle.py --runtime "$d/from-source" --inputs "$d/inputs" `
    --source "../copy/downloads/cadical-c60730422e758ef1cebe7aeddf2dda31c996bf04.tar.gz" --sdk "$archives/LeanSDK-Linux-x64.zip" `
    --example "$d/first/everything" --out "$d/Runtime.zip"
python -B linux/runtime_bundle.py --verify "$d/Runtime.zip"
python -B tests/export/linux_runtime.py
```

每个单元分别执行 `C/C++ → .s → .o` 和 `C/C++ → .o`，然后用 `llvm-objdump -dr` 保留带重定位的反汇编。77 个 Lean 单元包括 41 个内核与工具单元、34 个运行时单元和两个命令行入口。另有 92 个求解器单元和一个平台单元。CaDiCaL 的文件操作使用无 `closefrom` 的分支，版本横幅使用固定日期字段。机器码由编译器生成，Lean 的证明体仍需从模块缓存读取并交给内核。
