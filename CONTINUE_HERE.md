# 接续说明

当前基线是第 173 阶段。先确认工作树和远端 main 是否已有后续提交，保留未发布改动。历史验收保存在 [README](README.md) 各阶段记录中。固定版本与验收范围见[上游清单](verification/inventory/README.md)。

## 第 173 阶段

先看 [C-BODY.md](tools/C-BODY.md) 和 [results.json](tests/body/results.json)。用 `python tests/body/check_kit.py LeanAsm-Body.zip` 核对便携包的 184 个文件及全部查询记录。编译器依赖固定的 Lean 4.39 对象布局，构造对象分配时保留 8 字节大小前缀。35,353 个函数归属静态库，另外 3 个归属 LeanIR 和 Leanc。合入完整运行时后，还需核对映像内的指令、重定位、私有符号和真实输入。按模块与符号联合识别待移植的程序入口。

## 第 172 阶段

完整包、便携包、两套静态库和程序级检查使用 [sdk_results.json](tests/global/sdk_results.json)。先读 [全局对象与完整编译器](lean4/GLOBAL-SDK.md)。核对当前压缩包时执行 `tests/global/verify_sdk.py`，第 171 阶段原始便携包仍使用原来的验证脚本和清单。继续扩展时保留模块的私有数据、初始化回调和原别名，并在真实 Lean 运行时中验证最终映像。

## 第 171 阶段的复验

按[全局对象说明](tools/C-GLOBAL.md)先用 14383、14384 核对两种初始状态，再对照 9301 和 10690 的取地址与读指针。保留第 169 阶段原库。检查新库中的 19,523 个别名与 29 个公开指针、每端的 38,012 处重定位和全部 15,011 个入口。完整程序要分别核对实际链接数量与实际调用数量。接下来复核新库的每个别名及成员，重建 Windows SDK 和 Linux 独立包，再从剩余 174,139 个定义中找下一组可直接处理的函数。

## 第 170 阶段的复验

按[记录核对说明](tools/PROOF-SCAN.md)先核查 `Review.bin` 和 3 个模块中的 56 条真实声明。使用 `tests/v5/scan/verify_history.py` 对照 26 个输入文件。下次更改内核要按模块和声明名与第 164 阶段结果核对，保留严格模式和允许 `propext` 的独立口径。重点检查 7 条历史误拒。继续直接编译 C 时要区分普通全局指针、静态常量的实际存储和延迟初始化对象，核实每个引用的可见性。

## 第 169 阶段的复验

先读[平移函数和完整库](lean4/TRANSLATE.md)，用 `tests/translate/verify_release.py` 复核已有的包。在完整 SDK 中运行 `Test-Translate.cmd --batch`，在 Linux 包中运行 `sh Test.sh --verify`。检查编号 3290 是平移示例多链接的唯一一个闭包包装函数。保留完整库的测试和独立运行时两套记录。下一个编译目标应从尚未直接处理的 189,150 个 C 定义中按名字去重，并检查静态符号的可见性。证明检查器的全库结果需单列严格模式和附加公理。

## 第 168 阶段的复验

从[独立闭包运行时](lean4/BOXED.md)及[固定记录](tests/nativeapply/results.json)开始。复验 3290 和 1516，检查共享闭包在进入回调前释放旧引用。下一步将第 167 阶段的 9,663 个目标实际加入第 166 阶段的两份静态库，分别核对库成员和进入 Mathlib 程序的函数。完整 Lean 运行时与独立测试使用不同的堆，不可交叉释放。保留上一阶段各份结果。

## 第 167 阶段的复验

按[闭包调用说明](tools/C-APPLY.md)核对[实测记录](tests/apply/results.json)。从 3290 和 7480 检查取字段后的所有权与连续调用，分别复核两个平台的 9,663 个入口和链接后的指令。完整运行时实验与 Windows 7 静态自测包分开放。后续应继续把原生闭包调用接到独立汇编运行时，核对 Win64 回调和 4.39 的布局，再扩展其他语法。统计新增函数时排除已有的 328,591 个名字。

## 第 166 阶段的复验

先运行 `python -B tests/init/archive_checks.py`。按[链接说明](tools/C-INIT-LINK.md)对照[归档、可执行程序和运行记录](tests/init/linked.json)，分别复验 Windows 与 Linux。检查 33,854 个替换入口中进入成品的 33,402 个，特别是 Linux 的两个 platform.o 入口。验证新增函数时按名称排除前五批的 318,928 个定义。另行记录真正链接的数量、依赖和运行结果。保留既有工件和未发布改动。

## 第 165 阶段的复验

先读[初始化函数说明](tools/C-INIT.md)，按[固定结果](tests/init/results.json)核对离线包和两个平台的 SHA-256。复验编号 21223 的重复依赖、8612 的长调用链与失败后重入。运行耗时较长的全量检查前先确认没有重复任务。后续接入 Mathlib 原生库时分别记录保留的符号、实际运行的函数、尚需原实现的依赖。证明检查沿用第 164 阶段的独立口径。

## 第 164 阶段的复验

按[深度检查说明](tools/DEPTH.md)构建 `lean-v5-depth`。先复验 `Depth.bind207`、`Depth.bind208` 的边界，再对照[固定结果](tests/v5/saturated/results.json)核查 3 条真实定理。单槽构建对第三条仍报告 `inductive Set`。全库扫描须核对输入摘要、两种策略及打包输入，保留旧版本拒绝记录。C 代码生成沿用第 163 阶段的独立统计。

## 第 163 阶段的复验

按[说明](tools/C-MIX.md)构建 `lean-c-mix`，对照[运行记录](tests/mix/results.json)。从编号 56453 查看先取出 USize 再释放的调用，从编号 35636 下钻到实际构造器。当前语料仍有 232,673 个 C 定义未直接编译。检查新路径时应同时核对目标 ABI、所有权和运行时配置。证明检查器的全库测试与本阶段的代码生成独立。

## 第 162 阶段的复验

按[构建说明](tools/C-MAKE.md)在两个宿主上构建 `lean-c-make`。使用 [results.json](tests/make/results.json) 对照 22 批结果及两个平台的摘要，保留旧输入，使用新的输出路径。本阶段覆盖 2,000 个模块中的 10,758 个函数，包括 8,557 个 Mathlib 函数。与前面各阶段的函数按索引去重，累计 227,818 个。对象分配依赖本次固定的非 mimalloc 运行库布局。

## 第 161 阶段的复验

按[构建说明](tools/C-CALL.md)在两个宿主上构建 `lean-c-call`。使用 [results.json](tests/call/results.json) 对照 390 批结果及两个平台的摘要，保留旧输入，使用新的输出路径。本阶段覆盖 6,924 个模块中的 199,504 个函数，包括 84,883 个 Mathlib 函数。与前面各阶段的函数按索引去重，累计 217,060 个。

## 第 160 阶段的复验

按[构建说明](tools/C-LEAF.md)在两个宿主上构建 `lean-c-leaf`。使用 [results.json](tests/leaf/results.json) 对照 35 批结果及两个平台的摘要，保留旧输入，使用新的输出路径。本阶段覆盖 2,876 个模块中的 17,556 个函数，包括 13,936 个 Mathlib 函数。

## 第 159 阶段的复验

按[构建说明](tools/DEFAULTS.md)重建 `lean-v5-defaults`，保留旧版 `lean-v5-rules` 作对照。Default.lean 中的 21 条定理，上一版通过 2 条，本版通过 21 条。两种公理策略各复验 100 个变异样本。离线包在 Windows 和 Linux 各应有 10 行 PASS，另核对 [fixture.json](tests/v5/defaults/fixture.json) 中的摘要。对比全库数据时必须保留预置信任的数据范围。

## 第 158 阶段的复验

按[构建说明](tools/ELIMINATION.md)重建 `lean-v5-rules`，保留旧版 `lean-v5-records` 作对照。Rules.lean 中的 23 条定理，上一版通过 5 条，本版通过 23 条。两种公理策略各复验 89 个变异样本。离线包在 Windows 和 Linux 各应有 8 行 PASS，另核对 [fixture.json](tests/v5/rules/fixture.json) 中的摘要。

## 第 157 阶段的复验

按[构建说明](tools/STRUCTURE.md)重建 `lean-v5-records`，保留旧版 `lean-v5-share` 作对照。Telescope.lean 中的 29 条定理，上一版通过 1 条，本版通过 29 条。两种公理策略各复验 72 个变异样本。离线包在 Windows 和 Linux 各应有 7 行 PASS，另核对 [fixture.json](tests/v5/records/fixture.json) 中的摘要。

## 第 156 阶段的复验

1. 参照[构建说明](tools/ELAN-ELF.md)，分别运行 `make -C linux -j2 test-elan-elf` 和 [Windows 构建程序](windows/build_elan_elf.py)。用两个离线包核对[验收数据](tests/elanelf/results.json)，每端每包应有五行 PASS。完整包生成的 ELF 必须与 GNU 链接结果逐字节一致。保留原输入和旧报告，每次使用新的输出目录。
2. 手写链接器使用核定的 Elan 4.2.4 布局。改动上游版本、归档或重定位时，先独立核对新旧对象、执行区和动态表，再更新布局摘要。复验 Elan 的离线选择、类型错误、证明替换和 264 项 Mathlib 结果。Windows 7 实机测试、在线安装和通用链接仍待单独验收。
3. 下一步从[共享证明检查器](tools/SHARING.md)的真实未支持记录扩展归纳声明。按结构检查类型、构造器及允许使用的投影或消去规则，分开报告严格、有条件和未支持。继续保留原检查器和既有的 27,950 条通过记录。

## 第 155 阶段的复验

1. 参照[复验说明](tools/SHARING.md)重建共享检查器，核对[报告摘要](tests/v5/sharing/results.json)。使用新的输出目录，分别比较严格、依赖 propext 和未支持的记录。独立包两端应有七项 PASS。
2. 运行 [verify_sharing.py](tests/v5/verify_sharing.py)，用第 138 阶段的两个旧报告核对增量。保留全部 27,950 项公理依赖对照和 282 项独立进程结果。改动共享范围时重跑 17 组变异、单槽、单桶、刚性参数和声明历史测试。
3. Linux 端进一步覆盖上游 Elan 的 Rust 对象和归档成员。对照 GNU 指令边界、库索引和最终程序，保留已验证的 Windows Elan 路线。证明检查器仍需扩展归纳类型支持。两项工作分别验收。

## 第 154 阶段的复验

1. 对照[验收记录](tests/gui/results.json)和[构建说明](tools/GUI-REBUILD.md)核对两个包。独立包运行 Win7-Test.cmd、Build-Modern.cmd、Build-Custom.cmd 和 sh Linux.sh --custom。完整包运行 Test.cmd、Elan 与 Lean 的离线自测。只用新输出目录。
2. 检查两个窗口的 COFF 和 ELF 示例、拖放与指令预览。用 [compare_title.py](tests/gui/compare_title.py) 检查固定标题样例。Win7-Test.cmd 仍需在 Windows 7 SP1 x64 环境执行，完整开发包只面向现代 Windows。
3. 下一步按[内核基线](tests/v5/PROPEXT.md)扩展表达式检查。分别统计严格通过、有条件通过和未支持，确保验证节点的共享不会跳过作用域、祖先、参数和内核检查。保留原验证器和既有报告。

