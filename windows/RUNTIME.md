# 将 Lean 的 Windows 内核和运行时编成汇编

第 40 阶段把上游 C++ 内核、运行时和命令行入口也纳入重组校验。可以从 `libLeanAsm.a`、两个重新组装的 C++ 库和两个命令行目标链接出 `lean.exe`。其余程序也能选择相同的内核。这套可执行文件使用现代 Windows 的系统接口，独立于 [Windows 7 便携版](README.md#先运行便携包)。

第 48 阶段新增[求解器重建](SOLVER.md)。下文保留第 40 阶段的基线。新包使用 `--solver` 选择经过汇编核对的 `libcadical.a`。

## 本机验证的范围

| 输入 | 此次包含的内容 |
| --- | --- |
| [Lean 快照](https://github.com/leanprover/lean4/commit/d633083e56e123dccdbeb6ca4e392fa47ad54e5a) | [77 个编译单元的清单](runtime-sources.tsv)，含 15 个内核、16 个库、34 个运行时、1 个初始化、9 个实用函数与 2 个命令行文件。选择 Windows 多线程、非 mimalloc 配置，排除 JS 入口。 |
| [Windows 模块库](../tools/README.md#静态库) | 由 2,890 个 SDK、427 个依赖包和 8,803 个 Mathlib 模块生成。带 `main` 的五个目标与其余成员分开。 |
| SDK 副本和依赖 | 与上一阶段相同的 Windows 头文件，以及 SDK 的 `libcadical.a` 和 [CaDiCaL 3.0.1 头文件](https://github.com/arminbiere/cadical/tree/rel-3.0.1)。LLVM/MinGW-w64 提供 libc++、libuv、ICU、GMP、OpenSSL 等。 |
| 离线模块数据 | 从工作副本复制同一批 12,120 个模块的 `.olean`、`.ilean` 及已有的 `.olean.private`、`.olean.server`、`.ir` 和 `.ir.sig`。没有打包宿主机的 Lean DLL。 |

这里只重建 Lean 自己的 C++ 编译单元。第三方库、编译器工具、模块数据与项目中的[手写汇编内核](../lean4/STANDALONE.md)分别记录。`util/ffi.cpp` 的构建参数占位符替换为空，避免嵌入原安装路径。离线包能用 `lean -c` 导出 C。另有[第 42 阶段的编译工具](BUILDER.md)，可用配套的 Clang/LLVM 将它编译、组装、比较并链接成 EXE。ICU 通过 `unicode/ucal.h` 与 `unicode/ustring.h` 引入。该版本的 CaDiCaL 头文件重定义了 MinGW 的 stdio 宏，运行时的 `free_sized` 定义也有属性重声明警告。编译器保留了这些诊断。

## 为什么保存两种汇编

[生成器](cpp_archive.py)以 Clang 23.1.7 的直接 `-c` 编译作为独立对照，使用同一组 C++20 和优化选项。首次直接组装 `-S -masm=intel` 输出发现两种差异。

* COFF 的 `.seh_handlerdata` 已经切入当前函数的异常展开数据节。紧接着再次指定同名的 COMDAT `.xdata` 可能把异常表拆成另一节。保留表内容，把 `.seh_endproc` 放在回到对应代码节之后。对这个快照共调整 1,033 处。
* 对 `r8` 至 `r15` 的间接尾跳转，显式 `rex64` 和高寄存器可能分别生成前缀。例如 `jmp r9` 出现 `48 41 FF E1`，直接目标中是 `49 FF E1`。用三个字节显式表示合并的 REX、操作码和寄存器，保留可读注释。共 18 处。

`Runtime.zip` 收录输入、实际使用的生成头文件、`.cpp.s`、`.cpp.o` 和反汇编。发生调整的文件另存 `.cpp.clang.s`。77 份重新组装的 COFF 与直接编译对照只清零偏移 4 至 7 的时间戳，余下的字节必须全部相同。读回校验再检查变换、摘要和静态库成员。`libLeanCoreAsm.a` 含 41 个编译单元，`libLeanRuntimeAsm.a` 含 34 个，另有 `lean.o`、`shell.o`。保留上游许可。此校验的目标是重现这一版编译器的输出，切换版本需重新核对。

## 复现

从仓库根目录运行 PowerShell。先按[第 39 阶段](ASSEMBLY.md)准备工具和模块库。`..\copy\lean4` 是指定提交的上游源码根目录，`..\copy\cadical` 含该版本的 `src\cadical.hpp` 与 `LICENSE`。脚本只取清单内的源码，核对规范化换行后的摘要，不调用外部下载器、上游脚本或 Elan。输出使用未占用的目录名。生成离线目录和压缩包需要为模块副本、工具和临时文件预留足够的空间。

```powershell
$tc = '..\copy\tc'
$ml = '..\copy\ml'
$cc = '..\copy\clang64\bin'
$runtime = '..\runtime40'
$build = '..\programs40'
$native = '..\example\Windows\Native'
python -B tests/export/runtime.py
python -B windows/cpp_archive.py --source ..\copy\lean4 --cadical ..\copy\cadical --toolchain $tc --clang-dir $cc --jobs 2 --out $runtime
python -B windows/cpp_archive.py --verify $runtime
$common = @('--native', $native, '--runtime', $runtime, '--toolchain', $tc, '--mathlib', $ml, '--clang-dir', $cc)
python -B windows/link_assembly.py @common --shell --out "$build\shell"
python -B windows/link_assembly.py @common --program LakeMain --out "$build\lake"
python -B windows/link_assembly.py @common --program LeanChecker --out "$build\checker"
python -B windows/link_assembly.py @common --program LeanExport --out "$build\export"
python -B windows/link_assembly.py @common --program LeanIR --out "$build\ir"
python -B windows/link_assembly.py @common --compiler "$build\shell\lean.exe" --source tests/export/Everything.lean --out "$build\everything"
python -B windows/offline.py @common --build $build --out ..\kit40 --archive ..\kit40.zip
python -B windows/offline.py --verify ..\kit40.zip
& ..\kit40\Offline-Test.cmd --batch
python -B tests/export/offline_check.py ..\kit40 --report ..\offline-results.json
```

归档使用 ZIP64，含超过 65,535 个条目。也可先只生成目录，之后运行 `python -B windows/offline.py --pack ..\kit40 --archive ..\kit40.zip`。交付的本地包可整个解压到另一个短路径。运行 [Offline-Test.cmd](Offline-Test.cmd) 无需另外安装 Lean 或 Python。只运行受信任的 Lean 源码和导出文件。

[独立测试](../tests/export/offline_check.py)在工具目录外运行，没有预设 Lean 安装路径。除了检查正反例、数值、导入和 C 产物，还用 `leanexport` 导出 `check_id`、`Nat.add_comm`、`Bool.carry`，再用 `leanchecker` 把这些声明和依赖重放到新环境。反例只改变导出证明的表达式引用，格式仍然有效，预期结果为退回 `check_id` 的声明类型错误。这些结果属于上游内核的汇编构建，不计入[手写汇编检查器的证明通过率](../tests/v5/proofs.md)。
