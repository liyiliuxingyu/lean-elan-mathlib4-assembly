# LeanAsm · Windows x64

第 173 阶段新增 [C 函数体汇编编译器](../tools/C-BODY.md)。执行 `python -B windows/build_body.py --out build/body-win` 构建。解压便携包后，运行 `Pick.cmd 16055` 查看构造对象，运行 `Win7-Full.cmd` 检查 COFF 和 ELF 的全部 140 批。包中 21 个 PE 文件已通过 Windows 7 x64 静态检查。尚待 Windows 7 实机或虚拟机验证。

第 172 阶段提供 [完整编译器与全局对象测试](global/README.txt)。在已核对的套件中运行 `Test-Global.cmd` 可从汇编重新生成驱动，链接并调用全部 15,011 个访问函数。`Open-Global.cmd` 打开可离线使用的查询页。Windows 7 SP1 x64 用户请单独核对便携包并运行 `Win7-Full.cmd`。尚无该系统的实机结果。

第 171 阶段可用 `python -B windows/build_global.py --out build/global` 构建全局对象访问编译器。在便携包运行 `Pick.cmd` 选择编号，运行 `Win7-Full.cmd` 验证所有 30 批双目标输出。Windows 7 x64 已做静态检查，尚待实机确认。[全局对象说明](../tools/C-GLOBAL.md)

第 170 阶段运行 `python -B tests/v5/scan/build.py Build` 可构建汇编报告核对器。解压离线包后双击 `Win7-Test.cmd`，或在 cmd 中执行 `Windows\lean-proof-scan.exe 386682 < Review.bin`。自测还会对 56 条声明运行真实汇编内核。Windows 7 SP1 x64 只完成静态筛查。[全库复验说明](../tools/PROOF-SCAN.md)

第 169 阶段把 9,663 个闭包调用函数放进完整静态库。在解压的 Windows 套件中双击 `Open-Translate.cmd` 可编辑 [Lean 示例](../examples/TranslatedSquare.lean)，运行 `Test-Translate.cmd --batch` 会编译两次并核对结果。Windows 7 SP1 x64 使用 `Test-Portable.cmd` 单独自测。完整套件面向现代 Windows。[实测数据与复验方法](../lean4/TRANSLATE.md)

第 168 阶段的[独立汇编运行时](../lean4/BOXED.md)自带 Win64 回调、对象计数和内存分配。解压后执行 `Win7-Test.cmd` 或在包目录运行 `.\Windows\Object.exe 3290`。四个核心程序只依赖 kernel32.dll。整包已在 Windows 11 x64 实测，Windows 7 SP1 x64 完成静态检查。

第 167 阶段用 `python -B windows/build_apply.py --out out-win` 构建闭包调用编译器。在解压的离线包里运行 `Win7-Test.cmd --batch --full` 可核对 9,663 个函数的两种输出。完整 Lean 运行时的本机程序和兼容自测包分开提供。Windows 7 x64 只做了静态检查。[闭包调用说明](../tools/C-APPLY.md) · [验证数据](../tests/apply/results.json)

第 166 阶段的编译窗口可打开[杨辉三角示例](../examples/BinomialRows.lean)。完整包运行 `Open-Rows.cmd`，用 `Test-Rows.cmd --batch` 比较两条组装路线。Win7-Test.cmd 只调用独立自测工具。Windows 7 SP1 x64 仍待实机验证。[工具和检查步骤](../tools/C-INIT-LINK.md)

第 165 阶段新增 [lean-c-init.exe 的构建脚本](build_init.py)。可在本地包运行 Pick.cmd 21223，比较 COFF、ELF 与两份回编结果。Windows 7 x64 已做静态核查并附 Win7-Test.cmd，尚无实机结果。[测试说明](../tools/C-INIT.md)

第 164 阶段用 [build_records.py](build_records.py) 的 `--depth --stress` 构建深度检查器和两种缓存对照程序。[自测脚本](../tests/v5/saturated/Win7-Test.cmd)应从完整解压目录运行。Windows 7 SP1 x64 仍待实机验证。

第 163 阶段用 [build_mix.py](build_mix.py) 构建 `lean-c-mix.exe`，可选 COFF 或 ELF。[离线包说明](../tests/mix/kit/README.txt)列出选函数、快速和完整复验命令。Windows 7 x64 仍待实机验证。

第 162 阶段使用 [build_make.py](build_make.py) 构建 `lean-c-make.exe`，可以为 Windows 和 Linux 生成目标文件。[离线包](../tools/C-MAKE.md)运行 Pick.cmd 选择函数，运行 Win7-Test.cmd 做兼容性自测。

第 161 阶段使用 [build_call.py](build_call.py) 构建 `lean-c-call.exe`，可以为 Windows 和 Linux 生成目标文件。[离线包](../tools/C-CALL.md)运行 Pick.cmd 选择函数，运行 Win7-Test.cmd 做兼容性自测。

第 160 阶段使用 [build_leaf.py](build_leaf.py) 构建 `lean-c-leaf.exe`，可以为 Windows 和 Linux 生成目标文件。[离线包](../tools/C-LEAF.md)运行 Pick.cmd 选择函数，运行 Win7-Test.cmd 做兼容性自测。

第 159 阶段用 [build_records.py](build_records.py) 加 `--defaults` 生成 `lean-v5-defaults.exe`。按[说明](../tools/DEFAULTS.md)复验，Windows 7 SP1 x64 请在完整解压的小包中运行 Win7-Test.cmd。

第 158 阶段用 [build_records.py](build_records.py) 加 `--rules` 生成 `lean-v5-rules.exe`。按[说明](../tools/ELIMINATION.md)复验，Windows 7 SP1 x64 请在完整解压的小包中运行 Win7-Test.cmd。

第 157 阶段用 [build_records.py](build_records.py) 生成 `lean-v5-records.exe`。按[说明](../tools/STRUCTURE.md)复验，Windows 7 SP1 x64 请在完整解压的小包中运行 Win7-Test.cmd。

第 156 阶段使用 [build_elan_elf.py](build_elan_elf.py) 构建三个 PE 工具，可在 Windows 上从汇编生成 Linux 版 Elan 4.2.4。[完整包](../tools/ELAN-ELF.md)双击 Full.cmd。Windows 7 SP1 x64 先使用小包的 Win7-Test.cmd 复验。七个相关 PE 已做静态检查，实际运行结果来自现代 Windows。

第 155 阶段用 [build_shared.py](build_shared.py) 生成独立的共享证明检查器。按[说明](../tools/SHARING.md)从 34 个 COFF 对象和 33 个 ELF 对象同时重建两个程序。解压小包后双击 Win7-Test.cmd。Windows 7 SP1 x64 已检查 PE 和导入表，仍需目标系统运行。

第 154 阶段提供[两个可重建的窗口](../tools/GUI-REBUILD.md)。小包运行 `Win7-Test.cmd`、`Build-Custom.cmd` 或 `Build-Modern.cmd`。完整包运行 `Open.cmd` 或 `Open-Objects.cmd`。使用 [build_gui.py](build_gui.py) 从汇编源码构建，`--reference` 可加做 GNU windres 和 ld 对照。Windows 7 SP1 x64 仅完成独立小包静态检查。

第 153 阶段的[编译窗口与目标文件查看器](../tools/FIELD-VIEW.md)支持从 Lean、C、汇编和对象开始。完整包运行 `Open.cmd` 或 `Test.cmd --batch`。仅需查看时可以用 [Win7-Test.cmd](../tests/fieldview/Win7-Test.cmd) 所在的小包。用 `python -B windows/build_reloc.py --fieldview --out win-view` 构建新查看器。完整包面向现代 Windows。