## 第 153 阶段的复验

1. 按[构建说明](tools/FIELD-VIEW.md)核对[本阶段数据](tests/fieldview/results.json)。开发包运行 Test.cmd。Win7-Test.cmd 只在独立查看包中用于目标机复验。两个浏览包各有 Index.html，解压后可直接核对清单。
2. Linux 补充包需要第 152 阶段的程序和对应的系统根目录。给 leanc 指定外部 LEAN_CC，给分步编译启用 compiler.postponeCompile。检查五行 PASS，特别是不同类型的证明被内核拒绝和三份 ELF 对象一致。
3. 下一步继续扩展手写链接器。先验证窗口资源节、多系统库导入、GUI 子系统和签入的程序摘要，保留第 153 阶段的基线。检查窗口打开 COFF 与 ELF 时的指令预览。更大范围的内核等价性还需单独验证。

## 第 152 阶段的复验

1. 对照[验收记录](tests/fieldlink/results.json)，按[说明](tools/FIELD-LINK.md)在独立目录构建。Windows 检查 Boot 下的 MATCH.txt 和两代工具。Linux 检查七项摘要、264 组输出以及正确和错误证明。Windows 7 SP1 x64 还要用真实系统复验。
2. 对照[单字节实验](tests/fieldlink/branch/README.txt)，确认两个平台的退出码为 150 和 40。核对 Windows 可执行文件的 PE 校验和与独立代码变动。
3. 下一步把字段汇编接入离线编译窗口。从新的 Mathlib 示例生成 C、编译器汇编和目标文件还原的汇编，并将同一批对象的文件偏移、机器码和指令并排核对。保留现有程序和模块数据。

## 第 151 阶段的复验

1. 按[复建说明](tools/FIELDS.md)核对[两套包的摘要](tests/payload/results.json)。在新目录运行 Win7-Test.cmd 和 sh Linux.sh。Windows 7 SP1 x64 只有静态检查结果，保留在目标机复验的入口。
2. 检查 Modules/07355.s 和 Frames.html 的五个序言。用 stack_frames.py 复算 505,359 个函数范围。111 个零偏移项和 7 个依赖入口寄存器的项仍未能逐条解释。两个系统的全部 .o 摘要清单应与第 150 阶段相同。
3. 下一步把 .field64 接入完整链接流程。Windows 要连同 32 份依赖重建并复核两代工具、Lean、Lake 和 Elan。Linux 要核对七个程序与实际证明样例。保留各阶段格式、工具、输出和基准清单。

## 第 150 阶段的复验

1. 对照[两套包的校验值](tests/tables/results.json)和[重建步骤](tools/TABLES.md)，在新目录运行 Win7-Test.cmd 和 sh Linux.sh，核对 8 个 Windows 与 7 个 Linux 样例。Windows 7 x64 仍待目标机验收。
2. 在索引中分别查找编号 07355，核对两个系统的 .o 和 .s 摘要。先用 table_restore.py 的 --only 选中 Mathlib.Data.Bool.Basic，再从完整包独立还原两套对象，核对各自的清单。恢复时只检查和补齐原有输出。
3. 下一步拆解 93,726,407 个非执行节数据字节和 4,576,608 个间隙字节。重点核对 Windows 函数展开表、两边的 .llvm_addrsig 和 ELF 节组。保留本阶段的工具、文本和 189 批结果以便逐字节对照。

## 第 149 阶段的复验

1. 按[双平台说明](linux/SYMBOL.md)与[验收表](tests/symbols/results.json)核对 LeanAsm-Symbols-Full.zip。先运行 Win7-Test.cmd，再在 Linux x86-64 运行 sh Linux.sh。保留原有结果。Win7 SP1 x64 只有静态检查结果。
2. 在 Index.html 里切换系统、符号定义和三个布尔输入。将新输出与 expected.json 核对，确认函数目标文件恰有两个字节变化，调用者和函数体未变，掩码为 150 和 232。
3. 下一步保留 .typed64，另行表示文件头、节表、字符串表和非执行数据。以 29,004 个普通对象为基线继续跨系统逐项比较。10,371 个短导入成员沿用第 148 阶段专用指令。

## 第 148 阶段的复验

1. 按[链接库说明](windows/LIBRARY.md)核对[三份本地压缩包](tests/libraries/results.json)。旧版的复验步骤和文件均保留。先测两个宿主的 32 份依赖，再复验 Windows 两代工具、九个 Lean 程序与 Elan。Win7 x64 仍需在目标系统运行小包。
2. 从 MEMBERS.tsv 的 crt2.o 对照 .reloc64、指令注释和重定位表。确认 14,001 个成员与原始库一一对应。第 147 阶段的 .image64 和 .data64 库输入应被新驱动拒绝。
3. 下一步为普通 COFF 和 ELF 对象的符号表和辅助记录增加可回装的字段。保留字符串表共享后缀、原顺序及辅助槽位。先按目标逐个对照，再纳入实际链接，自始至终保留旧格式的可执行工具。

## 第 147 阶段的复验

1. 先按[双平台说明](tools/REPACK.md)检查 Windows 小包与 Linux 小包，确认两个目录的 28 个模块、三个压缩节启动对象、两次导出的清单。完整 Windows 包核对两代工具、25 个 Lean 结果和 179 个 Elan 结果。两份程序使用了不同的证明项，公开模块、C、IR 与检查表一致，私有和编辑器分片发生变化。
2. 完整 Linux 包从两个宿主重复生成七个程序，按[验收表](tests/repack/results.json)逐一校验。在有匹配动态库的环境中再用 Smoke.sh 检查 Lean、Lake 和 Everything。Windows 7 x64 仍待在独立目标系统运行。
3. 下一步检查 [32 个 Windows 链接输入](windows/LINK-SOURCES.md)。把归档内的代码和数据对象也接入 .reloc64，保留短导入对象，检查大于普通上限的 ICU 单元。用原有 32 份输入和九个程序作完整对照，保留旧版工具和清单。

## 第 146 阶段的复验

1. 按[重定位说明](linux/RELOC.md)在两个宿主复验 lean-reloc。检查八个有效样本和每端 87 项拒绝，保留 COFF 大表和逆序记录。用脚本从真实目标文件独立解析表和名称，再比较 .image64 的代码段。全量统计与 46 份跨宿主样本分开。
2. 按[离线说明](tests/reloc/README.txt)复验工具、调用示例及返回值 150 和 232。打开函数查询页，核对 24,246 对片段与真实 .o 的位置和长度。继续区分已执行的样本与仅提取的函数。Windows 7 x64 等待独立验证。
3. 下一步把 .reloc64 接入[双平台建库](tools/FIXED.md)。从两份完整库重新导出，重建库、运行时支持与 Elan 的输入文件。保留旧版工具和已有记录，检查原始目录没有被改动。

## 第 145 阶段的复验

1. 按[函数提取说明](linux/SLICE.md)重建 Windows 与 Linux 的 lean-slice，运行边界与拒绝测试。GCC 的 16 个目标文件与 Clang 的两个原始样本都要整文件核对。保留默认栈保护。对比来自同一目录的输入，GCC 在未优化时可将头文件路径写入对象。
2. 核对[样本清单](tests/slice/expected.json)。两个平台的独立自测先重建工具，再按名称取出函数。十个已验证的程序各运行八种输入，预期返回 150。零重定位本身不能证明片段可独立执行。Windows 7 x64 仍待目标系统验证。
3. 后续可在完整的 12,120 对 Lean 模块上检验提取范围，分开统计确切边界、含重定位的函数和需要额外依赖检查的代码。Elan 的 Rust 对象、运行时与这些 Lean 模块分开统计。保留完整模块、原始编译器输出和已有离线程序。继续减少链接时的固定参考数据。

## 第 144 阶段的复验

1. 按[固定布局链接](linux/PIE.md)重建两个宿主工具。小包复验同一符号的直接地址和 GOT 槽、线程变量、11 条重定位及 8 次三元异或，保留拒绝测试。Windows 7 x64 在目标系统上运行 Win7-Test.cmd。
2. 使用独立目录运行两端的 Full，核对所有模块、运行支持和 7 个成品的[摘要](tests/pie/results.json)。布局由 LLVM 开发对照产生，保留非执行部分和绑定。运行成品要另备 musl、共享库、模块产物和外部 C 编译器，按 [SDK 脚本](tests/pie/sdk.sh)复测。
3. 下一步复验 GNU GCC 经 leanc 生成的目标。先覆盖默认设置下编译的 Rebuilt.c 中 FS 段寄存器相对的 SUB，再扩展至 Windows 和 Linux 两个平台的 Mathlib.Data.Bool.Basic。保留原始编译参数、栈保护指令和完整的目标文件比对。继续减少固定链接对参考数据的依赖。

## 第 143 阶段的复验

1. 先看[Windows 离线包说明](windows/DISTRIBUTION.md)和[独立校验器](windows/VERIFY.md)。核对两份顶层清单与 ZIP，便携包运行 `Win7-Test.cmd --batch`，完整版运行 `Test-All.cmd --batch`。完整版包含便携测试，合计 50 组。Windows 7 x64 仍待目标机验证。
2. 复验 `Bool-Test.cmd` 和 `Bool-Compile.cmd`。两种平台的调用程序都要从实际恢复的指令重建，Windows 返回掩码 150，Linux 在 Windows 本机做哈希对照。保留内核历史样例与第 138 阶段桌面程序的区别。可用独立校验器单独核对编译后模块和库。
3. 后续可把 7 个 Linux 上游动态程序纳入汇编链接。继续用独立的 LLVM 输出与 Linux 上的实际运行结果验证，说明固定布局所需的元数据以及仍依赖外部工具的步骤。

## 第 142 阶段的复验

1. 阅读[双平台建库和全量实测](tools/FIXED.md)，先跑 Windows 和 Linux 的小包，检查各自重建的新工具、14 加 14 份样本和预期拒绝。用独立节表和符号解析器检查两平台的完整库。
2. Windows 完整包需在现代 Windows 上运行 Build.cmd。核对两轮 42 个对象和 7 个工具、9 个 Lean 系程序、Elan 以及两份正确证明和一份错误证明。Windows 7 x64 只做了小包的静态检查，需独立运行自测。
3. Linux 完整模块库和运行时可由任一宿主的汇编程序重建。目前 7 个 Linux 动态程序的最后链接步骤仍用 LLVM 和 Alpine 输入。后续可将这些程序接入汇编链接器，保持原程序、运行时测试和全库输入独立对照。继续扩大手写证明内核或专用编译器覆盖时，单独统计新支持、未支持及预期拒绝的样本。

## 第 141 阶段的复验

