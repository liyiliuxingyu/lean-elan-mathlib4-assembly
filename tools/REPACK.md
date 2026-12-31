# 从目标文件、汇编到重新链接

第 147 阶段把[第 146 阶段的重定位格式](../linux/RELOC.md)接入了[可逆建库工具](FIXED.md)。[结果清单](../tests/repack/results.json)记录各平台的独立运行、清单摘要及大包校验值。代码、复验脚本和固定输入清单在 Git 中。大型二进制分发包由脚本另外生成。

## 先选择要复验的层次

| 分发包 | 入口 | 核对内容 |
| --- | --- | --- |
| LeanAsm-Repack-Test.zip | Windows 上双击 `Win7-Test.cmd`，Linux 上运行 `sh Linux.sh` | 17 个工具对象、三个 musl 启动对象、两平台各 14 个模块、重新导出的汇编和库 |
| LeanAsm-Repack-Windows-x64.zip | 现代 Windows x64 上双击 `Build.cmd` | 从两个工具开始，重建 Lean、Lake、Elan，编译新证明并核对产物 |
| LeanAsm-Repack-Linux-x64.zip | Windows 上运行 `Full.cmd` 或 Linux 上运行 `sh Full.sh` | 包含小包检查，另从 12,120 个 Linux 模块、172 个支持对象和三个启动对象链接七个 Linux 程序 |

所有入口每次都会新建结果目录。请先核对外部摘要。Windows 选择短的本地可写路径。完整 Windows 包解压后建议再留 22 GB，Linux 完整包解压及一次运行建议留 20 GiB。小包不需要下载模型、工具链或安装 Python。详见[小包说明](../tests/repack/README.txt)与[完整 Windows 包说明](../windows/Bootstrap-Reloc.txt)。

已在现代 Windows x64 运行。对七个小工具逐个检查 PE 版本、导入、NX 和动态基址，结果符合所列 Windows 7 x64 静态条件。尚无 Windows 7 x64 实机或虚拟机验收。目标机使用小包，保留新目录的 Report.txt 和日志。完整 Windows 驱动和上游程序仍面向现代 Windows。

## 两条汇编路径的区别

Lean 4 的编译器大量使用 Lean 自身，内核与运行时还有 C++。使用 C 后端时，Lean 代码经过中间表示生成 C。C 编译器的 `-S` 可在生成目标文件前得到汇编文本。`-c` 产生的 .o 则含机器码、数据、节、符号和重定位表。在 Windows 上这里使用 AMD64 COFF，在 Linux 上使用 ELF64。GCC 与 Clang 的同源对比可查[第 145 阶段](../linux/SLICE.md)。Elan 的这些输入来自 Rust 构建。

普通反汇编可以显示指令。重新链接还需要知道哪些字节应由链接器填入、对应哪个符号，并保留其他数据。项目的 `.reloc64` 把实际指令和原始顺序的重定位表分别写出。需要专用的汇编程序，不能直接交给 GNU as。符号表、节头、字符串表和部分数据仍以十六进制保留。

例如 Mathlib.Data.Bool.Basic 里的第一次 `lean_nat_big_eq` 调用，两端都是 `e8 00 00 00 00`。以下位置均为十六进制，符号索引用十进制。

| 对象 | 调用位置 | 四字节字段 | 表项位置 | 符号索引 | 类型与加数 |
| --- | --- | --- | --- | --- | --- |
| Windows | 5d0 | 5d1 | 5dc | 94 | REL32，字段内隐含加数 |
| Linux | 56 | 57 | ab0 | 25 | PLT32，单独记录 −4 |

小包成功运行后，在仓库根目录运行 `python -B tests/repack/viewer.py <本次结果目录> Compare.html`。生成的离线页覆盖 28 个样本的 26,111 处指令引用与 1,164 处数据引用。[脚本](../tests/repack/viewer.py)先从真实库读取成员，独立解析目标和表项，再用节起点和偏移找到字段。切换系统后可搜索同名符号。同名引用在两边的数量和顺序可能不同。

## 复验构建工具

Windows 开发需要 Python 3.11 或更新版本和 MinGW x64 的 GNU as、ld。以下都从仓库根目录执行，所有输出路径应为新路径。

```powershell
python -B windows/build_fixed.py --repack --out repack
python -B windows/build_reloc.py --out reloc
python -B windows/build_reloc.py --compressed --out compressed
python -B tests/export/repack_check.py repack/lean-repack.exe reloc/lean-reloc.exe
python -B tests/reloc/check.py compressed/lean-reloc-z.exe
python -B tests/reloc/compressed.py compressed/lean-reloc-z.exe
```

Linux 使用 `make -C linux -j2 test-repack test-reloc-z`。这两个目标独立于原来的 `test-fixed` 和 `test-reloc`。旧工具的输入格式和产物保留。

`lean-repack` 的用法和[原版建库工具](FIXED.md)一致。用两平台各自的原生目录重复以下命令。每套目录须包含 NATIVE.json、MODULES.tsv、许可、12,115 个归档成员及五个程序对象。例中路径只是目录名。

```sh
lean-repack --export Native Typed
lean-repack --check Typed
lean-repack Typed Again
lean-repack --export Again Exported
cmp Typed/ASSEMBLY.json Exported/ASSEMBLY.json
cmp Native/libLeanAsm.a Again/libLeanAsm.a
```

在开发时对 24,240 份模块汇编逐一比较了独立导出和批量导出。两套工具都在两个宿主重建了 Windows 库和 Linux 库，每个结果目录与原目录的 22 个文件逐个核对。每次回装都重新导出规范文本，表项、节号、符号注释或指令中的任一个字节发生非规范变化都会拒绝。

