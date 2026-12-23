# 读取 Lean、C、汇编与目标文件

这里有两条可复验的路径。项目自己的 [UInt64 编译器](../lean4/UINT64-COMPILER.md)用手写汇编直接写出 `.s` 或 `.o`，还能读回自己的目标格式。本目录使用工作区内的官方 Lean 工具链、Clang 和 LLVM，适合查看完整 Lean 模块经过编译后的指令。

已有两份纯汇编包时，按[从汇编重建](ASSEMBLY.md)恢复单个模块或全部静态库、驱动和运行时。可对照 Windows 及 Linux 的[程序摘要](../tests/export/ASSEMBLY-RESULTS.json)。

| 文件 | 如何得到 | 适合做什么 |
| --- | --- | --- |
| `Foo.lean` | 输入树中的源码 | 阅读定义和证明 |
| `Foo.c` | 由 Lean 生成，Mathlib 使用构建副本中已有的 C | 查看运行时调用、装箱和初始化 |
| `Foo.s` | 用 `clang -O2 -S -masm=intel` 从 C 生成 | 阅读、修改、重新组装 |
| `Foo.o` | 用 LLVM 汇编器重组 `.s` | 在相应目标平台链接 |
| `Foo.disasm.txt` | `llvm-objdump -dr --x86-asm-syntax=intel` | 查看地址、实际机器码、指令和重定位 |

从同一份 C 直接用 `clang -c` 得到第二份目标文件。Linux 要求整个 ELF64 文件逐字节一致。Windows 的 AMD64 COFF 只将两个文件的时间戳字段（偏移 4 至 7）清零后比较。包内保存规范化后的结果。`-cc1as` 的参数与目标特征记录在 `BUILD.json` 中，含与本次编译器对齐填充一致的 `+fast-15bytenop`。如果工具版本改变导致指令或填充不同，导出会报错并保留已通过的模块。

## 十个模块的小样

普通便携包已经含有 `bin/lean-math-check`，Windows 文件名加 `.exe`。只运行这项自测，无需准备任何外部工具。要重建 ZIP，请准备以下**物理副本**，在独立工作目录操作。

- 当前主机可执行的 Lean SDK，带 `bin`、`lib/lean`、`src/lean`、`include/lean` 和上游许可。
- 由匹配版本构建过的 Mathlib，含 `Mathlib.lean`、`Mathlib/`、`lean-toolchain`、`.lake/build/ir`、`.lake/packages` 和各项目的许可。只选择样例时仅需相关模块。
- Python 3.10 以上和同一套 LLVM 的 `clang`、`llvm-objdump`、`llvm-objcopy`、`llvm-readobj`、`llvm-nm`、`ld.lld`。链接 Windows 样例使用 MinGW 的 `libkernel32.a`，默认查找工具目录上一级的 `lib`，也可传 `--kernel32`。输出目录使用支持硬链接的文件系统，例如 NTFS。
- 以下命令从仓库根目录运行。示例目录均为副本，按需修改。`--out` 与三个输入目录彼此分开。首次建议 `--jobs 1`。

```bat
python -B tools\export_all.py --sample --platform both --mathlib ..\copy\ml --toolchain ..\copy\tc --clang-dir ..\copy\clang64\bin --out ..\example
..\example\windows\LeanMathCheck.exe
```

```sh
python3 -B tools/export_all.py --sample --platform linux \
    --mathlib ../copy/ml --toolchain ../copy/tc --clang-dir ../copy/llvm/bin --out ../example
../example/linux/LeanMathCheck
```

本轮生成环境为 Windows x64、Lean `4.39.0-nightly-2026-12-19`（`d633083e56e123dccdbeb6ca4e392fa47ad54e5a`）及 Clang 23.1.7。Linux 归档从同一份 C 交叉编译，指定 `x86_64-unknown-linux-gnu`、`-ffreestanding -fPIC`。使用 Windows SDK 的头文件时，SDK 的 Linux 目标额外调整 `LEAN_PLATFORM_TARGET`。目标三元组描述机器码的架构和 ABI，不能据此认定整个 SDK 的平台配置或依赖已经移植。Linux 验证在 Linux x86-64 内核上运行。搬运二进制时若丢失执行位，可用 `chmod +x LeanMathCheck` 恢复。

## 完整导出和恢复

把 `--sample` 去掉并改用另一个 `--out` 目录。`--platform` 可选 `windows`、`linux` 或 `both`。一次处理全部模块时预留空间给 SDK 源码副本、C、模块缓存及最终的 ZIP。程序不运行 Lake、Elan、`leanc`，不下载依赖。只在自己的临时目录、输出目录中编译，建议使用短路径。