1. 先读[双平台 ELF 重建](linux/ELF-LINK.md)与[链接清单](linux/elf-plan.txt)。Linux 的 `test-elf-link` 目标校验 177 个原始对象、2 份归档和 38 个程序。保留 GNU ld -r 生成的三份对照，检查直接组链接与它们得到相同的文件。
2. Windows 上运行 `Win7-Test.cmd`，核对两轮各 236 个输出。将 Second 交给 Linux.sh 核对 224 个共享产物。Windows 7 x64 需要独立实机复验。
3. 继续把新的程序纳入相应平台的便携套件。固定格式的 .image64 回装与可自由修改的汇编源有不同的验证目标。扩大编译器或内核覆盖时，继续使用官方 Lean 或 GNU 工具建立独立对照。

## 第 140 阶段的复验

1. 阅读[原始模块引用](lean4/EDGES.md)。在 Windows 和 Linux 的独立包里从 18 份模块文件重建图，核对 4,504 个声明和 662 条定理。检查从汇编重组的两个工具和未改动的 mathlib-v5 目标。
2. 对照同版本官方工具链的 7 组导入清单、依赖图和公理摘要。用 [Refs.lean](tests/edges/Refs.lean) 单独核对类型、正文和构造函数的引用。保留对照生成器及其结果，不能把无可达公理直接归为内核验证通过。
3. 下一步继续扩大独立汇编编译器或内核覆盖，并把已通过复验的新工具接入 Windows 与 Linux 各自的入口。Windows 7 x64 仍只做了静态检查，待目标机运行自测。

## 第 139 阶段的复验

1. 先看[公理依赖](lean4/AXIOMS.md)与[独立包说明](tests/axioms/Guide.txt)。Windows 运行 Win7-Test.cmd，Linux 运行 sh Test-Axioms.sh。比较七个摘要，重组程序并追踪 Nat.exists_infinite_primes 的引用。
2. 保留模块名、定理名和导入组。仔细对照 List.zipWith.eq_def 的几份证明，以及 List.zipWith.eq_2 在 Mathlib 和 Lake 两组中的结果。图遍历、引用路径和证明类型检查是三项不同的工作。
3. 下一步可直接从 v5 私有模块用汇编读取声明引用，保留 Lean 导出的直接边和官方公理集合用于逐项对照。继续保留两端独立构建入口，Windows 7 x64 仍需实机验证。

## 第 138 阶段的复验

1. 先读[同一命题的两种证明](tests/v5/PROPEXT.md)。重跑 Windows 或 Linux 独立小包，比较同一命题在两种实现中的退出码和官方公理报告。检查双平台目标文件和还原汇编。
2. 默认模式保留严格检查。不要把 `conditional-propext` 并入 `checked`。保留 12,120 个模块中有相同定理名的不同记录。正式 Windows 与 Linux 包的入口继续分开维护。
3. [依赖导出工具](tests/v5/AxiomEdges.lean)已经保留直接引用和逐条结果。后续可用汇编独立计算全部公理依赖，特别要处理循环引用、同名声明和未支持证明。

## 第 137 阶段的复验

1. 看 [Windows 发行说明](windows/DISTRIBUTION.md)和[校验器说明](windows/VERIFY.md)。Start.html 是相对路径导航。选择对应平台的解压目录，运行 Win7-Test.cmd 或 Test-All.cmd，检查新目录里的 Report.txt。
2. 第 137 阶段便携包有 2,251 个文件，完整版有 90,448 个，均含顶层清单。校验器的五种分类检查和完整目录检查都应对照发布清单。Linux 目标的生成与运行另见[合并程序说明](lean4/SHELF.md)。
3. 现代 Windows 上的通过记录不能替代 Windows 7 x64 实机验证。保留这一限制。可继续扩大独立内核和汇编编译器的范围，按新样本、旧样本、拒绝样本分开复验。

## 第 136 阶段的复验

1. 依照[合并程序说明](lean4/SHELF.md)重建两端的大组链接器和 Lean216，先检查 212 项内置示例，再与原 C 对照。单独验证第 3 项和三个无合法值的入口。
2. 对照各端从汇编重组的文件和 GNU 链接输出，检查非零限制、参数宽度与整批拒绝。使用独立包的 Index.html 查看完整执行轨迹。
3. 后续可将 129 至 136 阶段的工具统一纳入 Windows 套件，并对两套离线自测和旧工具复测。Windows 7 x64 的实机测试仍然空缺。

## 第 135 阶段的复验

1. 按[外部调用说明](lean4/EXTERN.md)在任一平台生成两套目标，核对重组、名称边界以及实际运行时依赖。不要将三个拦截用的进程退出码解释为 Lean 函数值。
2. 比较 63 字节和 4031 字节两个 Windows 构建，复核 507 个长符号测试程序。用原始 Lean 和五份重建的 C 确认运行范围。
3. 下一步可汇总 216 个入口的双平台产物和工具，并更新 Windows 完整包和便携版。注意保留两个非零前提和四个外部调用，避免把局部的函数清单当作全库原生替换。

## 第 134 阶段的复验

1. 按[专用编译器说明](lean4/CLOSED.md)构建两个目标，核对 54 组变体和三个完整模块。检查命令行用的标签顺序，负、零、正对应 1、0、2。
2. 固定 216 个标量导出中已有 212 个可以独立执行，其中 2 个要求输入的字非零。保留 4 项单独验收。Cache.IO.isMathlibRoot 调用文件系统，另外 3 项直接调用不可达分支的运行时函数，不能给这些分支指定虚构的返回值。
3. 后续可在 Windows 套件中收录新工具，并保留现代 Windows 完整测试与 Windows 7 x64 便携自测之间的区别。

## 第 133 阶段的复验

1. 从[函数查看器说明](tools/FUNCTIONS.md)中的小样版命令开始。两平台各 7 个完整模块，624 对符号。搜索 `Bool.xor3`，核对第一个字节及两种汇编，保存完整 .s 后重组。
2. 去掉两个 `--demo` 并使用新的输出目录。全量验收需要 24,240 份目标和归档汇编都相同。按第 132 阶段两张表的字节偏移取出记录，不要修改换行符。
3. 下一轮可把新增工具加入 Windows 套件，并继续处理闭包和字符串以扩大专用 C 编译器的适用范围。对于依赖文件系统与无可达输入的函数应分别检查，不能用固定常量替代运行时行为。

## 第 132 阶段的复验

1. 按[函数字节说明](lean4/SPAN.md)在两平台重建可选工具和运行边界测试。Windows 的两份汇编可以用项目自己的工具再组装、链接。
2. 从相同的 12,120 对模块重建索引，检查两种宿主工具的输出相同。用 `Mathlib.Data.Bool.Basic` 与 `lp_mathlib_Bool_xor3` 验证 C 第 76 行，COFF 和 ELF 的文件偏移分别为 1631 和 208。
3. 以后可把每个模块的原始 Lean、C、编译器汇编和逐指令字节接入同一个离线查看器。注意同名命令入口不能跨模块合并。标量样本仍为 210 / 216。

## 第 131 阶段的复验

1. 按[字符检查说明](lean4/CHARS.md)在两平台分别重建，核对 4 组字符集合与每种输出的 28 项拒绝。原始输入共有 1,461 个清单内字符。不要把合法的 Unicode 标量范围与 C 的完整 UInt32 参数域混用。
2. 核对完整模块的两条汇编路径和四个独立的目标文件，再核对文件扫描器与 Lean 穷举结果。附带的网页用同一份 Lean 结果，自身不运行汇编。
3. 余下六项包括文件系统查询、闭包调用、字符串成员判断及三项不可达路径。不可达项需保留语义，不应补造正常返回值。内核的归纳类型支持也仍有独立缺口。

## 第 130 阶段的复验

1. 读[尾零计数](lean4/CTZ.md)，在 Windows 与 Linux 上分别重建 `lean-c-ctz`。核对 16 个正确循环、192 个结果和每种模式 64 个拒绝用例。原始 C 在零输入不终止，必须先按宽度截断并排除零。
2. 重跑 Lean 证明和六个离线证书。核对 576 项机器码结果与完整模块的两种对象格式。测试应包括错误证书、替换对象及错误答案。
3. 余下 9 项里有 3 项属于不可达路径，不能为它们编造正常返回值。后续优先核对字符集合、闭包和内核的常见限制。对字符集合需要区分完整 UInt32 参数和合法 Lean 字符。

## 第 129 阶段的复验

1. 按[小自然数说明](lean4/TAGS.md)在两个平台重建编译器。验证 13 种正确输入结构和 39 种错误结构，再核对原始 Mathlib C 与编译后的标量函数。检查 `CastMode_toNat` 只能在内部调用。
2. 核对第 128 阶段完整工具链中的六个模块编译产物与新编译结果相同，再用完整库运行 `Oracle.lean`。不要把只有单个模块的临时目录放到完整 SDK 前面，避免遮住同名空间中的其他依赖。
3. 其余 11 个标量样本里，优先验证 Batteries 两个尾递归辅助函数。它们要求移位前的数非零。更宽的输入先截到 32 位或 64 位再判断。原函数不能用于零输入测试。

## 第 128 阶段的复验

1. 用[汇编校验器](windows/VERIFY.md)核对第 128 阶段两个发布 ZIP 和解压目录。检查程序、汇编与目标文件时分别用 `--programs`、`--sources`、`--objects`。默认模式检查全部列出的文件。用[离线工具](windows/DISTRIBUTION.md)运行 16 组便携和包含便携在内的 29 组完整自测。
2. 样例兼容检查要同时更换 Windows 和 Linux 的检查器，并用同一组 .olean 重新生成报告。`Scoped.far` 已通过，`Scoped.farDeep` 仍为 `kernel-limit`。用 `tests/v5/pack_examples.py` 和两端脚本复核。历史第 110 阶段的总数仍为 103 和 22。
3. 后续关注四类限制，包括小自然数辅助函数、带前提的尾递归、对象与闭包，以及全库仍暂不支持的 570,727 条记录。按原始函数的输入域编写正例，并保留错误来源、错误类型和不终止输入的拒绝测试。

## 第 127 阶段的复验

1. 按[符号变化计数说明](lean4/SIGNS.md)在 Windows 和 Linux 检查原始 C 目标、汇编程序和 Lean 参考表，再运行两份离线自测。Windows 7 x64 仍待实机验证。
2. 当提取完整 COFF 的单个函数时，验证重定位的目标符号和指令。已有两个错误符号编号的回归样本。保留拒绝测试。
3. 可在限定的 216 个函数中检查 Batteries 两个尾递归函数的循环输入域。特别留意零输入不能直接在原函数上运行。

## 第 126 阶段的复验

1. 先按[跨文件调用说明](lean4/PAIRS.md)检查两个平台的四例。解压实验包，在 Windows 上运行 `Win7-Test.cmd`，Linux 上运行 `sh Test-Pairs.sh`。Windows 7 x64 尚待实机验证。
2. 在完整工具链副本上执行 `Full.cmd`，复核四个完整模块的 C 和八份目标。运行 216 行标量清单，核对 204 个通过项与剩下的 12 行。
3. 两个符号谓词可以组合为按顺序统计相邻非零符号变化的例子。使用上游 Lean 计算作对照。后续处理尾递归时先确认输入域和终止条件。