第 152 阶段用[字段汇编重建程序](../tools/FIELD-LINK.md)。在现代 Windows 解压完整包，运行 `Build.cmd --batch`。用 `python -B windows/build_fixed.py --fields --out win-pack` 和 `python -B windows/build_reloc.py --fieldlib --out win-lib` 分别构建模块和链接库工具。Windows 7 SP1 x64 请先运行独立小包的 Win7-Test.cmd。

第 151 阶段的[数据字段与栈展开](../tools/FIELDS.md)用 `python -B windows/build_reloc.py --fields --out fields-win` 构建。离线包可双击 Win7-Test.cmd，或打开 Frames.html 逐步查看 Mathlib 的指令。已有恢复脚本同时支持两代清单。

第 150 阶段的[完整对象汇编器](../tools/TABLES.md)用 `python -B windows/build_reloc.py --table --out table-win` 构建。解压后执行 Win7-Test.cmd，单个 .s 可拖到 Rebuild.cmd。整套目录使用 `windows\Restore-Tables.cmd PACKAGE OUTPUT`，支持追加 --resume。命令行自测和单个回装不依赖 Python。

第 149 阶段的[符号回装工具](../linux/SYMBOL.md)用 `python -B windows/build_reloc.py --symbol --out symbol-win` 构建。完整样例包运行 [Win7-Test.cmd](../tests/symbols/Win7-Test.cmd)，从两个初始工具生成五个 Windows 程序和三个 Linux 程序，再链接四个调用示例。本机只执行 Windows 示例。

第 148 阶段增加[链接库组装与自测](../windows/LIBRARY.md)。运行 `python -B windows/build_reloc.py --library --out library-win` 生成 lean-library.exe。在小包运行 Win7-Test.cmd。完整包执行 Build.cmd，复验两代工具及 204 个参考结果。

第 147 阶段的[两程序自举](../tools/REPACK.md)从 lean-reloc.exe 和 lean-link.exe 生成 9 个工具，再生成 Lean、Lake 和 Elan。完整包在现代 Windows x64 上运行 Build.cmd。Windows 7 x64 可用单独的小包执行 [Win7-Test.cmd](../tests/repack/Win7-Test.cmd)。七个 Windows 工具通过静态兼容检查，仍需目标系统运行。另有 Full.cmd 在 Windows 上从汇编链接 Linux 程序。

第 146 阶段增加[重定位表的汇编导出和回装](../linux/RELOC.md)。运行 `python -B windows/build_reloc.py --out reloc-win` 构建 lean-reloc.exe。离线包使用 `Win7-Test.cmd` 重建工具，验证真实 Mathlib 模块和两个调用目标。已在现代 Windows x64 运行，Windows 7 x64 仍需目标机自测。

第 145 阶段的[按名称提取函数](../linux/SLICE.md)同时接受 COFF 和 ELF。运行 `python -B windows/build_slice.py --out slice-win` 构建。Windows 小包中的 `Win7-Test.cmd` 从汇编重建工具，核对 18 个对象、10 个函数、10 个程序，运行 5 个 Windows 程序。另有从 C 开始的 GCC 复验。Win7 x64 只有静态检查，仍需实机自测。

第 144 阶段增加[Linux 动态程序的交叉链接](../linux/PIE.md)。`python -B windows/build_pie.py --out pie-win` 编译 lean-link-pie.exe。小包运行 `Win7-Test.cmd`，7 个 PE 已做 Windows 7 x64 静态检查，需在目标系统上另行自测。现代 Windows 的 `Full.cmd` 从汇编重建库和 7 个 Linux 程序。成品需要相应的 Linux 环境执行。

第 143 阶段更新[两套离线包](DISTRIBUTION.md)。便携版运行 `Win7-Test.cmd`，包含 29 组测试。现代 Windows 完整版运行 `Test-All.cmd`，包含 50 组测试。从 `Start.html` 可比较两份汇编、跟踪三元异或的执行、查看声明和公理引用。完整版还可重建全库依赖图。Windows 7 x64 仅对便携组件完成了静态检查，实机需另行自测。

[独立校验器](VERIFY.md)新增 `--modules` 与 `--libraries`，识别 .olean、私有记录、服务器记录、.a 和 .lib。在单文件大小有限的介质上传输完整版，使用 [transfer.py](transfer.py) 和分卷中的 `Join.cmd`。

第 142 阶段增加[完整静态库的汇编导出和重建](../tools/FIXED.md)。用 `python -B windows/build_fixed.py --out out-fixed` 编译。lean-fixed.exe 可在本机转换 Windows 和 Linux 目标。双平台小包的 Win7-Test.cmd 会从汇编重建两个工具并执行测试。6 个 PE 通过 Windows 7 x64 静态检查，实机待测。现代 Windows x64 上另有[完整重建包](Bootstrap-Fixed.txt)，双击 Build.cmd 生成 Lean、Lake 和 Elan。

第 141 阶段增加[从 Windows 重建 Linux 程序](../linux/ELF-LINK.md)。运行 `python -B windows/build_elf_link.py --out out-win`。在独立包里双击 Win7-Test.cmd，两轮各构建 7 个 COFF 对象、5 个 Windows 程序和 224 个 Linux 文件。5 个 PE 通过 Windows 7 x64 静态检查，实机待测。

第 140 阶段增加[直接读取模块引用](../lean4/EDGES.md)。用 `python -B windows/build_edges.py --out out-edges` 构建。独立包可运行 Win7-Test.cmd，从 18 份文件现场重建图。Check-Library.cmd 另接收完整 lib\lean 目录。6 个 PE 通过 Windows 7 x64 静态检查，实机待测。

第 139 阶段新增[公理依赖和最短路径](../lean4/AXIOMS.md)。源码构建 `python -B windows/build_axioms.py --out out-axioms`。在独立包中打开 Index.html 或运行 `Windows\lean-axioms.exe --path 7 Quot.sound Graphs\Init.bin`。Win7-Test.cmd 会重新组装并链接程序。5 个 PE 通过 Windows 7 x64 静态检查，仍待实机验证。

第 138 阶段新增[命题外延性实验](../tests/v5/PROPEXT.md)。独立包运行 `Win7-Test.cmd`，现代浏览器可打开 `Index.html`。四个 PE 程序都已静态检查，Win7 x64 仍需实机验证。

第 137 阶段更新[两套离线包](DISTRIBUTION.md)。解压后打开 Start.html。便携版 Win7-Test.cmd 共 23 组测试，现代 Windows 完整版 Test-All.cmd 共 42 组。另有独立的[汇编文件校验器](VERIFY.md)，支持选择 .lean 和 .c。Windows 7 x64 仍需在目标系统运行便携自测。

第 136 阶段增加[可按编号运行的 Lean216](../lean4/SHELF.md)。独立包内运行 `Windows\Lean216.exe 100 1 0 1`，使用 Win7-Test.cmd 复验。现代浏览器打开 Index.html 可比较两端汇编步骤。

第 135 阶段增加[外部调用与重组工具](../lean4/EXTERN.md)。独立包内运行 `Win7-Test.cmd`，用 `Windows\RootProbe.exe` 查询当前目录中是否存在 Mathlib。另附可选的长符号链接器。

第 134 阶段增加[正负号比较和 JSX 字符判断](../lean4/CLOSED.md)。解压独立包，运行 `Win7-Test.cmd`。在命令行中使用 `Windows\SignCmp.exe 1 0` 和 `Windows\JsxChar.exe 60`。