| 归档组 | 输入的选取规则 |
| --- | --- |
| LeanSDK | 以工具链 `lib/lean` 下已安装的 `.olean` 枚举模块，从 `src/lean` 或 `src/lean/lake` 找到对应的源码。每份源码再复制到临时目录，运行 `lean -j1 --root=. -c module.c`。使用副本中已有的依赖模块。 |
| Mathlib | 枚举 `Mathlib.lean` 与 `Mathlib/**/*.lean`，要求 `.lake/build/ir` 中的 C 文件与这批模块一一对应。 |
| Packages | 枚举 `.lake/packages/*/.lake/build/ir` 下已有的 C 文件，要求每个模块有对应的 Lean 源码。没有 C 产物的包不计入。 |

SDK 这一步按模块重新编译，沿用现有依赖，尚未进行完整的自举。Mathlib 和依赖包直接读取副本里的 C，校验模块头和初始化符号，并同时记录 Lean 与 C 的指纹。文件名与模块头对应不能证明所有 C 都是由当前源码重新生成的。独立编译器、C++ 内核、运行时、Elan 的上游源码及没有装入该 SDK 的文件都不在上述模块数内。

每次完成一个模块，程序把结果原子地放进缓存。中断后用原命令继续。只有输入摘要、编译配置和缓存内容通过检查才会复用。打包时先验证新 ZIP 再发布，已存在且配置或输入不同的归档会被保留。若更新了工具链、依赖或项目源码，改用新的输出目录。

按需拆分步骤，例如只处理一个模块。

```sh
python3 -B tools/assembly_export.py --mathlib ../copy/ml --module Mathlib.Data.UInt \
    --toolchain ../copy/tc --clang-dir ../copy/llvm/bin --platform linux --out ../cache
python3 -B tools/bundle_export.py --mathlib ../copy/ml --module Mathlib.Data.UInt \
    --toolchain ../copy/tc --clang-dir ../copy/llvm/bin --platform linux --out ../cache \
    --archive ../UInt-Linux.zip
python3 -B tools/verify_export.py ../UInt-Linux.zip
```

多个模块可重复 `--module`。也可用 `--packages ../copy/ml`，或先运行 `export_sdk.py --toolchain ../copy/tc --out ../sdk`，再用 `--sdk-tree ../sdk`。

## 查阅和复核

每个 ZIP 单独解压到一个短路径目录，双击 `index.html`。页面支持模块名、相对路径、初始化符号和公开函数名搜索。展开函数列表，即可把符号复制到完整 `.s` 或 `.disasm.txt` 中查找。页面的两个预览展示同一代表函数的起始部分。离线页面使用现代浏览器，也可以直接读下列文本文件。

- `INDEX.tsv` 记录五种文件的大小和 SHA-256、原始编译的对照摘要、初始化符号及代码中的重定位个数。
- `SYMBOLS.tsv` 只列出 `.globl`、汇编标签和反汇编标签三者都能匹配的函数，给出在两个文本文件中的字节偏移。偏移量从零开始。每个模块分别计数，包含装箱、编译器辅助函数和初始化逻辑。
- `BUILD.json` 记录输入版本、工具版本、目标、编译参数、头文件摘要和各类文件的总字节数。`LICENSES/` 保存相应的上游许可。

```sh
python3 -B tools/verify_export.py --pair ../example/Sample-Mathlib-Windows-x64.zip ../example/Sample-Mathlib-Linux-x64.zip
python3 -B tests/export/negative.py ../example/Sample-Mathlib-Windows-x64.zip
node tests/export/index.cjs
```

`verify_export.py` 无需编译器或解压，逐文件重算摘要，并重建符号表、预览、统计值和完整文件清单。`--pair` 还检查两平台的输入是否相同。上述校验用于发现内容不一致，不能证明归档来源。仅对可信工作区的源码和归档运行编译、汇编、链接及生成的程序。

## 12 个函数的运行验证

[链接程序](../tests/export/link.py)从两个 ZIP 中取出三个完整模块的 `.s`，重新组装并核对 `.o`。再用 `llvm-objcopy` 仅保留指定函数的代码节，要求选出的对象没有未定义符号。程序使用[手写的汇编调用者](../tests/export/leaf.s)，无须启动 Lean 或加载这些模块的初始化逻辑。Windows 只链接系统库 KERNEL32，Linux 是静态 ELF。

| 模块 | 输入 | 返回值数 |
| --- | --- | ---: |
| `Init.Data.UInt.Basic` | 256 个字节的大小写转换，65,536 对 UInt64 的最小值和最大值 | 131,584 |
| `Mathlib.Data.UInt` | 256 个字节，大写、小写、字母、数字、字母数字和转字符 | 1,536 |
| `Mathlib.Data.Bool.Basic` | 全部 8 种三位布尔组合的和位及进位 | 16 |

