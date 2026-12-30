# 从 Mathlib.Data.UInt 到可执行程序

第 121 阶段把官方 Lean 输出的 C 作为新手写汇编编译器的输入。先用完整模块复验文件，再把选出的函数编成可以运行的新程序。项目中的 [UInt64 直线计算](FROM-C.md)仍可单独构建。

## 拿到包以后

解压 `LeanAsm-Mathlib-C.zip`，从 [操作说明](../tests/uint64/scalar/Guide.txt)开始。二进制包与完整 SDK 单独保管，仓库提供构建脚本和源文件。所有实验使用受信任的本地编译产物。

| 要做什么 | Windows x64 | Linux x86-64 |
| --- | --- | --- |
| 看六个函数的定义、指令和结果 | 用浏览器打开 `Demo.html` | 用浏览器打开 `Demo.html` |
| 查看字节 65 | `Windows\Byte-Table.exe 65` | `./Linux/byte-table 65` |
| 汇编、链接和运行 | `Win7-Test.cmd --batch` | `sh Test-Mathlib.sh` |
| 从 Lean 原文重建两种完整模块 | `Full.cmd "完整包中的 LeanAsm 目录" --batch` | 使用同一份已核对的 C 与 ELF，在 Linux 上单独验证 |

输入 65 得到 `65 1 0 1 0 1 65`。65 代表大写字母 A，属于英文字母和字母数字字符，码点是 65。省略参数会得到全部 256 行。基准由 [Oracle.lean](../tests/uint64/scalar/Oracle.lean) 调用 Mathlib 中的原函数生成。

## 两种不同的核对

**完整模块按文件比对。** 固定 Lean 4.39 提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。从同一份 Mathlib.Data.UInt 编译 C，同时核对 `.olean`、`.olean.server`、`.olean.private`、`.ilean`、`.ir` 和 `.ir.sig`。每个目标使用相同的 Clang 版本、代码生成选项、头文件、路径映射和汇编选项。

```text
input.c ── Clang -c ───────────────────────────────→ Direct.o
input.c ── Clang -S → Clang.s ── Clang -cc1as ───→ Clang.o
Direct.o ── 项目解码器 → Code.s ── 项目汇编器 ───────→ Again.o
```

| 目标 | 三份对象的长度 | 共同的 SHA-256 |
| --- | ---: | --- |
| AMD64 COFF | 37,880 | `a39a0bb99f644fc76a47bf5dfc206dd6cad76572394da92f72652dab439ab82e` |
| x86-64 ELF | 48,032 | `4a43269d6d7e22a71222b07b39f950fffb3e98d12cbbca72c7edb0b0ea1ed93c` |

以 `UInt8.isASCIIUpper` 为例，优化后的代码把输入减去 65，再无符号比较是否小于 26。Windows 用 CL，指令占 10 字节。Linux 用 DIL，指令占 12 字节。文件偏移和每条指令的实际字节在 `Listing.txt` 中。目标文件还带有重定位、符号和数据。恢复汇编会重新表达这些内容。原始注释、优化前的中间计算和编译时擦除的证明都无法从指令反推。

**六个函数按运行结果比对。** [手写解析器](c-scalar.inc)在完整 C 文件中定位声明和定义，检查类型与依赖，复用已有 x86-64 代码生成器。选出 `isASCIIUpper`、`isASCIILower`、`isASCIIAlpha`、`isASCIIDigit`、`isASCIIAlphanum`、`toChar` 六个函数。每份目标文件通过 `lean_u64_eval` 导出，参数和返回值用 UInt64 承载，按原类型截断。[入口](../tests/uint64/scalar/Entry.s)按名字调用六个函数。

- Windows 专用构建在 [COFF 读取器](../windows/link-input.inc)中接受带有分组名的紧凑对象，检查节区、符号、异常展开数据与包装函数的起点。链接得到 7,168 字节的 PE。旧链接器仍按原有格式构建。
- Linux 的 [专用链接器](../linux/lean-link-scalar.s)读取一个驱动对象和最多 32 份命名的标量对象，处理静态 PC32 与 PLT32，输出分开的可执行与可写段，栈不可执行。该例得到 3,400 字节 ELF。可选汇编工具允许独立字符串表，支持本例的 `syscall`。
- 两个目标分别与 GNU 工具链对比完整程序。另用 [接口适配代码](../tests/uint64/scalar/Reference.s)运行 Clang 编译的原模块函数。Windows 选取无重定位的六个代码节并核对原字节，Linux 由链接器丢弃未使用的节。将两个源对象调换后，表格也只交换相应两列。

这是静态链接的独立子集。两端都不需要在便携自测时安装 C 编译器。初次构建和生成官方参考仍需要相应工具。Windows 11 x64 已实跑，Windows 7 x64 已做静态检查并提供自测，尚无目标系统运行记录。

## 编译器边界