## 第 125 阶段的复验

1. 在 [结构比较](tests/v5/CONGRUENCE.md)中对照 `Nat.succ_mul`，运行七项错误证明替换及三个 UInt 深度回归。Windows 7 x64 仍需实机检查。
2. 复核 [1,081 条增量](tests/v5/CONGRUENCE.tsv)和 15,077 条通过记录，确认两种读取方式输出相同。保留五份[定理索引](tests/export/LOOKUP.md)对应的历史结果。
3. `Nat.sub_le_sub_iff_right` 仍在检查引用时触及限制。C 读取器仍有跨编译单元调用的缺口，可用 [Mathlib 标量样本](lean4/SCALAR.md)核对调用方与定义方的签名。

## 第 124 阶段的复验

1. 按[归约实验](tests/v5/REDUCTIONS.md)在两平台比较四组模块，复验 33 项错误证明替换。Windows 7 x64 尚待目标机自测。
2. 逐条复查 [257 条增量](tests/v5/REDUCTIONS.tsv)，再比对直接读取和打包读取的完整报告，确认旧版所有通过项保留。更新索引时保留历史快照。
3. `Nat.succ_mul` 在这版仍达到内核访问上限。继续时可先核对尚未归约的表达式是否已具有完全相同的结构，再检查同形、异形和同一哈希位置的反例。

## 第 123 阶段的复验

1. 按[发布说明](windows/DISTRIBUTION.md)核对两份 ZIP 与各自清单，运行 14 组便携和 25 组完整自测。保留每次新生成的报告。Windows 7 x64 需另行实测便携版。
2. 按[校验器说明](windows/VERIFY.md)复验清单与 EXE、DLL 的选择范围。使用三件工具和两份汇编重建校验器，再对比原件及检查报告。
3. 集成包锁定第 117 阶段的证明检查结果。更改内核时单独复核每条声明、替换错误证明，并将新版结果与旧快照分开保存。

## 第 122 阶段的复验

1. 按[逐位加法例子](lean4/FLOW.md)在 Windows 和 Linux 分别运行自测，核对所有输入、两份原始程序和重建结果。确认调换两个对象时程序检测出错误。Windows 7 x64 仍待实机验证。
2. 运行 `check_scalar.py --flow` 和 `check_library.py --flow` 的完整命令，确认旧选项与 7 个新增导出各自的行为。
3. 未覆盖的 16 项有跨模块调用、异常和循环。继续时先核对每个外部定义的参数和结果类型，保留原模块中的调用语义与拒绝测试。

## 第 121 阶段的复验

1. 参照[标量编译和链接](lean4/SCALAR.md)，先在 Windows 运行便携自测与完整模块复验，再在 Linux 重建入口、六份对象和 ELF。核对 256 行原始输出，以及 GNU 和手写链接器生成的程序。Windows 7 x64 仍待目标环境验证。
2. 运行[库样本](tests/uint64/scalar/check_library.py)和分支边界测试，保留原有 193 个通过项和 23 个反例。新增覆盖时单独核对原 C 函数体及其依赖。
3. 下一步可先处理 9 个使用跳转的例子。检查跳转目标、变量生命周期、栈深和不可达路径。其余依赖外部调用或异常分支的例子仍需原运行时语义。

## 第 120 阶段的复验

1. 按[从 C 编译](lean4/FROM-C.md)在 Windows 重新生成 C 和参考答案，用 GNU 与手写链接器比较三个目标文件和最终 PE。Linux 上用同一份样例独立构建，核对 832 组结果、75 个反例及原有编译器测试。
2. 用 `LeanAsm-From-C.zip` 分别运行 `Win7-Test.cmd` 和 `sh Test-C.sh`。验证乘数由 3 改为 5 时，结果从 22 变成 32。Windows 7 x64 仍待目标机运行。
3. 扩展前先检查真实 Mathlib 生成的函数签名和控制流，保留反例和独立的官方参考值。不要把一段可执行的机器码视为定理验证结果。

## 第 119 阶段的复验

1. 核对[两套 Windows 发行包](windows/DISTRIBUTION.md)所有输入摘要，分别生成便携和完整包。确认 50 个便携程序通过静态审查。Windows 7 x64 仍待实际系统验证。
2. 解压到两个新目录。仅用系统 PATH 运行根目录自测，便携版 11 组，完整版 20 组。再按 SHA256SUMS.txt 复查原始文件。完整包验证应拒绝缺件、旧版混装或不同的重建程序。
3. 保留从 Lean 直接编译和经 C 编译的两条路径。继续扩展手写汇编对真实编译器输出的支持。区分同一目标的字节复现、不同路径的运行结果一致及独立的证明检查。

## 第 118 阶段的复验

1. 按[重建说明](windows/BOOTSTRAP.md)创建新的独立 GNU 构建。运行两套 PE 配置的比较及原有的第 116 阶段工具重建。
2. 用原始第 112 阶段完整包生成 `LeanAsm-Bootstrap.zip`。核对 14,095 个文件，压缩包中仅三个起始程序为 EXE。运行 `--tools`、`--check` 和完整重建。比较生成的 25 + 179 项结果，核实三条版本命令。
3. 对照 `Proof` 和 `Alternate` 里的源码、C、模块及 IR，确认错误证明被拒绝。继续扩展时，将通用计算代码、手写证明检查和固定布局的二进制重建分别记录。Windows 7 的自测继续使用便携工具。

## 第 117 阶段的复验

1. 按[序关系实验](tests/v5/HISTORY.md)核对样例、95 个错误证明和 302 个真实名称。检查同一类型上不同的序关系，并保留损坏分片的反例。
2. 按[完整依赖结果](tests/v5/LIBRARY_RESULTS.tsv)复核 13,739 条通过、572,065 条暂不支持、0 条拒绝。对比直接输入与打包流的逐条报告。官方内核结果另列。
3. [按定理名查询](tests/export/LOOKUP.md)需保留三版索引。继续扩展时关注未覆盖的归纳类型、商类型和访问预算。不得把无法判定计作通过。

## 第 116 阶段的复验

1. 按[纯汇编构建实验](windows/ASSEMBLY-BUILD.md)生成新的 GNU 对照目录、汇编包和独立链接目录。核对 157 份输入、38 个程序、7 个别名，两轮构建以及两个 Lean 示例。Windows 7 x64 需在目标系统运行 `Win7-Test.cmd`。
2. 保留第 115 阶段原有的 160 份目标文件对照。第 116 阶段的独立链接不再读取四份部分链接文件，新增链接器目标文件。重测符号分组、113,005 个地址修补项、错误摘要和已有文件保护。
3. 继续扩展手写内核时与第 114 阶段逐条比较完整库结果，保留原有的直接读取和整库流两种输入。官方内核复核单独记录。

## 第 115 阶段的复验

1. 按[自重建实验](windows/SELF-REBUILD.md)从手写源码独立构建基准，再从 160 份汇编重建，在链接前后分别比较。检查已有输出和错误摘要的保护逻辑。Windows 7 x64 需单独实测。
2. 链接器仍用 GNU ld。下一步可以核对符号、节对齐、导入表、重定位和 PE 校验和，并从目标文件重新生成可执行文件。保留对照输出，不能拿原程序的代码段替换链接结果。
3. 保留第 114 阶段完整的内核结果作为基准。官方内核复核与手写汇编内核统计要分开。

## 第 114 阶段的复验

1. 在独立工作目录按[对照实验](tests/v5/ASSOCIATIVE.md)运行新旧版程序。检查 201 个冲突样例和 356 条 Nat 记录，复核错误证明的退出码。Windows 7 需在目标系统上运行独立自测。
2. 按[219 条记录](tests/v5/ASSOCIATIVE.tsv)逐条复验。对照[完整依赖结果](tests/v5/LIBRARY_RESULTS.tsv)和单模块结果。旧报告和索引继续保留，核对同名定理对应的模块编号。
3. 继续完善汇编工具链时，分别核对代码段、数据段、重定位和符号表。用重新汇编的目标文件链接，以独立程序和原始字节作对照。检查手写内核的覆盖率时，优先分析尚未支持的归纳类型依赖。

## 第 113 阶段的复验

1. 按[查询说明](tests/export/LOOKUP.md)生成索引。固定输入为第 110 阶段的完整诊断报告和两个第 102 阶段模块包。按完整模块名关联，检查 Windows 和 Linux 的提取编号是否一致。
2. 在两个平台分别运行 [proof_lookup.py](tests/export/proof_lookup.py)。从索引反向还原原报告摘要，核对 67 条同名记录、Unicode 名称、损坏文件和退出码。另用 [module_check.py](tests/export/module_check.py) 的 `--catalogs` 和 `--complete` 复测两个模块包。
3. Windows 上用 `Find-Theorem.cmd` 试用三种查询，另运行 `Win7-Test.cmd`。Linux 上运行 `sh Test-Lookup.sh`。本阶段查阅已有报告，不改变内核通过项。后续扩展归纳类型支持时同时保留旧快照和新报告，分别核对所有判定。

## 第 112 阶段的复验

1. 按[Windows 套件说明](windows/SUITE.md)核对固定的运行工具、125 条样例及区间实验，执行 [suite_check.py](tests/export/suite_check.py) 比较两份套件的 434 个共享文件。不要把已有安装目录当作新输出。
2. 运行便携包的八组自测，再运行完整版的十七组自测。核对 32 次直接编译和 64 次经 C 的区间结果、改动乘数的两个输出、证明擦除实验、十个重建程序和两个匹配清单。若有 Windows 7 x64 环境，保留便携包的系统版本及全套日志。
3. Linux 解压目录中执行 `sh Test-Window.sh` 和 `sh Test-Examples.sh`，分别对照 32 组输入和 125 条定理。保持完整导入图的 13,218 条通过项。下一步可进一步处理汇编内核尚未支持的归纳定义。

## 第 111 阶段的复验