合计 133,136 次。成功输出 `PASS: 12 functions, 133136 results (Lean SDK + Mathlib)`。失败返回 1 至 12，编号对应驱动中调用的次序。Windows 7 x64 只做静态兼容检查，可用便携包的 `Win7-Test.cmd` 复测。

## 静态库

第 38 阶段使用上述完整导出的六份 ZIP。每个目标平台分别传入三份包，顺序由脚本固定。以下命令从仓库根目录运行。使用同一套 LLVM 里的 `llvm-ar`，新建输出目录。Windows 使用 Python 和对应路径即可。

```sh
for p in Windows Linux; do
    if [ "$p" = Windows ]; then t=windows; else t=linux; fi
    python3 -B tools/native_archive.py --clang-dir ../copy/llvm/bin --platform "$t" \
        --sdk "../example/LeanSDK-$p-x64.zip" --packages "../example/Packages-$p-x64.zip" \
        --mathlib "../example/Mathlib-$p-x64.zip" --out "../example/$p/Native" || exit 1
    python3 -B tools/verify_native.py "../example/$p/Native" --platform "$t" \
        --sdk "../example/LeanSDK-$p-x64.zip" --packages "../example/Packages-$p-x64.zip" \
        --mathlib "../example/Mathlib-$p-x64.zip" || exit 1
done
python3 -B tests/export/archive.py
```

可以只传 `--sdk` 处理整个 SDK。若只做本地读回校验，可用 `python -B tools/verify_native.py ../example/Windows/Native`。同时传入对应 ZIP 时还会重算每个 C 文件的直接导入、每个目标文件的摘要、入口和库成员的映射。库验证仅用 Python 标准库，检查 GNU 符号索引中的成员偏移、初始化符号、表头、填充、每个成员的内容、五个独立入口和依赖闭包。对来源不明的文件还要核对可信渠道给出的摘要。

| 输出 | 用途 |
| --- | --- |
| `libLeanAsm.a` | 12,115 个经过重新汇编的目标。Windows 库中是 AMD64 COFF，Linux 库中是 x86-64 ELF。 |
| `programs/` | `LakeMain`、`Leanc`、`LeanChecker`、`LeanExport`、`LeanIR` 各自包含 `main`，链接时按需选一个。 |
| `MODULES.tsv` | 模块名、组别、包名、成员名、初始化符号、目标摘要和直接导入的初始化符号。根模块行可能超过 500 KiB。 |
| `NATIVE.json` | 目标、头文件指纹、清单与库摘要、独立入口和各根的传递依赖数。 |
| `LICENSES/` | 对应导出包附带的上游许可文件。 |

[本次结果](RESULTS.tsv)的模块总数是每个平台 12,120。按生成的 C 中 `initialize_*` 的导入关系计算，含根自身，`Init` 可达 687 个模块，`Std` 1,019 个，`Lean` 2,701 个，`Lake` 1,282 个，`Mathlib` 11,542 个。实际链接还可能引入额外符号。编译后的可执行部分不包含所有定理的证明项，定理检查另见 [v5 验证记录](../tests/v5/proofs.md)。

Linux 可以让 LLD 直接从整库选取并保留用到的函数段。手写驱动没有导入 C++ 运行时。下面的命令还会检查生成结果的未定义符号和 12 个目标函数。该方式在 Linux 6.12 x86-64 虚拟机中通过了上面的 133,136 项对照。

```sh
python3 -B tests/export/link.py --native ../example/Linux/Native \
    --clang-dir ../copy/llvm/bin --output ../example/Linux/LeanAsm-Archive-Test
../example/Linux/LeanAsm-Archive-Test
```

Windows 的完整模块含有 Lean 运行时引用。`--native` 的小型 ELF 链接测试仅针对 Linux。Windows 便携包沿用上面的独立代码节测试。构建一般 Lean 应用时还需匹配的 C++ 内核、运行时和系统依赖。

仓库另保留[Windows](../windows/lean-math.s)和[Linux](../linux/lean-math.s)两份经过整理的 GNU as 源码。仅调整节及符号指令、注释、空白和局部标签，保留编译器的函数指令和原始版权声明。普通构建直接组装这两份文件。下面以 Linux 为例检查它们与导出内容的一致性，换用两个 Windows 归档即可检查 Windows。操作不会覆盖仓库文件。

```sh
python3 -B tests/export/select_leaf.py --check \
    --sdk ../example/Sample-LeanSDK-Linux-x64.zip --mathlib ../example/Sample-Mathlib-Linux-x64.zip
make -C linux test-exported
```

独立链接成功只说明所选函数能运行。其他模块可能需要内存管理、运行库、依赖模块和特定初始化顺序。编译器还会擦除证明，不能从机器码恢复已擦除的证明或把转换数量当作独立内核检查通过的定理数。