- 只读固定的 Lean 后端文件格式。输入上限为 2 MiB。函数名以 `l_` 或 `lp_` 开头，长度最多 255 字节。必须有匹配的导出原型与定义。
- 支持 0 至 6 个 UInt8、UInt16、UInt32 或 UInt64 参数和一个无符号结果。每一时刻最多 512 个局部绑定。先声明，后按类型单次赋值。UInt64 常量保留 `ULL` 后缀。
- 支持四种宽度的算术、位操作、比较、位移、转换，及能证实为立即数的有限标签和小自然数操作。位移量按位宽取模，除零得零，对零取模保留被除数。
- 支持双臂都返回的相等条件、无贯穿的 `switch` 和末尾的 `default`。条件变量宽度不超过 32 位。可静态解析同一模块中最多 32 个无环函数，包括先使用后定义。递归、跳转、任意指针、堆分配、动态分派及未知调用都会拒绝。只对所选函数及其依赖做语法和类型检查。
- 编译程序、链接器和反汇编器都面向可信项目文件，不能用来判定任意输入安全。只往新路径写入结果。

## 从源文件构建

以下命令从仓库根目录运行。构建目录须使用新路径。Windows 使用 Python 3.12 和 MinGW-w64 GNU binutils，环境变量 `FULL` 指向第 119 阶段完整包里的 LeanAsm，`MATHLIB` 指向对应的源码副本。参考样本要求保留原有行尾和文件名。

```bat
python -B windows\build.py --tests --with-linker --out out\native
python -B windows\build_c_u64.py --scalar --tools out\native\bin --out out\compiler
set "T=tests\uint64\scalar"
python -B %T%\prepare.py --source "%MATHLIB%\Mathlib\Data\UInt.lean" --tools out\native\bin --full "%FULL%" --out out\sample
python -B windows\build_scalar_link.py --tools out\native\bin --compiler out\compiler\lean-c-scalar.exe --source out\sample\Reference\Mathlib\Data\UInt.c --out out\link
python -B %T%\check_scalar.py out\compiler\lean-c-scalar.exe out\native\bin\lean.exe --out out\model
python -B %T%\check_link.py out\link\lean-link-scalar.exe out\link\entry.o out\link out\link\Byte-Table.exe --out out\links
python -B %T%\check_module.py --module out\sample\Module\Windows\Direct.o --driver out\link\entry.o --expected out\sample\Reference\Expected.txt --out out\control
```

Linux 使用 x86-64 GNU binutils、Make、Python 3.12。将前一步的 `out/sample` 完整复制到 Linux，或者把参数指向便携包内的 `input.c` 与 `Module/Linux/Direct.o`。

```sh
make -C linux -j2 test-scalar SCALAR_C=out/sample/Reference/Mathlib/Data/UInt.c SCALAR_ELF=out/sample/Module/Linux/Direct.o SCALAR_OUT=out/linux
```

把生成的 `out/linux` 目录复制回 Windows。保留同名文件的内容和大小写。执行下面的命令生成离线包和 [对照页](../tests/uint64/scalar/table_page.py)。

```bat
python -B tests\uint64\scalar\package.py --compiler out\compiler --linker out\link --tools out\native\bin --linux out\linux --reference out\sample\Reference --module out\sample\Module --license "%MATHLIB%\LICENSE" --out out\LeanAsm-Mathlib-C.zip
```

## 库样本与独立验证

[清单](../tests/uint64/scalar/LIBRARY.tsv)从 9,250 个 C 文件中的固定签名筛出 86 个模块、216 个候选。两平台分别接受 78 个模块中的 193 项。其中 `Mathlib.*` 是 59 个模块中的 148 项，其他来自 Cache 和依赖库。保留 23 个不支持项，包含 11 个未支持调用、9 个跳转和 3 个不可达或异常路径。216 只表示筛出的候选，不能当作 Mathlib 全部函数的数量。

[测试器](../tests/uint64/scalar/check_library.py)按文件与函数体摘要复查输入，分别验证汇编和对象往返，编译原文中的函数体，和项目生成的函数逐项比较。对于仅含一至三个 UInt8 参数的样本，穷举所有低八位组合并在高位放入非零值。无参函数调用一次，其余每项 65,536 组。每平台共 72,633,883 次，包括 `Mathlib.*` 的 54,082,843 次。这里检查可执行计算，证明核验请参阅[内核记录](../tests/v5/HISTORY.md)。

例如在 Windows 端设置 `TC` 为配套 Lean SDK。每个依赖库另传一次 `--ir`。下面的 PowerShell 调用从复制好的依赖构建树取文件，只编译新输出目录内的两个 C 文件。

```powershell
$roots = @("$env:MATHLIB\.lake\build\ir")
$roots += Get-ChildItem -Directory -LiteralPath "$env:MATHLIB\.lake\packages" |
  ForEach-Object { Join-Path $_.FullName '.lake\build\ir' } |
  Where-Object { Test-Path -LiteralPath $_ }
$flags = foreach ($root in $roots) { '--ir'; $root }
python -B tests/uint64/scalar/check_library.py out/compiler/lean-c-scalar.exe out/native/bin/lean.exe @flags --cc clang --include "$env:TC\include" --objcopy llvm-objcopy --out out/corpus
```

[整数模型](../tests/uint64/scalar/check_scalar.py)另测 91 个程序、586 组结果和 122 个应拒绝的文件。链接测试另有 58 个 Windows 和 51 个 Linux 无效输入，验证文件保留和拒绝时不生成结果。