第 133 阶段增加[函数对照页](../tools/FUNCTIONS.md)。在本机用现代浏览器打开解压后的 `Index.html`，可以搜索公开符号，在 Windows 与 Linux 两栏查看目标字节、编译器汇编和从 .o 恢复的汇编。小样版包含 624 对标签。

第 132 阶段增加 [lean-span](../lean4/SPAN.md)。解压独立包运行 `Win7-Test.cmd`。在包内输入 `Windows\lean-span.exe --find xor3 Linux\Basic.o` 可以直接在 Windows 上查找 Linux 目标文件的符号与字节范围。

第 131 阶段增加 [Mathlib 字符检查器](../lean4/CHARS.md)。在独立包里打开 `Inspect.html` 或用 `Windows\MathChars.exe --file Example.lean`。便携测试运行 `Win7-Test.cmd`，现代 Windows 可配合第 128 阶段完整包运行 `Full.cmd`。

第 130 阶段增加[尾零计数](../lean4/CTZ.md)。在独立包内运行 `Windows\Ctz64.exe 96 0` 得到 5。用 `Win7-Test.cmd` 复验编译器、COFF 和程序。现代 Windows 用 `Full.cmd` 加第 128 阶段完整版目录复验 Lean 证明、576 项结果与完整模块。

第 129 阶段增加[小自然数辅助函数](../lean4/TAGS.md)。解压 `LeanAsm-Cast.zip`，运行 `Windows\CastMode.exe 1 0` 应输出 0。便携自测使用 `Win7-Test.cmd`，现代 Windows 的 `Full.cmd` 使用第 128 阶段完整包。

第 128 阶段把两种[离线包](DISTRIBUTION.md)更新到第 125 阶段的内核并加入五个从 C 构建的实验。解压后打开 `Start.html`。便携版双击 `Win7-Test.cmd`，完整版双击 `Test-All.cmd`。独立[校验器](VERIFY.md)支持 `--objects` 单独验证 .o 和 .obj。Windows 7 x64 的 85 个便携组件经静态检查，仍待实际系统复验。

第 127 阶段增加[符号变化计数](../lean4/SIGNS.md)。在包内打开 `Demo.html`，或运行 `Windows\SignChanges.exe --trace +0-++-`。双击 `Win7-Test.cmd` 重建程序并核对 6,561 行结果。

第 126 阶段增加[跨文件编译](../lean4/PAIRS.md)。解压 `LeanAsm-Pairs.zip` 后运行 `Win7-Test.cmd`。在包目录下可直接试用 `Windows\Different.exe 1 2`，输出 1。

第 125 阶段的[结构比较](../tests/v5/CONGRUENCE.md)新增 1,081 条通过记录。解压当期 `LeanAsm-Kernel.zip`，双击 `Win7-Test.cmd` 对照两版的结果。

第 124 阶段的[归约实验](../tests/v5/REDUCTIONS.md)单独提供 `LeanAsm-Kernel.zip`。解压后双击 `Win7-Test.cmd`，对比新旧检查器在同一批模块上的结果。第 123 阶段整合包保留旧版程序和索引。

第 123 阶段把三个从 C 到机器码的例子并入[离线包](DISTRIBUTION.md)。解压后打开 `Start.html`。本机完整版用 `Test-All.cmd` 执行 25 组检查，便携版用 `Win7-Test.cmd` 执行 14 组检查。移动前后可用[汇编校验器](VERIFY.md)读取整个目录或单独检查 EXE 和 DLL。

第 122 阶段增加[逐位加法器](../lean4/FLOW.md)。在 LeanAsm-Add8 包内运行 `Windows\Add8.exe 255 1` 或双击 `Win7-Test.cmd`。使用现代浏览器打开 `Demo.html` 可以查看每一步。

第 121 阶段新增[真实 Mathlib 标量函数](../lean4/SCALAR.md)的离线对照页和独立 PE。解压 `LeanAsm-Mathlib-C.zip`，打开 `Demo.html` 或双击 `Win7-Test.cmd`。在现代 Windows 上用 `Full.cmd` 和第 119 阶段的完整包重做 Lean、C 与两种目标文件。

第 120 阶段新增[直接读取生成的 C](../lean4/FROM-C.md)的汇编程序。解压 `LeanAsm-From-C.zip` 后双击 `Win7-Test.cmd`。脚本重建读取器，比较改动前后的汇编、目标文件和可执行文件。支持 1 至 6 个 UInt64 参数的直线计算。

第 119 阶段的[离线包](DISTRIBUTION.md)把便携工具、定理索引、证明实验和从汇编重建工具的测试合在一起。Windows 7 x64 先用便携版 `Win7-Test.cmd`。现代 Windows 完整版的 `Test-All.cmd` 还会重建 Lean、Lake 和 Elan，编译真实 Lean 模块，对照 Windows 和 Linux 目标文件。

第 118 阶段可用三个随包程序[从汇编重建 Lean、Lake 和 Elan](BOOTSTRAP.md)。在现代 Windows x64 解压 `LeanAsm-Bootstrap.zip` 后双击 `Build.cmd`，完整运行还会编译一个 Lean 示例并核对两版证明。想先验证工具，可执行 `Build.cmd --tools`。Windows 7 x64 请用单独的便携构建。

第 117 阶段的[序关系证明实验](../tests/v5/HISTORY.md)增加 `Nat.le_trans` 和 `Nat.succ_lt_succ` 等 302 个通过项。解压 `LeanAsm-Kernel.zip` 后双击 `Win7-Test.cmd`，用两版手写检查器复验相同的证明分片。另可用[定理查询程序](../tests/export/LOOKUP.md)查看三版离线结果。

第 116 阶段的[纯汇编构建实验](ASSEMBLY-BUILD.md)提供 `LeanAsm-Assembly-Build.zip`。解压后双击 `Win7-Test.cmd`，从 157 个汇编文件重建 38 个程序和 7 个别名，再用新生成的三个工具重复一次。两轮对照和 Lean 示例都通过才会生成 `MATCH.txt`。开发机可用 `--tests --with-linker` 和 `--tests --native-link` 各建一份，核对 GNU 链接和手写链接的结果。

第 115 阶段的[自重建实验](SELF-REBUILD.md)提供 `LeanAsm-Self-Rebuild.zip`。解压后双击 `Win7-Test.cmd`，检查 160 份 Intel 汇编能否还原工具链自己的目标文件。在开发机上使用 `windows/build.py --tests --from-images` 配合 GNU ld 可重建 37 个程序和 7 个别名。

第 114 阶段的[定理对照实验](../tests/v5/ASSOCIATIVE.md)可单独运行。解压 `LeanAsm-Kernel.zip` 后双击 `Win7-Test.cmd`，用两个 x64 程序读取相同的证明分片，检查 `Nat.add_comm` 和共享项。第 114 阶段查询程序可读取新旧两种定理索引。

第 113 阶段的 [Windows 查找工具](../tests/export/LOOKUP.md)单独打包。在 `LeanAsm-Theorems` 中双击 `Find-Theorem.cmd`，查定理、前缀或模块。运行 `lean-module.exe --theorem Theorems.tsv Nat.add_comm` 会列出 `m000300` 和 `Init.Data.Nat.Basic`。静态核验与离线自测见同一目录的 `Win7-PE.txt` 和 `Win7-Test.cmd`。

