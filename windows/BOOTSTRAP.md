# 在 Windows x64 从汇编重建 Lean、Lake 和 Elan

这个实验从三个小型程序开始。先由它们读入 Intel 汇编，生成工具所需的 COFF 目标文件并链接出新工具。然后让新工具再做一次，核对两轮结果。最后运行第二轮得到的重建程序，生成固定版本的 Lean 4.39、Lake 和 Elan 4.2.4，并编译一段新的 Lean 源码。

## 直接运行

将 `LeanAsm-Bootstrap.zip` 完整解压到较短的可写目录。核对你信任的交付清单和压缩包的 SHA-256 后再运行。建议解压后至少保留 12 GB 空间。完整构建在 Windows 11 x64 测试。Windows 7 x64 请使用[便携版](README.md)和对应的自测脚本，重建上游程序用到的工具需要较新的 Windows。

双击 `Build.cmd` 或在解压后的目录执行以下命令。每次都新建目录，日志在 `Boot-*\Build.log`。可以先用第一条命令确认工具能重建。

```bat
Build.cmd --tools
Build.cmd --check
Build.cmd --batch
```

| 模式 | 验收结果 | 范围 |
| --- | --- | --- |
| `--tools` | `Tools.txt` 两项通过 | 两轮工具重建、三个起始程序的逐字节比较、检查 `Nat.le_trans` |
| `--check` | 增加 `Checked.txt` | 对 Lean 和 Elan 输入执行检查，跳过两个上游程序的最终生成 |
| `--batch` 或双击 | `MATCH.txt` 四项通过 | 重建上游程序、运行三个版本命令、编译和检查示例 |

不需要在此机器上安装 Python、GNU binutils、C 编译器或 Lean。脚本使用 Windows 的 cmd、fc、findstr 和 robocopy。请勿在未检查的输入或不可信的包上运行。

## 汇编和链接发生在哪里

1. `Seeds` 只有 `lean-assemble.exe`、`lean-object.exe`、`lean-link.exe`。第一轮从 `Sources` 的 42 份汇编生成 42 个目标文件，按 `OBJECTS.tsv` 的预期摘要核对。再从目标文件恢复汇编，逐字节比较原文。
2. [链接脚本](Bootstrap.cmd)调用包内的 `Link-Tools.cmd`。共生成七个程序，包括上述三个工具、`lean-pack`、`lean-v5-check` 和两个重建程序。每次链接都比对开发机独立 GNU 构建的整文件 SHA-256。两轮的目标文件、程序及三个起始程序都必须完全相同。
3. `Inputs\Lean-Rebuild` 提供 12,326 份汇编。其中有 12,120 个 Lean、Mathlib 及依赖库的模块，174 个运行时目标文件和 32 个配套输入。`Inputs\Elan-Rebuild` 有 785 份汇编。两套输入都排除了旧程序和预先编译好的目标文件、库文件。
4. 重建程序根据经过核对的布局信息生成目标文件、归档及程序。Lean 一组核对 25 项，含 9 个程序。Elan 一组核对 179 项，含 `elan.exe`、177 项链接输入和一份响应文件。具体清单在两组 `Run-*\MATCH.txt`。`LakeMain.exe` 另复制为 `lake.exe`，没有重复计数。
5. 进入 `Boot-*\Lean\Run-*` 可查看 `lean.exe` 和 `lake.exe`。Elan 在 `Boot-*\Elan\Run-*`。脚本在本地设置临时目录、工具链路径和 Elan 目录。

汇编保留了原有文件布局、代码、数据、符号、重定位和填充。上游程序的复现依赖固定输入和布局方案。三个起始程序来自独立的手写汇编构建。此处没有将 Lean 编译器和 Mathlib 的全部源代码逐函数重写，也没有提供任意 COFF 或静态库的通用链接功能。日常开发所需的完整库和头文件见[离线套件](SUITE.md)。

## 为什么证明变了，C 没有变