支持对象的原始 .image64 输入沿用[前一套固定格式](FIXED.md)的 Windows-Runtime-Images、Linux-Runtime-Images 及 Elan-Windows-Images。使用 [repack_support.py](repack_support.py) 分别转换。举例在 Windows 上执行

```powershell
python -B tools/repack_support.py Windows --original Windows-Runtime-Images --assembler bin/lean-assemble-elf.exe --reloc reloc/lean-reloc.exe --out RuntimeW
python -B tools/repack_support.py Linux --original Linux-Runtime-Images --assembler bin/lean-assemble-elf.exe --reloc reloc/lean-reloc.exe --out RuntimeL
python -B tools/repack_support.py Elan --original Elan-Windows-Images --assembler bin/lean-assemble-elf.exe --reloc reloc/lean-reloc.exe --out Proxy
python -B tests/export/runtime_pack.py --exe repack/lean-repack.exe RuntimeW RuntimeL
repack/lean-repack.exe --check-elan Proxy
repack/lean-repack.exe --elan Proxy ElanInputs
```

原始清单保存在 Reference 目录。每个转换步骤都校验原件、指令和完整重组文件。Elan 的 787 个对象引用共用 785 份汇编。更新 ELAN.tsv 时只替换源文件摘要。两个宿主各自生成 Windows 的 18 项、Linux 的 12 项和 Elan 的 178 项，合计 208 项。

## 处理压缩调试节

三个 musl 启动对象 Scrt1.o、crti.o、crtn.o 中的部分 ELF 调试节有 SHF_COMPRESSED 标记。重定位偏移以解压后的节为准。按压缩长度检查会错误拒绝合法记录。可选的 `lean-reloc-z` 使用[Elan 汇编解压器](../elan/inflate.s)和[受限的 ELF 读取逻辑](../lean4/elf-compressed.inc)，校验压缩头、窗口、流结束位置、完整输出长度与 Adler-32。每节使用独立的解压区间，解压总长上限为 16 MiB。不接受分配到内存的压缩节、其他压缩算法或外部字典。原始压缩内容仍原样写进文本。独立复验用 Python zlib。

这三个对象有 81 条重定位，其中 6 条指向代码。在两端各验证 8 个压缩样例、26 个错误输入和一份被改动的文本，同时复验既有的 8 个有效输入与 87 项拒绝。

## 再制离线包

[repack_prepare.py](repack_prepare.py) 在 Windows 上收集已核对的对象，重建 12 个工具，并生成三份启动汇编。使用[固定摘要清单](../tests/repack/expected.json)中的对象。可从第 146 阶段离线包的结果目录取原有工具 .o，其余由本阶段工具和 [PIE 链接器](../linux/PIE.md) 的构建目录提供。Linux 构建目录为 build/lean4。启动对象取自相同版本的 musl 目录。

```powershell
python -B tools/repack_prepare.py --reloc reloc/lean-reloc.exe --link bin/lean-link.exe --link-elf bin/lean-link-elf.exe --startup crt --objects old/Windows old/Linux repack compressed pie build/lean4 --out Tools
python -B tests/export/fixed_sample.py WindowsNative SampleW
python -B tests/export/fixed_sample.py LinuxNative SampleL
mkdir Sample
repack/lean-repack.exe --export SampleW Sample/Windows
repack/lean-repack.exe --export SampleL Sample/Linux
python -B tools/repack_package.py --tools Tools --samples Sample --copyright crt/COPYRIGHT --output LeanAsm-Repack-Test.zip
```

[制包脚本](repack_package.py) 加上 `--modules TypedLinux --runtime RuntimeL --pie LeanAsm-PIE-Build.zip --bootstrap LeanAsm-Bootstrap` 并换用新文件名，即可生成完整 Linux 包。七份布局沿用第 144 阶段，布局中的非执行元数据与绑定来自固定版本的参考构建。Linux 链接后在包目录运行 `sh Smoke.sh <结果目录> <musl-sysroot>`。提供与 Shared.sha256 一致的 musl 装载器和十个库。该步骤运行 Lean、Lake、Everything，核对 C 输出、正确与错误的证明、264 个计算结果及无效参数。

Windows 包使用第 137 阶段的 LeanAsm-Bootstrap、上述 Tools/Windows 以及全量输入。

```powershell
python -B windows/bootstrap_repack.py --old LeanAsm-Bootstrap --modules TypedWindows --runtime RuntimeW --proxy Proxy --repack repack --seed Tools/Windows --out LeanAsm-Repack
python -B tools/repack_zip.py LeanAsm-Repack LeanAsm-Repack-Windows-x64.zip
```

[Windows 自举入口](../windows/Bootstrap-Reloc.cmd)只从 lean-reloc.exe 和 lean-link.exe 起步。两代的 44 个工具对象和 9 个工具逐字节相同。最终 Lean 目录 25 项，Elan 目录 179 项。两份示例源码用了不同的证明项，第二份多用一次 Nat.le_refl。编译后公开 .olean、C、IR 和检查表相同，.olean.private 和 .olean.server 均按测试预期发生变化。错误证明退出码为 1，没有产生错误的目标文件。

本阶段的 13,155 份 Windows 汇编中，13,123 份是 .reloc64。另有 32 份[Windows 链接库文本](../windows/LINK-SOURCES.md)仍使用原有成员表示。复现固定上游程序需要其固定输入。对任意 Lean 版本的独立前端、通用链接器、任意 Mathlib 证明检查仍有覆盖范围限制。