第 112 阶段的[离线套件](SUITE.md)整合了复合条件编译器、[区间实验](../tests/uint64/window/README.txt)和 125 条定理样例。在现代 Windows 上运行 `Test-All.cmd` 共十七组，在便携包运行 `Win7-Test.cmd` 共八组。Windows 7 x64 仍需实机测试。

第 111 阶段为 UInt64 条件增加 `∧`、`∨`、`¬` 和括号。用[区间示例](../examples/Window.lean)观察跨过零时的短路跳转。解压[离线实验包](../tests/uint64/window/README.txt)后双击 `Test-Window.cmd`，从 COFF 还原汇编，再组装和链接。现代 Windows 完整版另可比较两条经 C 的路线。脚本会在临时目录生成新文件，并测试 32 组输入。

第 110 阶段的[汇编检查器](../tests/v5/SCOPED.md)会核对局部变量的依赖环境。解压[第 110 阶段的离线样例](../tests/v5/EXAMPLES.md)后双击 `Test-Examples.cmd`。预期 103 条通过、22 条暂不支持、0 条拒绝。可以比较 `Scoped.four` 与 `Scoped.farDeep` 的结果。

第 109 阶段把两套[离线包](SUITE.md)的汇编检查器和样例更新到同一个版本。完整版含十五组自测，最后一组比较两种证明的原生编译结果。便携版含七组自测，附 Windows 7 x64 静态检查报告和实机自测脚本。

第 108 阶段的[汇编检查器](../tests/v5/INFERRED.md)能复用封闭表达式的推导结果，按名称查询也使用导入图索引。可以先试 `Shared.depth10`，再核对全部 114 个样例。第 108 阶段包预期 94 条通过，20 条暂不支持，0 条拒绝。

第 107 阶段新增[证明擦除实验](proof-lab/README.txt)和[离线证明样例](../tests/v5/EXAMPLES.md)。前者需要现代 Windows 的完整 LeanAsm 套件，后者自带两个平台的汇编检查器，解压后双击 `Test-Examples.cmd` 即可。

在仓库根目录可用 Python 3.12 制作独立的实验 ZIP。将命令中的套件和工作目录换成本机已有的目录。使用套件副本，工作目录放在套件外。解压后打开 `查看证明和机器码.html`，即可逐条查看函数的五条 x64 指令。

```bat
python -B windows\proof-lab\package.py --kit "D:\Apps\LeanAsm" --scratch "D:\Work" --output "D:\Work\Proof-Lab.zip"
```

第 106 阶段的 [lean-v5-check](../tests/v5/SHARED.md) 在同一次父声明检查中复用已核验的结果。两个平台可以读取同一个 `Shared.olean` 样例和配套的导入分片，预期 12 条通过、1 条超出内核预算。

已有成品包时，参阅[第 109 阶段使用说明](SUITE.md)。完整包双击 `Test-All.cmd`，便携包双击 `Win7-Test.cmd`。也可以先运行 [Compare-Routes.cmd](suite/Compare-Routes.cmd) 比较手写编译器和 Lean 经 C 编译的结果。脚本从解压目录运行，依赖随包提供的程序。

在仓库根目录运行 `python -B windows/module_tools.py --out build\reader --zip build\LeanModule-Windows-x64.zip`，解压后双击 `Win7-Test.cmd`。可用 `lean-module.exe` 读取 Linux 和 Windows 的配套 ZIP。运行 `lean-module.exe --verify-all Example.zip` 可先检查示例的 4 个文件。[命令和安装说明](../tests/export/EXTRACT.md)

本目录把上游汇编移植工程的三个部分编成原生 64 位 Windows 命令，另外提供中文窗口和离线自测。主程序、窗口、自测和 COFF 写入器都用 GNU 汇编实现。Python 负责构建和开发测试。`compare.py` 中的 C 程序只用于调用两条路线生成的函数。

## 用原生 Windows 命令检查 Linux 目标文件

在仓库根目录执行下列命令。构建需要 Python、GNU as 和 MinGW-w64 ld。新生成的独立工具包只依赖 Windows 自带的两个 DLL。

```bat
python -B windows/elf_tools.py --out build\elf --zip build\LeanELF-Windows-x64.zip
build\elf\LeanELF-Windows-x64\Win7-Test.cmd --batch
python -B tests/export/elf_listing_check.py build\elf\LeanELF-Windows-x64\lean-elf.exe
```

可把项目导出的 Linux 目标文件拖到 `Inspect-ELF.cmd`。选择 `--listing` 查看机器码、节偏移和重定位。用 `--recover` 获取可编辑的 Intel 汇编，再用同一个程序生成新的目标文件。完整操作和格式限制见[模块说明](../tests/export/MODULES.md)。静态兼容检查和新版 Windows 上的自测都无法替代 Windows 7 x64 实机测试。

## Lean 模块与缓存检查

第 96 阶段的 `lean-v5-check` 可以把根模块和导入的原始分片写成[一个二进制流](../tests/v5/PACKED_LIBRARY.md)。`--pack-library --lean-path` 负责写出，`--packed-library` 从标准输入复验，不访问 `LEAN_PATH`。请在 cmd 中进行二进制重定向。随包的 `Win7-Test.cmd` 覆盖有效和无效输入。

第 95 阶段支持[小自然数、带数据参数的结构和零字段消去](../tests/v5/SMALL_NAT.md)。打包时传入 `--nat-fixtures`，便携包即可离线检查 13 条由 Lean 4.39 生成的定理。`Win7-Test.cmd` 会核对 12 条通过、1 条超出范围的结果和完整报告。

第 94 阶段的 `bin\lean-v5-check.exe` 能用[诊断选项](../tests/v5/DIAGNOSTICS.md)定位定理检查的停止位置。在含证明样本的便携版中运行 `bin\lean-v5-check.exe --explain examples\v5\RelationForward.olean chained` 可查看未解析的引用。在命令末尾加上 `RelationTests=examples\v5\RelationTests.olean` 后，这条定理应当通过。

只想看已有的目标文件时，可以用 [LeanInspect](INSPECT.md)。将本项目 Lean-Builder 生成的 `.obj` 或 `.o` 拖到独立包里的 `Inspect-Object.cmd`。三份 EXE 即可恢复汇编、重组 COFF、比较并显示带原始字节的指令清单。运行独立包里的 `Win7-Test.cmd` 可用样例检查跳转、重定位、改写保护和逐字节比较。