[Rebuilt.lean](../examples/Rebuilt.lean) 定义可计算的 `twice`，并给出两个定理。脚本用刚生成的官方 Lean 编译同一模块名的两份源码。两份源码仅有 `order` 的证明不同，分别使用下面的两项。

```lean
Nat.le_trans a b
Nat.le_trans (Nat.le_trans a (Nat.le_refl m)) b
```

两份正确的证明都要由包内的[手写检查器](../tests/v5/HISTORY.md)从编译后的分片独立核对。对比 `Proof` 和 `Alternate`，本例的 `Rebuilt.c`、`Rebuilt.ir` 和公开的 `Rebuilt.olean` 相同，`.olean.private` 与 `.olean.server` 不同。`Proof\Wrong.lean` 把两个参数调换，编译应报告类型错误，且不能生成 C 或模块。证明在编译为可执行代码时会被擦除。要复核这段证明，请查看 Lean 源码与相应的模块分片。

## 把新生成的 C 继续编译成两套目标文件

如果另有解压的 Windows 完整版，进入本仓库的 [proof-code](proof-code/) 目录运行以下命令。把两个参数替换成你的完整版根目录和本次含 `MATCH.txt` 的重建目录。完整包提供 Clang、头文件和 ELF 工具。Lean、COFF 组装器、目标文件读取器和证明检查器均取自这次重建。

```bat
Compare.cmd "G:\Full\LeanAsm" "G:\LeanAsm-Bootstrap\Boot-1234-5678" --batch
```

脚本给三个实验使用相同的模块名和函数符号。前两份只改证明，[第三份](proof-code/RebuiltChanged.lean)把计算从 `n+n` 改为 `(n+n)+n`，同步修改描述该结果的定理，保留导出名以排除重命名的影响。输出都在新建的 `Compare-*` 目录中。

- 分别将 C 编译为 Windows x64 COFF 和 Linux x86-64 ELF。每个目标都对比直接编译的 `Direct.o`、从编译器给出的 `compiler.s` 组装的 `FromCompiler.o`，以及从 `Direct.o` 恢复 `Recovered.s` 再组装的 `Rebuilt.o`。
- 两种证明在相同目标下的六个文件逐字节相同。第三份的 C 和两套目标文件都变化。每一套内部的三个目标文件仍相同。
- `Listing.txt` 展示指令和偏移。`Recovered.s` 适合交给项目汇编器。两种汇编文本可以不同。这个实验做目标文件比对，不需要在 Windows 执行 ELF。

## 开发机重制与对照

使用[本仓库支持的构建环境](README.md)，从仓库根目录运行。开发机需有 Python 和 MinGW x64 GNU binutils。下面假设已经有第 112 阶段的原始 `LeanAsm-Windows-Complete-x64.zip`。输入摘要由 [bootstrap.py](bootstrap.py) 固定。打包程序还会执行输入包内的 Lean，生成示例对照结果。请只用可信副本，并选用全新的输出目录。

```bat
mkdir boot-work
python -B windows/build.py --tests --with-linker --out boot-work/reference
python -B windows/check.py --out boot-work/reference
python -B windows/bootstrap.py --build boot-work/reference --suite LeanAsm-Windows-Complete-x64.zip --scratch boot-work --out boot-work/LeanAsm-Bootstrap.zip
```

[链接器](lean-link.s)的默认配置仍生成 PE32+ 6.1 控制台程序。`--win62` 前缀供两个上游重建程序使用，将操作系统版本与子系统版本设为 6.2，启用高熵地址空间布局，并使用不同的栈保留和提交大小。版本字段本身不能证明系统兼容性。可给[链接测试](../tests/export/self_link_check.py)传入 `--ld` 和 MinGW GNU ld 的完整路径。它会用同一目标文件检验两套配置，核对整个输出文件，并确保错用另一套配置的摘要时不创建程序。原有的[便携工具重建](ASSEMBLY-BUILD.md)仍单独复验。