1. 运行 [conditions.py](tests/uint64/conditions.py)，核对 14 个函数、448 个原生结果和 28 种需要拒绝的条件。另验证两种运算的 400 层组合、连续取反的奇偶性及深度限制。在 Windows 上可加 `--official` 对照固定的 Lean 4.39 副本。
2. 按[区间实验](lean4/UINT64-COMPILER.md#重建区间实验包)测试两个平台的程序。比较同一路线的目标文件和 EXE，另外对照经 C 的两条构建路径。检查更改参考值时脚本返回失败，并保留旧结果。
3. 本阶段保持第 110 阶段证明检查器不变。打包完整工具链时要核对套件、独立样例与工具版本，另行记录 Windows 7 x64 的实机情况。

## 第 110 阶段的复验

1. 按[绑定环境测试](tests/v5/SCOPED.md)检查四层依赖、不同环境中共用的子项、同槽不同对象和引用计数。运行 `scoped.py` 的 18 次证明替换，检查两条预算不足的报告，确认错误类型被拒绝。
2. 用 `inferred.py --scoped` 逐一检查新增的 49 个名称。完整导入图保留 13,218 条通过项。比较文件输入与顺序输入的每一行，另测单文件与六个 Init 模块。继续研究导入图中仍受归纳类型和内核访问预算限制的项。
3. 用两个平台的[样例脚本](tests/v5/EXAMPLES.md)分别核对 8 个模块共 125 条定理。旧套件需使用其自身的参考值。扩展小型 UInt64 编译器时，同时核对两平台的目标文件往返和运行结果。

## 第 109 阶段的复验

1. 依照[套件说明](windows/SUITE.md)准备已核验的输入。重新编译离线样例，确保第 108 阶段的 114 条报告不变。对两种打包结果运行 [suite_check.py](tests/export/suite_check.py)。便携包有 405 个文件，除总清单外的 404 个文件均应与完整包相符。另核对完整包中证明实验的 18 个文件。
2. 分开解压两个 ZIP，分别运行 `Win7-Test.cmd --batch` 和 `Test-All.cmd --batch`。核对七组和十五组日志、十个重建程序、两次 22 和两次 32、正确证明的产物比较和错误证明的拒绝记录。另用同名的已存在目录验证脚本会保留旧输出。
3. 保持上阶段所有检查器结果。若有真实的 Windows 7 x64 设备，记录版本、服务包和便携脚本的日志。后续手写汇编优先考虑尚未覆盖的归纳定义和超出内核预算的表达式。

## 第 108 阶段的复验

1. 运行[封闭表达式测试](tests/v5/INFERRED.md)和原生内核回归。测试包含同槽不同对象、相同开放子树在不同绑定环境中的使用、失败路径和引用计数。关闭复用后，`Shared.depth10` 应报告内核预算不足。默认版本的 `Shared` 组 13 条全部通过。
2. 用 [inferred.py](tests/v5/inferred.py) 对照第 107 阶段逐条核对新增结果。保持名称索引和线性查找的可达性、歧义判定和未命中处理一致。扫描耗尽与推导预算耗尽要区分。
3. 在相同的完整导入图上保留所有 13,169 条通过项。对照按文件读取和顺序输入的原始报告，核对模块、定理、状态与诊断。离线包单独统计，当前为 94 条通过、20 条暂不支持。单文件与六个 Init 模块的结果见[独立检查统计](tests/v5/PROOF_RESULTS.tsv)。

## 第 107 阶段的复验

1. 按[离线包说明](tests/v5/EXAMPLES.md)生成 7 组样例，分别在 Windows 和 Linux 核对 114 条报告。修改一个参考 TSV 时，脚本应返回失败。此阶段的汇编程序和第 106 阶段相同。
2. 在 Windows 上按[实验说明](windows/proof-lab/README.txt)从同一个完整套件构建两个有效证明，再试一个错误证明。分别保留 Lean 模块和原生目标文件。
3. [完整导入图](tests/v5/LIBRARY_RESULTS.tsv)和[独立文件](tests/v5/PROOF_RESULTS.tsv)的统计范围不同，离线样例的 114 条也不计入库的统计。后续改动应单独复验三组结果。

## 第 106 阶段的独立核对

在第 106 阶段的代码和样例中，按照[重复引用测试](tests/v5/SHARED.md)复验 `Shared.depth9`，先测开启和关闭本地复用时的差异，再验证 `Shared.depth10` 仍触及内核预算。保留不同宇宙实例、循环、相同定义、不同定理键和引用深度反例。新样例 13 条、15 次替换，旧样例 11 条、18 次替换。比较完整导入图时，逐条保留之前通过的 12,738 条。按不支持原因继续处理常见的归纳定义与内核预算限制。

## 第 105 阶段的独立核对

按[离线套件](windows/SUITE.md)准备输入，执行 `python -B tests/export/suite_check.py`，再加上 `--portable` 和 `--full` 分别给出两个 ZIP。用全新目录部署。先运行便携包的 `Win7-Test.cmd --batch`，再运行完整包的 `Test-All.cmd --batch`。全套日志位于 `Full-数字-数字`，便携部分的日志位于 `Check-数字-数字`。复核 `Compare-Routes.cmd` 的两次 22 和两次 32，并检查 Lean 与 Elan 的重建产物。Windows 7 x64 需单独记录系统版本、运行日志和失败步骤。

## 第 104 阶段的独立核对

先运行[自测](tests/export/EXTRACT.md)，再使用 `--verify-all` 对两个包分别检查全部 36,383 个成员。修改目录或清单代码时，保留三个压缩级别、乱序记录和损坏输入测试。运行 `tests/export/module_check.py` 时，给出工具路径、`--catalogs` 所在目录和 `--complete`，可同时复核检索结果和整个模块包的内容。ZIP 字节和文件内容应分开验收。

## 第 103 阶段的独立核对

运行[提取器小例子](tests/export/EXTRACT.md)和[损坏输入测试](tests/export/module_check.py)。核对 `m007978` 和 `Mathlib.Data.UInt` 是否输出相同三个文件，再测试 `m012114` 和程序 `Leanc`。Windows 模块包末尾的偏移超过 2 GiB。修改索引或打包方式后需要重新验证目录、数据描述符和 ZIP64 记录。

## 第 102 阶段的独立核对

先看[两个平台的模块目录](tests/export/MODULES.md)，按示例验证 `Demo.o` 和 `Mathlib.Data.UInt`。从 Windows 读取 ELF64 时，按 ELF 的节表和重定位表处理目标文件。清单只用来阅读。将原始目标文件重组并比较字节时，使用普通汇编输出。再用[独立 ELF 测试](tests/export/elf_listing_check.py)复算清单中的指令字节、节偏移和重定位记录。

## 第 101 阶段的独立核对

从[Rigid 的正反例](tests/v5/RIGID.md)开始。先测 `Rigid.afterShort`，再测不同宇宙参数下的 `Rigid.order`。前者应触发引用深度限制，后者应通过。 Windows 与 Linux 应使用同一组原始分片核对结果。请将新检查器的判断和上个版本按模块、定理名称逐行比较，另行记录诊断变化。

## 第 100 阶段的独立核对

从[Indexed 的正反例](tests/v5/INDEXED.md)开始。测试两种构造器和相同载荷。始终核对索引，不要在缺少计算规则时允许从证明中提取数据。 Windows 与 Linux 应使用同一组原始分片核对结果。请将新检查器的判断和上个版本按模块、定理名称逐行比较，另行记录诊断变化。

## 第 99 阶段的独立核对

从[Bounded 的正反例](tests/v5/BOUNDED.md)开始。保留上界含变量的用例，检查构造器、递归器和投影中的谓词一致。改动共享归约规则后，要重测早期缓存。 Windows 与 Linux 应使用同一组原始分片核对结果。请将新检查器的判断和上个版本按模块、定理名称逐行比较，另行记录诊断变化。

## 第 98 阶段的独立核对

从[DataFields 的正反例](tests/v5/DATA_FIELDS.md)开始。核对固定输入的声明身份。将分支中的固定类型换成另一个合法类型时，检查器仍应发现它和构造器不一致。 Windows 与 Linux 应使用同一组原始分片核对结果。请将新检查器的判断和上个版本按模块、定理名称逐行比较，另行记录诊断变化。

## 第 97 阶段的独立核对

从[Heterogeneous 的正反例](tests/v5/HETEROGENEOUS.md)开始。测试三个声明层级和动机层级是否独立。还要保留两个实际层级相等、同一结构在不同层级实例化的正例。 Windows 与 Linux 应使用同一组原始分片核对结果。请将新检查器的判断和上个版本按模块、定理名称逐行比较，另行记录诊断变化。

## 第 96 阶段的独立核对

改动缓存读取或内核时，用[顺序输入](tests/v5/PACKED_LIBRARY.md)在同一组字节上比较两个版本。保留按文件读取的独立对照，并核对每条定理、诊断、模块边界和失败状态。检查器不得从输入流读取既有判断，也不能在缺片时搜索本机目录。

在 Windows 下运行 `python -B tests/v5/packed.py build/windows/bin/lean-v5-check.exe`。Linux 下运行 `python3 -B tests/v5/packed.py build/lean4/lean-v5-check`。若改动二进制布局，还要在两端分别写出相同的单片和分片模块，再互换读取。

## 第 95 阶段的独立核对

从[小自然数样本](tests/v5/SMALL_NAT.md)开始。保持 64 与 65 的边界，重复声明、错误证明、非布尔标注和来源不明确时都需有负例。修改 [core-indexed.inc](lean4/core-indexed.inc) 会同时影响旧缓存与 v5 的消去规则。开发测试和便携包自测都要跑。

[按库汇总](tests/v5/LIBRARY_RESULTS.tsv)记录了 9,545 条通过项。更换解析器或加快分片读写时，先在同一快照对齐模块、声明名、顺序及诊断，再改变内核规则。运行时间较长时可先用 32 份样本和六个 Init 模块做对照，仍要单独检查完整导入图。

## 第 94 阶段的独立核对

先按[诊断说明](tests/v5/DIAGNOSTICS.md)复验六个 Init 模块，再沿完整导入图检查库。用相同输入和参数保存两次报告，第二次只加 `--explain`。本阶段的诊断不能改变任何定理的判断、错误码和汇总行。别把未通过的全部原因推断为缺少导入。

[栈帧布局和诊断标记](lean4/cache-explain.inc)只对 v5 构建生效。测试时要覆盖线性查找、索引查找、同名提供者、表达式内嵌引用和先失败后成功的情况。[回归测试](tests/v5/explain.py)可独立调用。后续可先检查 `SizeOf` 的声明结构以及真实定义里的非空元数据，逐项加入正反例，并在扩大检查范围后重新比对原先通过的记录。

## 第 93 阶段的独立核对

[多进制整数测试](tests/uint64/numerals.py)同时检查独立编译器和 `lean` 驱动。运行时指定同一构建目录中两个程序的路径。可追加 `--official` 和官方 Lean 的完整路径做对照。

```sh
python3 -B tests/uint64/numerals.py build/lean4/lean build/lean4/lean-u64-compile
```

```powershell
python -B tests/uint64/numerals.py build\windows\bin\lean.exe build\windows\bin\lean-u64-compile.exe
```

大常量首次越过 64 位后，后续的零也不能清除越界标志。修改这段代码时要保留超大字面量参与减法、除法和取余的反例。用第 93 阶段生成的两个便携包分别运行系统自测，核对 `JoinBytes`、`Mix` 和 `Six`。

## 第 92 阶段的独立核对

在 Windows x64 上，准备 Python 和 MinGW 的 GNU as、ld。以下命令使用全新的输出目录。完整驱动打包时先用当前版本的 `windows/build.py` 构建工具，确认 `lean-object.exe --help` 含 `--listing`。

```powershell
python -B windows/inspect_build.py --out ..\InspectBuild
$kit = '..\InspectBuild\LeanInspect-Windows-x64'
& "$kit\Win7-Test.cmd" --batch
python -B tests/export/native_listing_check.py --kit $kit --out ..\InspectReport
```

可在最后一条命令后追加本地 Lean-Builder 生成的可信模块路径。检查器根据 COFF 节表、代码和每个重定位条目独立核对清单。更改 [listing.inc](windows/listing.inc) 后，也要复测 [完整驱动](tests/export/builder_check.py)。[共享解码循环](lean4/recover-x64.inc) 中的清单调用仅在 Windows 读取器定义 `RC_LISTING` 时组装。Linux 路线继续生成 ELF 汇编。

修改 [x64 编码表](lean4/amd64-forms.inc) 时，在具备 GNU as 和 Clang 的开发机上运行 `python -B tests/export/form_count_check.py --out ../FormCount`。可用 `--gas` 和 `--clang` 指定程序路径。该测试核对两份表的内容、每条记录的 28 字节长度和 4096 条上限。超出 12 位索引可用范围时，两种汇编器都必须拒绝输入。

## 两个平台的入口

[Linux](linux/README.md) 和 [Windows](windows/README.md) 分目录维护构建、目标格式和发布。两边复用根目录下的实现和样例。提交共用内核改动前，在 Linux 运行 `make -C linux -j4 test`，在 Windows 运行 `python -B windows/build.py --tests` 和 `python -B windows/check.py`。程序通过 `--compile-u64-o` 直接生成对应平台的目标文件。

`--disassemble-u64-o` 从同平台的直接输出恢复 GNU 汇编。改动指令选择、栈布局或封装格式时，同步检查 [编码器](lean4/uint64-x64.inc)、[读取器](lean4/uint64-decode.inc) 和[往返测试](tests/uint64/recover.py)。两端都应先核对汇编文本，再实际链接并运行。

[一键重建 Elan](windows/ELAN-ASSEMBLY.md#一键重建与独立链接)另有 176 个 MinGW 输入。修改 x87、COFF 内嵌常量、归档清单或链接器打包后，用 [启动对象复验](tests/export/elan_startup_check.py) 核对 785 份汇编及 178 个链接输入、EXE、28 项离线记录。`--stream` 导出的指令流排除两条已检查的 `.quad`。仅额外启用 Elan 代理和 `--elan-rebuild` 时，复测解压后的 [六组测试](tests/export/combined_check.py)。同时包含 Lean 重建包时应通过七组测试。

[Windows Elan 归档](tools/PACK.md#重建-windows-elan-的链接输入)支持 148 个项目库、12 个带双索引的标准库和 2 个导入库。更改 [组装计划](lean4/pack-elan.inc) 或 [符号目录](lean4/pack-coff-index.inc) 后，两端都要运行 [pack_check.py](tests/export/pack_check.py) 和完整 `--elan`，再用 [elan_pack_check.py](tests/export/elan_pack_check.py) 核对 167 个结果、链接后的程序和命令行测试。

[Windows Elan 定长汇编](windows/ELAN-ASSEMBLY.md#从-coff-定长汇编重新组装)另有 609 个 COFF。更改 [指令形式](lean4/amd64-extended.inc) 或 [重定位排序](lean4/image-layout.inc) 后，先跑 [image_check.py](tests/export/image_check.py)，再用 [runtime_sections.py](tests/export/runtime_sections.py) 的 `--elan` 和 [elan_image_check.py](tests/export/elan_image_check.py) 核对完整文本、归档、EXE 和离线测试。

[运行时建库](tools/PACK.md#从运行时汇编直接建库)复用同一个 `lean-pack`。改动 [pack-images.inc](lean4/pack-images.inc) 或 [pack-index.inc](lean4/pack-index.inc) 时，用 [pack_check.py](tests/export/pack_check.py) 检查两种格式、成员顺序、符号和错误输入。另用 [runtime_pack.py](tests/export/runtime_pack.py) 校对参考数据和完整输入。主库和三份支持库都要重新链接复验。

[运行时模式](tools/RECOVERY.md#整份运行时目标文件的回编)使用 `lean-object --image`。改动 [image-layout.inc](lean4/image-layout.inc) 时，在 Windows 和 Linux 上用 [image_check.py](tests/export/image_check.py) 验证两种格式、单字节改动及错误输入。用 [runtime_images.py](tools/runtime_images.py) 对照 [346 个原始输入的验收结果](tests/export/IMAGE-RESULTS.json)。普通模式仍需运行原有模块回归。

改动 [x64 解码器](lean4/amd64-decode.inc)和[编码表](lean4/amd64-forms.inc)时，用 [render_check.c](tests/export/render_check.c) 验证精确拼写。完整验收还要以 `TEST_RENDER`、`TEST_ENCODER` 运行[五组对照](tools/RECOVERY.md#内核运行时与求解器的指令)。保留 COFF 的 `SECREL` 位移和 ELF 动态 TLS 前缀，禁止用原始字节代替无法回编的指令。

[现代 Windows 编译窗口](windows/BUILDER.md#在窗口里编译)使用 `Lean-Builder` 内的驱动。修改 [Studio](windows/studio.s)、资源、[构建路线](windows/studio-build.inc)或 [CLI](windows/builder.s) 时，运行 [studio_check.py](tests/export/studio_check.py) 并用 `--release` 比对正式程序，再跑两次 [builder_check.py](tests/export/builder_check.py) 和新版 `Builder-Test.cmd --batch`。对照 [七条路线](tests/export/BUILDER.tsv) 的 EXE、每条路线的 262 个输入、三种预览和拒绝覆盖测试。整合包的 `combined_check.py` 会查找自测标志。Windows 7 的检查只在下面的便携目录进行。

[Windows 窗口](windows/desktop.s)中上方 Lean 源码和下方[汇编编辑框](windows/desktop_assembly.inc)是两份独立的内容。修改命令、保存逻辑或控件时，使用 `windows/package.py` 执行[保存和重新打开文件的测试](tests/uint64/desktop-files.inc)，再用 `windows/check_package.py` 复验隔离的便携目录。`LeanAsm.exe --smoke` 和 `Win7-Test.cmd` 只检查程序字节，不会执行用户编辑的内容。

`--assemble-u64` 解析与生成器共用的片段表。增加重叠的前缀时，先匹配更长的片段。写出文件前，必须用[读取器](lean4/uint64-decode.inc)重新生成全部规范文本并逐字节比对。运行[编辑、标签、输入截断和栈深度测试](tests/uint64/assemble.py)，再用两个平台原有的 42 个函数核对写回结果。

`--compile-u64-exe` 和 `--link-u64-o` 使用[共同的参数处理](lean4/uint64-program.inc)和两个平台各自的镜像布局。修改其一时运行 `python -B tests/uint64/program.py <本机的便携版 lean>`。该测试只执行自己从固定样例生成的程序。还需核对 PE 导入、展开表、重定位及 ELF 段的权限。Windows 使用 [Win7-Test.cmd](windows/Win7-Test.cmd) 重建样例，Linux 使用 [check.sh](linux/check.sh) 检查两种入口。

第 61 阶段的 [lean-object](windows/lean-object.s) 用于可信的 Lean-Builder AMD64 COFF。更改 [x86-64 解码器](lean4/amd64-decode.inc)时，先对两个平台的完整指令流做[对照测试](tools/RECOVERY.md#指令对照测试)，再对原始归档执行[独立验证](tools/RECOVERY.md#便携版还原与独立验证)。保留小型 UInt64 编译器自己的读写测试。

第 62 阶段增加了与 Windows 共享指令遍历的 [Linux ELF64 入口](linux/lean-object.s)。`make -C linux test-linux-object` 可复验实际 ELF 程序。改动 [跳转和重定位输出](lean4/recover-x64.inc)或[文本输出](lean4/recover-text.inc)后，同时运行两平台的 `lean-object` 和 Windows 完整驱动的恢复测试。另请保留[两种归档的逐项核对](tools/RECOVERY.md#linux-便携版还原)。

第 63 阶段的 [Windows 写回器](windows/lean-assemble.s)只接受便携工具还原的规范文本。改动[共享编码器](lean4/amd64-encode.inc)或[指令表](lean4/amd64-forms.inc)后，启用 `TEST_ENCODER` 重跑两平台的指令流，并用[全量复验](tools/RECOVERY.md#全量复验)检查 `.s` 到 `.o`、库及程序。`--cache-only` 确保没有缺失项通过 clang 补编。保持 `lean-object` 的原有回归测试和独立 LLVM 对照。

第 64 阶段的 [Linux 写回器](linux/lean-assemble.s)与 Windows 共享[名称查找](lean4/asm-names.inc)、[字符串排序](lean4/asm-strings.inc)和指令编码。改动后同时运行 `make -C linux test-linux-object test-linux-assembler` 和 Windows 回归，再按[Linux 全库复验说明](tools/RECOVERY.md#linux-便携汇编器)核对 12,120 个目标文件与 7 个程序。保持实际 Linux 命令行测试，关注跨函数复用的常量池和局部符号。

第 65 阶段的 [lean-pack](lean4/pack-modules.inc)直接把受信任的 `PortableRecovery` 目录写成静态库和独立入口。改动[归档索引](lean4/pack-index.inc)或[摘要核对](lean4/pack-catalog.inc)时，先在两端运行[小型正反样例](tests/export/pack_check.py)，再用[独立解析器](tools/check_exports.py)核查所有符号名字及偏移。继续保留[全量复验](tools/PACK.md#全库复验)中逐个目标文件、许可和重新链接程序的核对。

[Windows 完整驱动](windows/builder.s)支持 `--via-object`、`--via-object-only` 和 `--roundtrip`。保留[两份输入](tests/export/BUILDER.tsv)和[各阶段摘要](tests/export/VIA-OBJECT.json)的验证。变更驱动后测试中文及带空格的路径，只有三个 EXE 的往返模式，还要确认删除写回器时构建会失败。

第 53 阶段分开保存[汇编源码包和验证记录](tools/ASSEMBLY.md)。改动归档格式、指令生成或链接流程后，先对 `Mathlib.Data.UInt` 运行单模块恢复，再核对全量静态库与各程序的 SHA-256。继续保留 `.lean`、`.c`、`.s`、`.o` 和反汇编供逐层排查。

第 54 阶段调整 Windows 子进程时限。修改 `runner.inc` 后，在含 GNU as 和 ld 的 Windows x64 环境中运行 `python -B tests/export/windows_runner.py`，并用 `windows/check_package.py` 复测打包产物。

第 55 阶段补齐[全量源码重建](windows/BOOTSTRAP.md#重建全部模块)。`--llvm` 启用批量处理。跨平台前先核对源文件、C、初始化函数和所属包，按目标分开缓存。改动后运行 `tests/export/batch_objects_check.py` 和 `tests/export/rebuild_check.py`。`private_check.py` 比较四个私有缓存的声明，和重放所有证明的任务分开验收。

第 56 阶段为上游 Elan 增加[仅汇编源码包](windows/ELAN-ASSEMBLY.md)。`elan_archive_check.py` 有快速测试。更新 Rust 或 GCC 后，独立重做参考链接与运行库的代码生成，核对库选择、导入成员、数据别名和命令行测试。两个程序的摘要分别保存。

第 57 阶段可从 `Native` 直接[恢复模块汇编](tools/RECOVERY.md)。先跑 `tests/export/recover_object_check.py --llvm`，再以空缓存从两套 ZIP 恢复和重新链接。用 `tests/export/recovery_report.py` 独立清点指令和对比最终程序。并行读取共享 ZIP 时，通过 `ModuleArchive` 完成一次完整的成员读取和关闭，防止无 GIL 环境下提前关掉底层文件。

第 58 阶段用[手写汇编驱动](windows/BUILDER.md#从目标文件还原)处理 Windows 目标文件。单文件验证使用 `Builder-Test.cmd` 和两次 `builder_check.py`。改动三份 `recover*.inc` 后，同步复测坏输入、中文路径和[全量模块](tools/RECOVERY.md#用-windows-汇编驱动批量恢复)。必须重新组装和比较，不能仅检查反汇编清单。

第 59 阶段完成[重编 Linux 模块](tests/export/REBUILD-LINUX.json)和[从还原的汇编生成完整包](linux/FULL.md#从还原的汇编生成完整包)。静态库和七个 ELF 文件必须与前一轮相同，包内 `OFFLINE.json` 随模块输入变化。区分完整 `Runtime.zip` 和 `Runtime-Assembly.zip`。前者在这条路线中只提供经核对的自测文本和头文件。Windows 内核重放改动后比较基线、重建 SDK、重建全部模块三组输出，仍按模块并集统计。

`lean-math-check` 链接从三个模块中选出的 12 个函数。实际生成的 [Windows](windows/lean-math.s) 和 [Linux](linux/lean-math.s) 汇编分开存放。更新上游版本时先按[批量导出流程](tools/README.md)生成小样，检查许可证、函数签名、外部引用、汇编及运行结果，再更新两份文件。保留其编译器生成标记。批量归档在工作目录外单独保存，勿把膨胀的中间产物加入 Git。

第 38 阶段的[静态库](tools/README.md#静态库)生成后，先用 `tools/verify_native.py` 和原始 ZIP 全量对照，核查 `MODULES.tsv`、索引、模块依赖、独立入口。修改导出路径后重新运行 `python -B tests/export/archive.py`。Windows 目标用 COFF，Linux 目标用 ELF，库的文件名相同，存放时保留平台目录。

第 39 阶段的[现代 Windows 重建](windows/ASSEMBLY.md)使用物理副本。修改前端或链接脚本时同时重编两个入口，运行 `tests/export/windows_native.py`。须保留官方对照、负例和无 Lean DLL 条件。

第 40 阶段改动[上游 C++ 汇编流程](windows/RUNTIME.md)时，先运行 `python -B tests/export/runtime.py`，再核对全部目标、GNU 静态库和导出证明的负例。离线包带自测，另有在包外工作目录运行的 `tests/export/offline_check.py`。后续自举测试须明确是否沿用了已有 `.olean`，保持与独立手写内核的结果分开。

第 41 阶段扩展[手写检查器](tests/core-check/cache.md)的归纳族和消去规则。修改后检查 `tests/core-check/relations.py`、`tests/core-check/imported.py` 和 `tests/v5/proofs.py`。保留对不完整应用、不同端点、错误的规则和标志的检查。比较逐条结果，不能只看通过总数。

第 44 阶段加入两个构造器的依赖消去。用 [branches.py](tests/core-check/branches.py) 分别验证两种缓存，v2 同时检查压缩输入。对 4.39 的命题消去器，保留缺少计算规则时的中性行为。重新生成 v5 汇总要同时更新 [PROOF_RESULTS.tsv](tests/v5/PROOF_RESULTS.tsv)。

第 45 阶段覆盖单个见证和依赖它的证明字段。用 `branches.py --witness` 复测[规则与变异样例](tests/core-check/cache.md#见证与依赖字段)。4.19 的固定依赖样本当时有 282 条通过。4.39 的 `single` 通过 48 条，六模块 `imports` 通过 138 条。变更规则后应检查新增条目和回退项，并在两平台复测。

第 46 阶段新增[可判定命题](tests/core-check/cache.md#可判定命题)。用 `branches.py --decision` 复测两种缓存和 `--all`。4.19 的固定依赖样本通过 325/1,612，4.39 的 `single` 通过 56/585,804，六模块 `imports` 通过 160/662。后续扩展消去器时应保留外部常量的闭合性与类型验证、同族检查及表满时的失败路径。

第 51 阶段支持[空类型和单元素类型](tests/core-check/cache.md#空类型与单元素类型)。用 `branches.py --nullary` 和 `--v5` 分别验证两种格式。编译时设置 `RESOLUTION_BITS=0` 可强制名称查找冲突，仍须按模块视图和名字二次匹配。

第 52 阶段支持[单个全称证明字段](tests/core-check/cache.md#单个全称证明字段)。用 `branches.py --singleton` 复测 v2 和 v5。变更消去器、投影或多态实例时，请同时覆盖声明被换成同形其他族、参数顺序颠倒、实例层级不一致和额外字段等负例。

第 60 阶段加入[乘积与提升类型](tests/core-check/cache.md#乘积与提升类型)。两份 `branches.py --product` 测试需要独立编译的样本。改变结构体等式和消去时要重跑跨宇宙实例、两个字段类型相同但值不同、跨模块投影、空缓存及带导入覆盖测试。比较 `PROOFS.tsv` 的逐条结果，确保没有丢掉已有的通过项。两平台的内核共用这份代码。

第 67 阶段支持[依赖对与子类型](tests/core-check/cache.md#依赖对与子类型)。用 `branches.py --dependent` 检查两种格式。修改字段实例化时，保留同名不同模块、同层级不同参数、子类型证明与固定负例的测试。固定导入通过集合见 [4.19 结果](tests/core-check/imported-passed.tsv)，单模块及六模块带依赖的统计见 [4.39 结果](tests/v5/PROOF_RESULTS.tsv)。

第 68 阶段验证[零与后继](tests/core-check/cache.md#零与后继)，执行 `branches.py --peano` 检查两种格式。修改递归规则时核对递归调用的声明、宇宙和参数顺序。补测变量、不同家族、部分应用和嵌套归约。回归基线包含两种版本的 `Nat.succ.inj` 和 4.39 的 `Nat.brecOn.eq`。

第 79 阶段扩展了[可选值、链表与和类型](tests/core-check/cache.md#可选值、链表与和类型)。用 `branches.py --variant` 验证 v2 和 v5 的两条计算规则、递归尾部、形参层级及跨模块证明。当时的回归基线包括 4.19 固定集合的 412 条及 v5 带导入的 247 条通过项。单模块结果见[明细](tests/v5/PROOF_RESULTS.tsv)。检查更大的真实模块时，先区分运算预算用尽和类型不符。`Init.Data.Option.Lemmas` 的 `Option.pbind_map` 可用于复验。

第 80 阶段的[全库对照](tests/v5/proofs.md#带导入的全库检查)需同时保留 `single`、`imports` 和 `library` 三种结果。`library.py --require` 可以查出旧报告中通过的条目是否丢失。首次全库检查有 4,818 条通过、580,986 条暂不支持、零条内核拒绝。`Option.pbind_map` 已在原有十万次访问上限内通过。继续扩展归约时，可在已核查的单构造器实例上研究中性主参数的消去。保留空类型、不同实例及未导入同名声明的反例。`library_check.py --deep` 检查 1,050 层依赖和环，`branches.py --nullary`、`relations.py` 和 `proofs.py` 分别覆盖无字段 η 及普通、异构等式的转换。

第 82 阶段增加[单字段运算与谓词](tests/core-check/cache.md#单字段运算与谓词)。改动字段类型、实例化和投影时，运行 `branches.py --operation` 的 v2 原始与归档、v5 分片测试。保留外部类型的导入、层级、声明身份和循环反例。资源用尽时不能发布为已核查的字段。当时的基线为 4.19 的 [427 条](tests/core-check/imported-passed.tsv)，4.39 的[单模块 78 条、六个 Init 带导入 257 条](tests/v5/PROOF_RESULTS.tsv)，带完整导入的[全库 5,663 条](tests/v5/LIBRARY_RESULTS.tsv)。

第 83 阶段加入[双参数单字段结构](tests/core-check/cache.md#双参数单字段结构)。核对 `IX_PARAMS`、`IX_FIELDS` 与 `REC_FIELDS` 的编码和各自用途。修改投影、透明参数标记、同时代入或结构 η 后，执行 `branches.py --dual`。4.19 已通过 432 / 1,612 条，4.39 全库带依赖通过 6,753 / 585,804 条，`single` 和六个 Init 的 `imports` 结果不变。

第 84 阶段支持[三分支枚举与同类型字段](tests/core-check/cache.md#三分支枚举与同类型字段)。4.39 全库带依赖通过 7,131 / 585,804 条。改动 `BR_SHAPE` 和布局时，分别测试 `BR_LEFT`、`IX_CTOR` 的访问。用 `branches.py --alternatives`、`proofs.py` 的 `computed` 和 `recSubsingleton` 回归，连同全库旧通过项逐条核对。

第 86 阶段加入[自然数索引上的证明](tests/core-check/cache.md#自然数索引上的证明)，4.39 全库带依赖通过 7,169 / 585,804 条。执行 `branches.py --order` 时要测试两个版本，注意区分 v2 有计算规则和 v5 无计算规则的情形。保留 `OrderTests.aliasCtor` 和跳过一次后继的反例。处理数值字面量前，应先核对内建自然数类型及定义等价，防止把任意同形类型视作 `Nat`。

第 42 阶段的[编译驱动](windows/BUILDER.md)从打包清单生成固定选项。改动汇编代码、Clang 参数或依赖文件后，运行 `Builder-Test.cmd --batch` 及 `tests/export/builder_check.py` 的默认与 `--everything` 两种测试，分别比较 COFF、反汇编、链接结果和程序输出。

## Linux 离线包接续

第 50 阶段的[上游 Linux 离线包](linux/FULL.md)使用固定的 Alpine 3.22 sysroot，运行时包含平台常量的独立目标。修改输入或打包流程后，运行 `python -B tests/export/linux_runtime.py`，在干净目录重汇编、链接七个程序，再在 Linux x86-64 中执行 `sh Test-All.sh --verify`。保留各程序的依赖和链接记录。手写汇编便携包有独立的测试入口。

## Windows 接续

第 85 阶段加入[Windows 离线重建](windows/LEAN-REBUILD.md)。改动 `lean-pack.exe`、`ld.lld.exe`、运行时、模块汇编或九个入口后，先从已验收的原始版本重做参考数据，再复查[固定输入](windows/lean-rebuild.json)和[链接计划](windows/lean_rebuild.py)。输入校验要覆盖两个压缩包及源文件路径与内容的摘要。重建后，用 `tests/export/lean_rebuild_check.py --run` 从之前的报告交叉验证 25 项结果。含 `--lean-rebuild`、`--elan` 和 `--elan-rebuild` 的整合包验证七组测试。纯汇编驱动验证并启动工具，链接器和系统库仍由安装包提供。

第 87 阶段的[汇编链接器](windows/COFF-LINK.md)使用固定布局。复验需跑 `tests/export/lean_layout_check.py`，在独立目录中重建布局与九个程序，再用第 85 阶段的清单核对结果。开发端的映射表、用户端的布局和本次新生成的可执行文件各有不同用途。扩展外部库的回编时要先核对归档成员偏移、短导入记录、库索引和预期文件摘要。保留导入跳转、无效重定位和额外代码的反例。

第 88 阶段加入[链接依赖导出](windows/lean_inputs.py)。使用 `tests/export/lean_inputs_check.py --sources <目录>` 检查 3,041 个成员、全部区间和清单摘要。链接输入的 589 个纯数据成员和 10,371 个短导入记录不能当作机器指令。请对照原库索引、成员偏移和整文件哈希，并在九个程序上复验。

第 89 阶段的[独立重建包](windows/LINK-SOURCES.md)把 32 份启动和库输入替换成汇编。重做 `windows/link_sources.py` 的输出并运行 `tests/export/lean_link_sources_check.py --sources <目录> --native`。可用 `--inputs` 落盘后与原件比较，并检查九个程序。旧版打包入口仍保留各自的建库器摘要。Elan 的重建流程另见 [ELAN-ASSEMBLY.md](windows/ELAN-ASSEMBLY.md)。

第 90 阶段的 [Elan 链接器](windows/ELAN-LINK.md)使用 `ELAN_COFF`，与前三版 Lean 重建驱动共用源码。复验要用 GNU 参考构建的 `link.map`、`elan.exe` 和原始 178 项输入。`tests/export/elan_layout_check.py --kit <干净目录> --reference <参考目录> --run <新输出>` 可逐文件核对。改共用链接器时还需重建第 85、87、89 阶段的 Lean 驱动，检查历史版本的结果。

第 91 阶段将两套汇编重建包和经过验证的[三个 Elan 入口](windows/elan_proxies.py)合入[整合包](windows/COMPLETE.md#从已验收的整合包更新)。保留第 85 阶段的原始 ZIP，可用 [update_complete.py](windows/update_complete.py) 直接更新。若修改重建输入、代理或工具版本，需要更新相应的基线并复测。完整验收会核对两个新建的 `Run-*` 目录，检查 25 项和 179 项结果，以及新生成的 `elan.exe --version`。

发布第 91 阶段之后的新版本时，在单独核对压缩包、内部清单和各个文件后更新 [verify-packages.json](windows/verify-packages.json)。按[校验器说明](windows/VERIFY.md)重新构建、执行边界和反例测试，再核对实际发布文件。校验器放在被核对的 ZIP 外部。

先读 [Windows 验收与复验步骤](windows/README.md)。第 25 阶段在 Windows 11 x64 上增加了原生程序、图形界面、UInt64 的直接 COFF 输出、离线 Elan、v2 缓存检查和独立的 v5 元数据读取入口。原 Linux 工作流仍在下文。

现代系统请看[整合包与证明复核](windows/COMPLETE.md)。`python -B tests/export/replay_check.py` 可在不安装 Lean 的情况下检查报告解析、去重、断点复用和 ZIP 清单。全库复核使用上游 `Lean.Replay` 和指定快照的完整私有缓存，不能记入手写汇编检查器的通过数。

修改 [Windows 整合包](windows/combined.py)时，执行 `python -B tests/export/combined_resume.py` 和 `python -B tests/export/elan_proxies_check.py`。测试包括模拟内存不足、保留已验证 ZIP、重读先前文件、拒绝混用不同清单及保留本地改动。完成后再用 [combined_check.py](tests/export/combined_check.py) 在带中文和空格的路径下复验七组自测和磁盘上的文件。

第 47 阶段的 [Windows 源码重建](windows/BOOTSTRAP.md)验收了 SDK、自举后的链接与全库基线重放。`tests/export/rebuild_check.py` 检查重建状态、缓存文件、归档与依赖失败传播。重建 Mathlib 要使用冻结的源码、9 个 ProofWidgets 资源、2 份 JSON 配置和完全重建的 SDK。等所有模块完成，再比较生成的 C、汇编、目标文件、原始缓存及各组证明重放记录。

[第 48 阶段的求解器构建](windows/SOLVER.md)需要把同一份 `--solver` 传给链接器、离线包和编译包。执行 `python -B tests/export/solver_check.py` 和 `python -B tests/export/archive.py` 检查异常输入。更换求解器后要重新链接并复验所有程序。

[第 49 阶段的 Elan](windows/ELAN.md)使用本机工具链的独立副本。运行 `python -B tests/export/elan_formats.py` 检查转换、归档和整合包。运行 `elan_check.py` 时确认 `--kit` 与打包时的工具链相同。离线测试只使用独立目录，尚未验证在线更新和安装。

下一步是在 Windows 7 x64 上解压相同 ZIP，运行随包自测和图形窗口，保留系统版本、包哈希和输出。当前只做了 PE 检查和 API 文档对照。另一条独立工作线是扩充缓存证明验证。v5 公开元数据无法证明对应定理，切勿把公开缓存中的占位条目交给 v2 证明路径。

## 当前可用功能

`lean-v5-check` 复用独立汇编内核，在不同的可执行文件中处理 4.39 的分片。改动 `cache-*.inc`、`olean_read.s` 或相关布局后，同时运行 4.19 和 [4.39 的正负测试](tests/v5/proofs.md)。保留版本隔离和针对错误证明的负例。 `--all` 支持显式映射和自动导入。`--batch` 独立处理每个模块，不查找外部依赖。先用六个 Init 模块复验批量结果，再用固定语料测量覆盖。

`mathlib-v5` 按[两套固定的开发版布局](tests/v5/README.md)读取完整模块。公开与完整两份声明表的顺序可能不同，按名称关联。`--roots` 的偏移指向所属分片的文件内部。`--expr` 在每个类型或定理证明内按保存的指针去重，检查表达式图并报告直接的 `sorryAx` 引用。结构检查不判断证明是否成立。

- `build/lean4/lean` 将三种运行模式链接到同一静态 ELF。检查依赖类型源码、检查命题策略、编译 UInt64 函数分别有独立的语法限制。没有自动调用官方 Lean 的后备路径。
- 独立静态库提供原生对象管理、[闭包与惰性求值](lean4/closure.md)、[UTF-8 字符串](lean4/string-core.md)、Nat 算术、对象数组、六种 Level 和十二种 Expr 构造器、变量与绑定操作，以及受限依赖类型检查。运行时链接边界及入口见[独立内核](lean4/STANDALONE.md)。
- `lean-cache-check` 检查原始或压缩模块中的一个定理及其依赖。显式提供最多 31 个 `MODULE=FILE`，或用 `--lean-path` 自动读取最多 1,024 个模块（含根）。程序拒绝导入环，只解析当前模块可达的声明。它会重检定理与安全定义的声明和主体，支持有限的 Prop 结构、蕴含字段、构造器、投影、空命题和单元素命题的消去，以及形如 Eq、HEq、Or、Bool、PUnit、Subsingleton 的归纳族。六个真实 Mathlib 模块单独检查时可通过 4/817。在十个模块组成的固定集合中，为每个根提供其余九个模块的映射，可通过 95/817 条 Mathlib 定理和 250/795 条 Init 定理，两种平台结果一致。原有 `mathlib-ltar --replay` 使用另一套带签名规则的检查器。保留第二十一阶段 9,931 条原始重放记录，不将新结果直接加到旧统计中。

## 复验

在 Linux x86-64 的仓库根目录运行。默认构建只需 GNU Make 和 Binutils。离线回归使用 shell、Python 3、tar 及常用系统命令。上游对照另需系统 C 编译器、pthread 和 [Lean 4.19.0 正式版](https://github.com/leanprover/lean4/releases/tag/v4.19.0)。缓存对照另需 [leantar 0.1.15](https://github.com/digama0/leangz/releases/tag/v0.1.15)。

```sh
make -j4
make -j4 test
export LEAN=/path/to/lean-4.19.0-linux/bin/lean
export LEANTAR=/path/to/leantar
make -j4 test-upstream
make test-cache-check-oracle test-cache-dependencies
make test-cache-check-imports test-cache-relations
make test-expr-toolchain EXPR_JOBS=4
```

`test-expr-toolchain` 逐个读取正式版的 1,471 个模块，计量其中定理类型与证明可达节点的位移、代入和抽象。开销比常规回归大。它没有从源码构建这些模块。对照中的 C、Python 和 Lean 代码只用于测试。

以下命令仅下载这轮真实缓存复验需要的 19 个归档。两份清单都由测试重新校验。已有完整缓存时可直接设置 LTAR_CORPUS 并跳过下载。

```sh
export LTAR_CORPUS=$(mktemp -d)
awk '{print $2}' mathlib4/ltar-corpus.sha256 > "$LTAR_CORPUS/paths"
awk '$1 ~ /^Mathlib[.]Logic[.](Basic|Equiv[.]Defs|Function[.]Basic|Lemmas|Nonempty|Unique)$/ {print $2}' \
  mathlib4/catalog-full-corpus.tsv >> "$LTAR_CORPUS/paths"
while read -r file; do
  curl --fail --retry 2 "https://lakecache.blob.core.windows.net/mathlib4/f/$file" -o "$LTAR_CORPUS/$file" || exit 1
done < "$LTAR_CORPUS/paths"
make test-cache-check-real test-cache-imported test-expr-shift-corpus
make -C mathlib4 test-ltar-corpus
```

## 下一步

1. 六个 Mathlib 样本模块有 813 条定理引用模块外的声明，其中 549 条直接引用外部 Eq。已支持形如 Eq 的索引和消去规则。继续扩展可重建的声明类型，按未通过的真实声明区分缺少导入和内核规则两种限制。按完整导入图给出单独的实测，不把外部常量预设为真。当前自动模式按导入图预加载，尚可补充按声明需求延迟打开的缓存索引。
2. 在前端建立统一的声明环境，把命题策略产生的证明项交给原生内核检查。补全归纳类型、递归器、商、投影归约、宇宙约束与相应反例，支持标准库所需的语言特性。
3. 继续完成任务调度、取消、跨线程心跳、字符串的高层操作和 I/O 等子系统，扩展编译器、标准库和 Lake。用移植后的工具链从源码构建 Init、Std、Lean 和 Lake，并对照上游测试。
4. Elan 的在线生命周期及 Mathlib 的定义、定理、策略仍需继续。用相同基线同时验证空缓存、命中缓存和损坏输入。仅在完整上游范围独立验收后标成完成。