现代 Windows x64 建议从[离线整合包](COMPLETE.md)开始。完整解压后可双击 `Test-All.cmd`。打开 [Lean-Builder\\LeanAsmStudio.exe](BUILDER.md#在窗口里编译) 可拖入一个 `.lean`、`.c`、`.s`、`.o` 或 `.obj` 文件，选择构建方式，在同一个窗口读源码、汇编和反汇编。也可以把自己的 Lean 文件拖到 `Lean-Builder\Build-File.cmd`，生成 C、汇编、目标文件和本机程序。把同工具链生成的可信 `.o` 或 `.obj` 拖到 [Recover-Object.cmd](Recover-Object.cmd)，可还原汇编并重新组装核对。`Kernel-Replay` 可以用重建的上游内核重新检查证明体。Windows 7 的兼容检查只覆盖其中的 `LeanAsm-Windows-x64` 便携目录。

第 92 阶段的 [Studio 驱动更新](BUILDER.md#与第-91-阶段并排使用)可以与上一版并排放置。默认经目标文件的编译路线增加手写指令清单，窗口中的“反汇编”可查看原始字节和地址。单独使用 `--inspect` 时无需加载 Lean 和 LLVM。

第 91 阶段的[整合包](COMPLETE.md#从已验收的整合包更新)同时带有两套重建工具。最后两组自测从 13,111 份汇编生成十个程序，并将摘要写入两个独立的 `Run-*` 目录。两套链接布局只适用于本版的固定程序。自己的 Lean 源码由窗口调用配套的 Clang 和 LLVM 处理。

在复制压缩包或更换磁盘后，可用单独的 [VerifyAssembly.exe](VERIFY.md) 核对整个 ZIP 或解压目录。参数 `--sources` 只读两套重建工具的汇编输入。

要从汇编重建 Lean 和 Lake，双击 [Lean-Rebuild\Build-Lean.cmd](LEAN-REBUILD.md)。第 89 阶段的[独立包](LINK-SOURCES.md)把 12,120 份模块汇编、174 份内核和程序等汇编、32 份启动及库输入重新组装，再用[内置 x64 汇编链接器](COFF-LINK.md)链接九个程序。用 `LeanRebuild.exe --check` 在内存中检查全部输入，`--inputs` 单独保存 32 个配套文件，`--lean` 只链接 Lean。此组件面向现代 Windows x64。

使用完整包的 [Build-File.cmd](Build-File.cmd) 时，选 **3** 从 Clang 直接编译的 `Direct.obj` 生成可组装的 `Program.s`，再生成并比较 `Program.o`。选 **4** 还会用这个新目标文件生成 `Program.exe`。选 **1** 和 **2** 可查看编译器直接输出的汇编。四种模式和已有目标文件的处理方式见[构建说明](BUILDER.md)。

便携包可以用纯汇编程序完成 `.o → .s → .o`。把 `examples\Demo.o` 拖到 [Object-To-Asm.cmd](Object-To-Asm.cmd)。脚本生成 `Recovered-*.s`，并在内存中重新汇编。看到 `MATCH` 后，可把该文件拖到 [Asm-To-Object.cmd](Asm-To-Object.cmd)，生成 `Rebuilt-*.o`。两个脚本都拒绝覆盖已有文件。命令行可单独运行以下三步。

```bat
bin\lean-object.exe examples\Demo.o restored.s
bin\lean-assemble.exe restored.s rebuilt.o
bin\lean-assemble.exe --check restored.s examples\Demo.o
```

输入限于本项目可信的 Lean-Builder AMD64 COFF 模块和 `lean-object` 还原的规范文本。时间戳写零，比对时只忽略这四个字节。见[格式、上限及批量验证](../tools/RECOVERY.md#windows-便携汇编器)。UInt64 小编译器自己的 `Mix.o` 仍用 `--disassemble-u64-o` 读取。

处理内核、运行时和求解器时，将可信的目标文件拖到 [Object-Image.cmd](Object-Image.cmd)，或运行 `bin\lean-object.exe --image examples\Demo.o fixed.s`。再用 `bin\lean-assemble.exe --check fixed.s examples\Demo.o` 核对包括时间戳的每个字节。改动汇编后可拖到 [Asm-To-Object.cmd](Asm-To-Object.cmd)。详情见[运行时定长文本](../tools/RECOVERY.md#整份运行时目标文件的回编)。

第 88 阶段的便携包另带 `examples\Vector.obj` 和 `examples\Vector.s`。用 `bin\lean-assemble.exe --check examples\Vector.s examples\Vector.obj` 可核对同一组向量及 x87 样例。自测只比较编码，不执行样例，无需 AVX-512。详见[指令与数据范围](../tools/RECOVERY.md#windows-链接依赖的指令和数据)。

需要建库时，把 `examples\Library` 文件夹拖到 [Build-Library.cmd](Build-Library.cmd)。`bin\lean-pack.exe --check examples\Library` 只做内存复核。也可指定新的输出目录，详见[完整输入与复验方法](../tools/PACK.md)。

处理现有 Lean 项目和完整 Mathlib 导入时，可按[第 40 阶段说明](RUNTIME.md)生成现代 Windows x64 离线工具包。它包括通过 C++ 汇编重建的上游 Lean 内核和运行时。需要把单个源文件编成 EXE 时，在旁边解压 [Lean-Builder](BUILDER.md)，使用 `LeanAsmStudio.exe`、`Build-File.cmd` 或命令行 `LeanAsmBuild.exe`。

[从源码重编 SDK](BOOTSTRAP.md)说明如何让汇编链接的编译器在空目录中重建 2,890 个模块，再从新生成的 C 重建汇编、COFF 和编译器。也列出了源构建、缓存文件比较与证明重放的不同结果。

[重建全部模块](BOOTSTRAP.md#重建全部模块)将新 SDK 用于继续编译依赖与 Mathlib。12,120 个模块重新生成的三个 Windows ZIP 与参考版字节相同。[校验结果](../tests/export/REBUILD-RESULTS.json)同时记录 4 个私有缓存的原始差异和逐声明验证。

[从汇编重建 CaDiCaL](SOLVER.md)提供 92 个求解器单元和 8 个链接程序的检查步骤。离线测试和编译测试分别从解释执行和原生程序核对同一组求解结果。

[从汇编重新链接上游 Elan](ELAN.md)说明如何使用整合包中的 `Elan-4.2.4`、复验 28 项离线命令与代理测试。下文的便携版另有手写的 Elan 子集。

[仅用汇编恢复 Elan](ELAN-ASSEMBLY.md)包括 Windows 导入库和参与链接的 Rust 标准库代码。对照包中的 609 个单元都可查看汇编、COFF 及反汇编。

已有本项目的 AMD64 COFF `.o` 时，可直接[从目标文件恢复汇编](../tools/RECOVERY.md)，包括符号和重定位。工具会重新组装并比较新旧目标文件。

要同时重建内核、运行时和求解器，解压单独的 `Windows-Runtime-Images`，把含 `TARGET.txt` 的目录拖到 `Build-Library.cmd`。或执行 `bin\lean-pack.exe --images ..\Windows-Runtime-Images NewSupport`。可先拖入便携包的 `examples\Images`，将生成的 `libImages.a` 与 `examples\ImageExpected.a` 比较。`Win7-Test.cmd` 也会自动比较。见[用汇编重建运行时库](../tools/PACK.md#从运行时汇编直接建库)。

同一脚本也能读取 `examples\Elan`，以及含 `ELAN.tsv` 的 [Elan 完整归档输入](../tools/PACK.md#重建-windows-elan-的链接输入)。`lean-pack` 从 COFF 符号生成 162 份库的目录，不调用 `llvm-ar`。

## 先运行便携包

第 93 阶段的便携编译器支持[二进制、八进制、十进制和十六进制整数](../lean4/UINT64-COMPILER.md#多进制整数)。在便携版根目录运行 `examples\JoinBytes.exe 18 52`，应看到 4660。也可以把 [JoinBytes.lean](../examples/JoinBytes.lean) 拖到 `Build-UInt64.cmd`，比较生成目录里的汇编和目标文件。WinCheck 会重新编译这个例子并核对目标文件，再运行两组输入。

想弄清 Lean 生成 C、汇编和目标文件之间的关系，可以先读 [Lean 编译对照实验](LAB.md)。文中用同一个函数逐条解释两套工具的实际输出。

完整解压 ZIP 到一个较短、可写的本地目录。打开 `LeanAsm.exe` 可以看到 `mix` 和实际生成的汇编。上方的“生成 .o”“生成 .exe”使用 Lean 编辑框。下方的“组装 .o”“链接 .exe”使用汇编编辑框。要检查证明，选择“命题证明”示例，点“载入示例”，再点“检查证明”。详细操作见 [QuickStart.txt](QuickStart.txt)。

试着将下方的 `movabs rax, 0x0000000000000003` 改为 `movabs rax, 0x0000000000000005`。用“链接 .exe”保存新程序，在命令行输入 `7 2` 两个参数应输出 `32`。用上方的“生成 .exe”另存一个程序，同样输入仍输出 `22`。可执行文件必须使用新的名字。窗口不会执行编辑器中的程序。

[桌面编辑逻辑](desktop_assembly.inc)使用固定的子进程命令和匿名管道。打包时以[非交互文件选择器](../tests/uint64/desktop-files.inc)测试中文路径保存、打开、已有文件保护和上述数值结果。发布的 `LeanAsm.exe --smoke` 在显示窗口前直接测试编辑控件、组装、链接、错误输入和两份输出的差异。它随 `Win7-Test.cmd` 运行。

| 入口 | 能力和边界 |
| --- | --- |
| `LeanAsm.exe` | 读取及另存 UTF-8 源码，检查证明，编辑规范汇编，保存 `.s`、`.o` 或独立 `.exe`，从本项目的 `.o` 还原汇编，运行自测。Lean 输入上限为 1 MiB，汇编为 4 MiB。 |
| `bin\lean.exe` | 与原项目相同的命题、依赖类型和 UInt64 子集。不会在失败时调用官方 Lean。 |
| `bin\lean-check.exe`、`lean-core-check.exe`、`lean-u64-compile.exe` | 分开的命题检查、依赖核心检查和汇编生成入口。 |
| `bin\lean-runtime-check.exe` | 自测闭包、引用计数、惰性值及 [UTF-8 字符串](../lean4/string-core.md)。指定 `strings` 单独测试字符串。 |
| `bin\lean-math-check.exe` | 独立核对 12 个来自 Lean 标准库和 Mathlib 的函数。对应源码在 `examples\LeanMath.s` 和 `examples\LeanMathTest.s`。 |
| `bin\lean-cache-check.exe` | 检查固定 Lean 4.19.0 生成的部分闭证明。可显式提供模块，或用 `--lean-path` 读取普通导入。 |
| `bin\mathlib-*.exe` | 配对及自然数运算、LGZ、LTAR、缓存和索引。`selftest.exe` 检查项目的 `Nat.succ_injective` 汇编样本，`export-lean.exe` 导出 Lean 证明。 |
| `elan\elan.exe` | 离线安装、选择、代理和卸载本地工具链。默认示例工具链标记为 `assembly/lean:v4.19.0`，仅包含汇编版 Lean。 |
| `WinCheck.exe`、`Win7-Test.cmd` | 测试当前电脑的实际行为，后者额外保存 Windows 版本和退出码。 |

### 命令行

在解压目录使用 `cmd.exe`。正确的源码检查通常无输出，退出码 0。可用 `echo %errorlevel%` 查看。故意提供的 `Reject.lean` 应返回 1。

```bat
bin\lean.exe --version
bin\lean.exe examples\Proof.lean
bin\lean.exe examples\Reject.lean
bin\lean.exe --compile-u64 examples\Mix.lean > demo.s
bin\lean.exe --compile-u64-o examples\Mix.lean demo.o
bin\lean.exe --disassemble-u64-o demo.o > recovered.s
bin\lean.exe --link-u64-o demo.o linked.exe
bin\lean.exe --compile-u64-exe examples\Mix.lean direct.exe
fc /b direct.exe linked.exe
linked.exe 7 2
fc /b demo.s recovered.s
bin\mathlib-pairing.exe fib 100
bin\mathlib-ltar.exe --lookup examples\Tiny.ltar cacheStageSix
bin\mathlib-olean.exe --term examples\Tiny.olean cacheStageSix
elan\lean.exe +assembly/lean:v4.19.0 --version
WinCheck.exe --batch
```

`linked.exe 7 2` 输出 `22`。要直接组装 `.s`，在便携目录运行 `bin\lean.exe --assemble-u64 examples\Mix.s rebuilt.o`，再用 `fc /b rebuilt.o examples\Mix.o` 检查结果。见[改动汇编的示例](../lean4/UINT64-COMPILER.md#把汇编写回目标文件)。将 `examples\Mix.lean` 或本编译器写出的 `.o`、`.s` 拖到 [Build-UInt64.cmd](Build-UInt64.cmd)，会在新目录中生成 `Program.s` 和 `Program.exe`，`.lean` 或 `.s` 输入还会保留 `Program.o`。脚本只做编译和链接。请仅运行可信程序。生成的 [PE32+](uint64-image.inc) 只调用 6 个系统函数，不依赖 Lean 或 C 运行库。`Win7-Test.cmd` 会重建两个样例，与随包的程序逐字节核对。[命令行约定和支持范围](../lean4/UINT64-COMPILER.md#直接生成可执行程序)包括 0 到 6 个十进制无符号参数，出错返回 2。

在窗口点“反汇编 .o”，选择 `examples\Mix.o`。上方的源文件保持原样，下方显示还原出的汇编。此时点“另存 .s”可保存还原结果。下方的汇编可单独编辑。改动上方源码时，下方保持原样。点“生成汇编”才会更新它。切换输出、载入示例或关闭窗口前，会询问是否放弃未保存的编辑。命令行 `--disassemble-u64-o INPUT` 还接受 `-` 作为重定向的标准输入。该[读取器](../lean4/UINT64-COMPILER.md)只支持本项目直接生成的 AMD64 COFF，其他工具生成的文件可以用 `llvm-objdump -dr` 查看。

`--compile-u64-o INPUT OUTPUT` 接受 `-` 表示标准输入或重定向的二进制输出。指定新文件名时用排他创建，已存在则报错。旧版 PowerShell 可能改变管道编码，建议直接提供输出文件名。`.o` 包含机器码、符号和重定位信息，需链接后调用。公开函数名为 `lean_u64_eval`，调用者按最后一个定义提供 0 至 6 个 `uint64_t` 参数，返回 `uint64_t`。

带有 4.19 样本的发布包还可以检查等式消去和跨模块传递性。

```bat
set "LEAN_PATH=examples"
bin\lean-cache-check.exe examples\RelationTests.olean RelationTests.sameEnd
bin\lean-cache-check.exe examples\RelationForward.olean chained --lean-path
echo %ERRORLEVEL%
```

### 从工具链副本批量生成汇编

如需查看单个模块的指令，或只用现成的汇编输入链接九个程序，见[从汇编重建](../tools/ASSEMBLY.md)。

可选的[批量导出工具](../tools/README.md)能将同一份输入编译成两种目标格式。`--platform windows` 生成 Win64 汇编和 AMD64 COFF。`--platform both` 一并生成 Linux 的 System V 汇编和 ELF64。两种输出按模块归档。先用 `--sample` 检查环境。基础便携包已包含一组来自真实模块的[汇编](lean-math.s)，直接运行 `bin\lean-math-check.exe` 可复验，无需安装 Clang。

[现代 Windows 版本](ASSEMBLY.md)还能从 12,115 个目标组成的静态库链接实际的 Lean 和 Mathlib 程序，包含正确与错误证明测试。该工具依赖现代系统接口，单独构建，不放进 Windows 7 便携包。

## 汇编实现

1. [build.py](build.py) 展开源码中的包含项，转换 ELF 段指令，去掉 ELF 专用元数据，把 Linux 调用点重定向到 [system.s](system.s)。三个前端内部同名的全局符号在可重定位链接后加前缀。生成的 COFF 源码在输出目录的 `obj` 下。
2. `win_start` 从 Windows 的 UTF-16 命令行和环境构造 UTF-8 参数向量。私有汇编函数沿用原来的寄存器约定。系统接口、窗口回调和公开的 UInt64 函数使用 [Windows x64 调用约定](https://learn.microsoft.com/en-us/cpp/build/x64-calling-convention?view=msvc-170)。Windows 下的工具是单线程程序。
3. [files.inc](files.inc)、[directory.inc](directory.inc)、[memory.inc](memory.inc)、[process.inc](process.inc) 实现本仓库用到的文件、目录、映射、互斥和子进程操作。路径使用宽字符 API，控制台和重定向字节流分别处理。没有依赖 WSL、MSYS 或 C 运行库。此层只覆盖本项目使用的操作，权限位、链接、并发和路径边界受 Windows 语义限制。
4. [UInt64 前端](../lean4/uint64-compiler.s) 可以输出 GNU 汇编，或在 Windows 上将同一组已验证的操作交给 [共用 x64 编码器](../lean4/uint64-x64.inc)及 [COFF 写入器](uint64-format.inc)。后者处理立即数、局部变量、前序函数调用及分支修正，写出 `.text`、`.xdata`、`.pdata`、符号和重定位表。导出包装函数保存 RDI、RSI，处理 RCX、RDX、R8、R9 以及第 5、6 个栈参数。展开信息覆盖公开包装函数，私有求值函数沿用原有栈求值设计。
5. [desktop.s](desktop.s) 通过 [runner.inc](runner.inc) 调用本包指定的命令。输入通过临时句柄传递，用完自动关闭并删除。文件保存使用系统对话框。`WinCheck.exe` 逐项核对输出字节及退出码，还链接并执行两段由本项目写出的目标码。

`WinCheck.exe` 为每个子进程预留 180 秒，桌面窗口仍为 30 秒。系统繁忙时，父进程可能在子进程退出很久后才重新得到调度。到达时限时先查看进程状态，若已退出则继续读取管道直至完成核对。只有仍在运行时才会报告 `TIMEOUT`。[回归测试](../tests/export/windows_runner.py)还覆盖 32 位计时器回绕、输出中包含零字节和错误输出。

## 版本隔离

- `bin\lean-v5-check.exe examples\v5\ChoiceProof.olean ChoiceProof.usesPrivate` 重新检查受支持的 4.39 定理。支持显式依赖和 `--lean-path`。仅支持[固定构建的原始模块](../tests/v5/proofs.md)，不接受 v2、`.ltar` 或不完整的分片。
- `bin\mathlib-v5.exe --roots examples\PartExample.olean AssemblyV5.flipEquality` 一次读取[三段缓存](../tests/v5/README.md)，显示声明类别以及类型与证明各自所在分片和偏移。加 `--public` 只打开第一个文件。两种模式均不调用官方 Lean。
- v2 证明检查固定 Lean 4.19.0 的提交 `6caaee842e9495688c1567e78c0e68dbb96942aa` 和 GMP 布局。原 `--term` 和重放命令的限制保持不变。
- `mathlib-olean --v5-info FILE.olean [NAME ...]` 及 `--v5-imports FILE.olean` 只查询指定 4.39 开发构建的公开元数据。[读取器](../mathlib4/olean_v5.inc) 对照版本及提交，支持 `4.39.0-nightly-2026-12-19` 的 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a` 和同一副本部分标准库 `4.39.0-pre` 的 `fed0884904026e1ec30c1dc41ea8f0be88d9ad12`。不读取关联的 `.private` 和 `.server` 部分。
- `stored-*` 表示文件内的记录类别。例如本次样本的 `Set.ext` 源码是定理，公开缓存内的类别为 `stored-axiom`。不能从此标签判断原始证明是否存在或正确。导入清单按序保留重复项，只显示模块路径，不解释可见性和元编程标记。
- 新版完整 `import Mathlib` 示例由独立工具链副本运行，复用了已有缓存。此过程没有从头构建整个 Mathlib。

## Elan 离线使用

[Elan 独立重建包](ELAN-LINK.md)用于现代 Windows x64。双击 `Build-Elan.cmd`，可从 785 份汇编重建库、独立对象和 `elan.exe`。第 90 阶段使用内置手写 x64 链接器，构建完成后在 `Run-*` 中查看 `MATCH.txt`。`Build-Elan.cmd --check` 只做内存检查。[第 78 阶段](ELAN-ASSEMBLY.md#一键重建与独立链接)保留 GNU 参考版本。

没有设置 `ELAN_HOME` 时，便携管理器使用可执行文件所在目录下的 `home`。若手工设置该变量，管理器会依照指定路径工作。请给试验使用独立目录。以下命令仅在当前命令提示符中选取本地位置。预先把可信的官方 Windows 发行包复制为 `dist\leanprover--lean4---v4.19.0.tar.zst`，然后执行。

```bat
set "ELAN_HOME=%CD%\test-home"
set "ELAN_DIST_ARCHIVE_DIR=%CD%\dist"
elan\elan.exe toolchain install 4.19.0
elan\lean.exe +4.19.0 --version
elan\lake.exe +4.19.0 --version
```

管理器可以处理 `.tar`、`.tar.gz` 和 `.tar.zst`。安装会调用已选工具链的版本程序，请使用可信归档。代理本身不含官方 Lake、leanc 或其他工具。符号链接可能需要相应系统权限，遇到旧版系统不支持的新标志时会重试传统形式。示例自测无需创建符号链接。第三方编译器有独立的操作系统需求。

## 从源码构建和验证

开发机使用 Windows x64、64 位 Python 3.11 以上、MinGW-w64 的 GNU binutils、`windres` 使用的预处理器和 Windows 导入库。将 `as.exe`、`ld.exe`、`objcopy.exe`、`nm.exe`、`windres.exe` 以及 `gcc.exe` 所在目录放在当前终端的 PATH 前端。本次使用 GNU binutils 2.47。建议用较短的纯 ASCII 构建路径，部分第三方 binutils 的命令行对中文路径有限制。项目生成的 Windows 程序单独测过中文和空格。

在仓库根目录依次运行。打包目标须为空，ZIP 文件名须为新文件名。

```bat
python -B windows/build.py --tests
python -B windows/check.py
python -B windows/package.py --dest build/LeanAsm-Windows-x64 --zip build/LeanAsm-Windows-x64.zip
python -B windows/check_package.py build/LeanAsm-Windows-x64.zip
python -B windows/audit.py build/LeanAsm-Windows-x64
```

如果已有第 88 阶段的原版便携 ZIP，可以离线复用其中的 Lean 证明样本。打包器先核对完整 ZIP 的 SHA-256，再逐一比对样本源文件，仅读取匹配的 `.lean` 和 `.olean` 系列文件。可执行程序都从本次构建目录取。选用此方式时不要同时传入 `--lean419` 或 `--nightly`。

```bat
python -B windows/package.py --dest build/full/LeanAsm-Windows-x64 --zip build/full.zip --fixtures-from ../Stage88/LeanAsm-Windows-x64.zip
python -B windows/check_package.py build/full.zip
```

第 93 阶段基础包带 47 项自测（包括 Elan 归档及缺少清单的拒绝测试），含 9 项独立程序用例、3 项 UInt64 汇编写回用例、[闭包与惰性求值](../lean4/closure.md)、字符串、两份 UInt64 目标文件还原、COFF 双向转换、整文件回编、静态库索引、拒绝错误输入以及标准库及 Mathlib 的 12 个函数。加入 `--lean419` 生成的 33 个缓存样本后增加 132 项，包含显式映射、自动导入、投影、定义、蕴含字段、自反关系的消去、跨模块传递性和拒绝公理。加入 `--nightly` 的 32 个 v5 证明样本后增加 138 项，含公开、完整和私有声明查询、表达式图遍历、单条与批量证明复核、宇宙层级等价和版本隔离。两套样例都覆盖空命题、单元素命题、异构相等、[双分支样例](../tests/core-check/cache.md#两个构造器的分支)、[见证与依赖字段](../tests/core-check/cache.md#见证与依赖字段)、[可判定命题](../tests/core-check/cache.md#可判定命题)、[空类型与单元素类型](../tests/core-check/cache.md#空类型与单元素类型)、[单个全称证明字段](../tests/core-check/cache.md#单个全称证明字段)、[乘积与提升类型](../tests/core-check/cache.md#乘积与提升类型)、[依赖对与子类型](../tests/core-check/cache.md#依赖对与子类型)、[零与后继](../tests/core-check/cache.md#零与后继)、[可选值、链表与和类型](../tests/core-check/cache.md#可选值、链表与和类型)、[单字段运算与谓词](../tests/core-check/cache.md#单字段运算与谓词)、[双参数单字段结构](../tests/core-check/cache.md#双参数单字段结构)、[三分支枚举与同类型字段](../tests/core-check/cache.md#三分支枚举与同类型字段)和[自然数索引上的证明](../tests/core-check/cache.md#自然数索引上的证明)。第 88 阶段便携包启用了当时的 311 项。第 93 阶段加入 JoinBytes 的一次编译检查和两次运行检查，全包共 314 项。第 94 阶段再加入未解析引用、提供依赖后通过和公理诊断三项，全包共 317 项。`Win7-Test.cmd` 另比较[导入闭包及指定模块清单](../tests/v5/proofs.md#带导入的全库检查)两份报告，预期各有七条定理通过。附加调用示例中的路径均指独立工作区的物理副本，实际运行前根据工作区调整。编译对照直接调用复制来的 `clang.exe`，避免 `leanc` 内嵌的安装路径指向原目录。

附加的[缓存验证套件](../tests/core-check/cache.md)从官方 Lean 4.19 的副本生成缓存，随后在清空 PATH 的子进程中运行。`--save` 可保存跨平台复验用的输入。目标目录应为空。

```powershell
python -B tests/core-check/native.py build/windows/bin/lean-cache-check.exe --lean C:\work\v419\bin\lean.exe --save build\cache-samples
$env:LEAN_PATH = (Resolve-Path build\cache-samples).Path
build\windows\bin\lean-cache-check.exe build\cache-samples\RecordForward.olean throughRecord --lean-path
```

```bat
python -B windows/package.py --dest build/full/LeanAsm-Windows-x64 --zip build/full.zip --lean419 ../v419 --nightly ../dev/tc
python -B windows/compare.py --toolchain ../dev/tc --clang ../dev/clang64 --mathlib ../dev/ml --work ../dev/paired
python -B windows/nightly.py --toolchain ../dev/tc --mathlib ../dev/ml --work ../dev/paired
python -B windows/corpus.py ../corpus
python -B windows/mathlib_check.py --lean419 ../v419 ../corpus
python -B windows/closure_check.py --lean419 ../v419 --runs 3
python -B windows/closure_check.py --lean419 ../v419 --suite string --runs 3
python -B windows/release_check.py ../lean-4.19.0-windows.tar.zst
```

`compare.py` 的输出目录必须为空。`corpus.py` 读取 [13 个已固定归档](../mathlib4/ltar-corpus.sha256)，再从[全库清单](../mathlib4/catalog-full-corpus.tsv)选取六个 Mathlib.Logic 模块。`release_check.py` 核对测试时记录的文件哈希并在临时目录安装、调用及卸载官方发行版。普通打包、运行和测试均不需要访问网络。

## 已完成的验证与未验证项

- Windows 11 x64 上运行了 15 组汇编测试及 18 个预期失败用例，134 个命题和 26 个依赖核心样例，覆盖文件、标准输入、UTF-8 BOM 和 CRLF。
- 新增的[层级对照](../tests/core-check/levels.py)把 5,260 对层级表达式分别交给汇编内核和复制的 Lean 4.39。包括 2,628 对等价和 2,632 对不等价的表达式。
- 3,600 条闭包与惰性值记录及 70,402 条字符串记录和官方 Lean 4.19.0 完全一致。对照脚本需要带头文件的官方工具链副本和 POSIX 线程版本的 MinGW GCC，发布包运行时不需要这些工具。
- 42 个函数分别走 GNU 汇编再组装、原生 COFF 和从 COFF 还原汇编再组装三条路径。每条路径实际调用 2,688 次，均与项目固定摘要一致。两种源码输出方式各拒绝 37 个不支持的程序。目标文件读取器拒绝 72 份损坏样例。4.39 对照程序由 C 直接编成目标文件以及先输出汇编再组装，两次运行的 2,688 个结果也都一致。
- 19 个真实归档共索引 3,544 条声明。133 个恢复文件逐一比对。六个模块中官方 Lean 枚举出的 817 条定理在原始和压缩输入上的判定相同。仅提供单个模块时，现有内核验证通过 4 条，另 813 条涉及外部依赖。显式提供固定的其余九个模块后，六个模块通过 108/817，另有三个 Init 子模块通过 304/795。入口和原始输入样例见[缓存检查](../tests/core-check/cache.md)。程序只对所支持的片段作出判定。
- 新版 Mathlib 根模块的 8,804 条显式导入和两条 Init 记录顺序一致。另有 15 份截断或字段错误样本被拒绝。
- 发布 ZIP 在含有中文和空格的新目录中解压，移除开发工具搜索路径后通过。故意破坏一份示例可使自测失败，另外四个错误的 PE 测试副本也会被静态检查拒绝。
- 独立程序 [lean-object.exe](lean-object.s) 通过 28 份异常输入、中文路径和拒绝覆盖测试。用独立 LLVM 汇编器核对了 12,120 个目标文件和重新链接的 9 个程序，详见[便携版验收记录](../tests/export/PORTABLE-WINDOWS.json)。
- [lean-assemble.exe](lean-assemble.s) 通过编辑、跳转位置重算、时间戳和 38 组非法输入测试。不使用 LLVM 或外部汇编程序，逐个生成 12,120 份目标文件。重新索引和链接后再对比，见[写回复验](../tests/export/ASSEMBLED-WINDOWS.json)。

[静态审核工具](audit.py)核对每个发布 EXE 的 AMD64、PE32+、系统及子系统版本 6.1、NX、动态基址标志及导入表，拒绝未审核符号、序号导入、延迟导入和 CLR 依赖。[API 对照表](win7-apis.tsv)逐个链接到 Microsoft Learn。第 80 阶段便携包的 35 个 EXE 共使用 6 个系统 DLL，直接导入去重后为 72 个。可对照 [PE/COFF 格式](https://learn.microsoft.com/en-us/windows/win32/debug/pe-format)和 [Windows 目标版本](https://learn.microsoft.com/en-us/windows/win32/winprog/using-the-windows-headers)。

**Windows 7 x64 尚未实机验证。** 以上检查不能覆盖系统补丁、实际加载行为、驱动、文件系统、权限或所有执行分支。请在目标机运行 `Win7-Test.cmd`，保留 `WinCheck-OS-*.txt`，再打开窗口检查文件和保存功能。不要把开发机上的新版官方工具链当成 Win7 便携包的一部分。
