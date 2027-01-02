# Lean 4、Elan、Mathlib4 汇编移植

当前为第 173 阶段。便携版命令、内核和目标文件生成器用 GNU 汇编实现。构建和对照测试还会用到 Make、shell、Python、C 与官方 Lean。这里实现了上游的部分功能，[接续说明](CONTINUE_HERE.md)列出了验证范围和优先缺口。

| 平台 | 目录和构建入口 | 目标格式 |
| --- | --- | --- |
| Linux x86-64 | [linux/](linux/README.md) · `make -C linux -j4` | ELF64、System V AMD64 |
| Windows x64 | [windows/](windows/README.md) · `python -B windows/build.py --tests` | PE32+、AMD64 COFF、Win64 |

两边共用 [Lean 前端](lean/frontend/)、[Lean 4 内核和运行时](lean4/)、[Elan](elan/)、[Mathlib4](mathlib4/)、[示例](examples/) 与[回归样例](tests/)。Windows 7 x64 已做静态检查并附自测，仍待实机验证。

## 第 173 阶段 · 从 Lean 生成的 C 到函数体汇编

新增手写的 x86-64 编译器 `lean-c-body`。它把 4,578 个模块里的 35,356 个函数编成 Windows COFF 或 Linux ELF 目标文件，支持闭包捕获、构造对象、引用计数、字典访问和函数调用。每个对象还原出的汇编与直接生成的汇编逐字节一致。累计覆盖固定清单中的 378,958 / 517,741 个 C 定义，尚余 138,783 个。

打开便携包的 `Index.html` 并输入 16055，就能对照 Mathlib 的 C、汇编、目标文件和实际指令。在 Windows 上运行 `Pick.cmd 16055` 可以重新生成两种格式。详见 [函数体编译器](tools/C-BODY.md) 和 [检查记录](tests/body/results.json)。

## 第 172 阶段 · 两套完整程序使用同一批全局对象

在 Windows x64 和 Linux x86-64 的 `libLeanAsm.a` 中接入 15,011 个全局访问函数。每个函数指向原模块里的存储或回调。两个平台使用各自的 Lean 运行时，顺序访问两遍后，30,022 次调用的结果和首次状态表一致。另有 9,663 个闭包包装函数和 33,402 个初始化标记的回归检查。

从 [完整套件的复验方法](lean4/GLOBAL-SDK.md) 开始。[Windows 离线编译器](windows/global/README.txt) 和 [Linux 程序及重链接工具](linux/global/README.txt) 分目录维护。Windows 7 SP1 x64 的静态检查与自测入口限于便携工具。

## 第 171 阶段　直接编译全局对象访问

[lean-c-global](tools/C-GLOBAL.md) 在 Windows x64 和 Linux x86-64 都能读入固定版本的 Lean C 输出，写出 COFF 与 ELF、恢复可读汇编并重新组装。新增 15,011 个函数，含 12,022 个 Mathlib 函数。按名字与前面各阶段去重后，共直接处理 343,602 / 517,741 个 C 定义。另有 174,139 个尚未覆盖。此计数独立于目标文件字段往返和证明检查。

两份完整库各新增 15,011 个目标并引用原模块的存储。逐函数验收程序在每个平台实际调用 30,022 次，两个平台的首次访问记录相同。参见[结果和文件摘要](tests/global/results.json)。可从编号 14383、14384 查看同一模块里的两种初始状态。

## 第 170 阶段　五版汇编检查器的全库结果

[全库复验说明](tools/PROOF-SCAN.md) · [x86-64 记录核对程序](lean4/lean-proof-scan.s) · [历史数据](tests/v5/scan/history.json) · [自测结果](tests/v5/scan/results.json)

固定输入来自 12,120 个模块，共 585,804 条声明。第 164 阶段的检查器在严格模式下通过 38,077 条。显式允许命题外延性后另通过 31,858 条。两组分别与官方 Lean 导出的无公理依赖和仅依赖 `propext` 的结果一致。其余 515,869 条暂不支持，旧版的 7 条误拒已经修正。完整结果用五个检查点对照，逐条验证了基线之后新增的 41,985 条。

离线页可按模块、声明或编号检索。Windows 和 Linux 的自测还会用汇编内核重新检查 3 个真实模块中的 56 条声明。用编号 `386682` 看一次误拒的修正。本次工作不改变 C 编译器的覆盖数。

## 第 169 阶段　用完整 Mathlib 计算平移后的平方

输入 `3 13` 得到 `100`，输入 `-4 7` 得到 `121`。[Lean 示例](examples/TranslatedSquare.lean)用 `translate_apply` 证明公式。用 [平移函数说明](lean4/TRANSLATE.md)可定位原始 C、生成的目标文件、可再汇编的文本及最终的两条 CALL。完整程序从静态库调用 Mathlib 的 `lp_mathlib_translate___redArg`，独立程序由 x86-64 汇编运行时执行同一个函数。

两个静态库各纳入 9,663 个新目标。链接后，Windows 平移示例实际保留其中 5,886 个，Linux 保留 988 个。另有专用程序逐一调用全部 9,663 个。编译器已直接处理的 C 定义总数仍为 328,591 个，共 517,741 个。[三份离线包和逐项核对结果](tests/translate/results.json)记录了文件摘要。

## 第 168 阶段　独立汇编闭包运行时

[独立运行时](lean4/BOXED.md)用 Win64 和 System V 两种原生调用约定，直接执行第 167 阶段的 9,663 个函数。每个平台分别链接原始目标和重新组装的汇编，每份程序运行 19,326 次、检查 24,766 次回调。独立的 3,344 条引用计数对照与 Lean 4.39 一致。[验收记录](tests/nativeapply/results.json)包含四个最终程序的指令及目标地址审查。Windows 7 x64 仅完成静态兼容检查，包中附独立自测。

## 第 167 阶段 · 从闭包调用追到可执行文件

[lean-c-apply](lean4/lean-c-apply.s) 直接把 Lean 生成的 9,663 个闭包函数转换为 Windows COFF 和 Linux ELF，其中有 7,294 个来自 Mathlib。编号 3290 先取出并保留字段，释放父对象，再连续调用两次。可以从该例对照 .o、恢复的 .s 和实际程序中的调用位移。

两个平台都用真实 Lean 运行时和构造的输入逐个执行了这些函数。每条路径均通过 19,326 次独占及共享测试，并独立核对了全部函数入口与 17,197 处调用。累计直接转换 328,591 / 517,741 个定义。[使用与复验](tools/C-APPLY.md) · [结果和摘要](tests/apply/results.json)

## 第 166 阶段 · 把汇编生成的入口接入 Mathlib

[杨辉三角示例](examples/BinomialRows.lean)用 `Nat.sum_range_choose` 证明第 n 行的和等于 2ⁿ。程序可以输出第 0 到 18 行。两套系统使用同一份 Lean 生成的 C。Windows 的字段汇编与 Intel 汇编生成相同的目标和 EXE，Linux 的 Intel 汇编也能逐字节还原直接编译所得的 ELF 目标。

[归档工具](tools/init_archive.py)把 33,854 个初始化入口接入各平台的静态库。两个完整示例各链接其中 33,402 个。独立观测程序实际启动 Lean，调用 Init 和 Mathlib，读取的五轮标志在两端完全相同。第 165 阶段已计入这些入口，本阶段的累计转换数仍为 318,928 / 517,741。详见[链接与自测说明](tools/C-INIT-LINK.md)和[实测数据](tests/init/linked.json)。

Windows 完整窗口需要现代 Windows x64。Windows 7 SP1 x64 请使用独立自测，已做静态核对，尚无 Windows 7 实机结果。

## 第 165 阶段 · 从 C 编译模块初始化函数

新增 [lean-c-init](lean4/lean-c-init.s)。它能从 33,860 个 Lean 初始化函数片段直接生成 COFF 和 ELF，也能把自己生成的目标恢复为汇编并逐字节重组。五种汇编编译器累计覆盖 318,928 / 517,741 个 C 定义。[使用与复验](tools/C-INIT.md) · [两端结果](tests/init/results.json)

从 Mathlib 入口运行的受控测试访问 32,448 个新函数，2,178 个外部目标使用替身。独立的 Windows 真实 SDK 对照使用 7,368 个本地定义和 1,179 个导入，六个根入口均通过首次调用、重入和释放检查。

## 第 164 阶段 · 检查深层表达式

[汇编检查器](tools/DEPTH.md)为达到八位深度上限的表达式增加有界检查。旧版误拒的 3 条 Mathlib 定理在常规构建下通过了两种策略的复验。[36 条固定样例](tests/v5/saturated/results.json)中 28 条通过，8 条达到资源上限。每种策略还拒绝了 24 份改错输入。

[离线自测说明](tests/v5/saturated/README.txt) · [查看表达式与汇编](tests/v5/saturated/Index.html) · [上阶段的 C 编译路线](tools/C-MIX.md)

## 第 163 阶段 · 整数拆箱与函数调用

[操作与复验](tools/C-MIX.md) · [汇编入口](lean4/lean-c-mix.s) · [验收数据](tests/mix/results.json) · [离线包说明](tests/mix/kit/README.txt)

`lean-c-mix` 支持混合对象与整数的单次调用。新增 57,250 个函数，含 11,169 个 Mathlib 函数。两个平台各验证 112 批 COFF 和 112 批 ELF。查看页能从拆箱和释放次序定位到对应指令及重定位。

按固定语料去重，四个编译器累计直接处理 285,068 / 517,741 个 C 定义。新增函数全部通过受控目标测试。另有 4 条路径实际调用到上一阶段的构造器。仍需要外部实现的函数不计为可独立运行的程序。

## 第 162 阶段 · 构造 Lean 对象并通过闭包调用真实函数

[构建与复验](tools/C-MAKE.md) · [结果与摘要](tests/make/results.json) · [汇编实现](lean4/lean-c-make.s) · [离线包说明](tests/make/kit/README.txt)

编译器现在可以直接构造 8,184 个闭包和 2,574 个构造器对象。298 个闭包可沿着已编译的包装函数调用叶函数。Windows 上还使用实际 Lean 运行库复验了对象分配、共享引用、部分应用和回收。

本阶段覆盖 2,000 个模块中的 10,758 个函数，包括 8,557 个 Mathlib 函数。与前面各阶段的函数按索引去重，累计 227,818 个。两种目标格式分别完成逐字节往返验证。

## 第 161 阶段 · 生成调用、引用释放和外部符号重定位

[构建与复验](tools/C-CALL.md) · [结果与摘要](tests/call/results.json) · [汇编实现](lean4/lean-c-call.s) · [离线包说明](tests/call/kit/README.txt)

函数可以重排参数，调用另一个对象函数，按原顺序释放输入并返回结果。两个平台分别写入 591,290 条调用重定位。沿调用关系继续链接，16,058 条路径可以实际执行到第 160 阶段生成的叶函数。

本阶段覆盖 6,924 个模块中的 199,504 个函数，包括 84,883 个 Mathlib 函数。与前面各阶段的函数按索引去重，累计 217,060 个。两种目标格式分别完成逐字节往返验证。

## 第 160 阶段 · 将 Lean 生成的 C 叶函数直接编译成目标文件

[构建与复验](tools/C-LEAF.md) · [结果与摘要](tests/leaf/results.json) · [汇编实现](lean4/lean-c-leaf.s) · [离线包说明](tests/leaf/kit/README.txt)

新编译器识别直接返回、装箱、读取构造器字段及增加引用计数。输入一段 Lean 生成的 C，可以先生成目标文件再恢复指令，也可以直接输出汇编。两条路径在已支持样本上得到相同汇编，重组后逐字节复原目标文件。

本阶段覆盖 2,876 个模块中的 17,556 个函数，包括 13,936 个 Mathlib 函数。两种目标格式分别完成逐字节往返验证。

## 第 159 阶段 · 检查带默认策略的参数

[实现和复验](tools/DEFAULTS.md) · [样例结果](tests/v5/defaults/fixture.json) · [离线图解](tests/v5/defaults/Index.html)

检查器读取 autoParam 的类型和封闭语法，不运行默认策略。这个程序预先信任固定版本 Init.Prelude 中的 20 个数据构件，并对三份映像核对位置与 SHA-256。此假设独立于是否允许 propext。

Default.lean 中的 21 条定理，上一版通过 2 条，本版通过 21 条。两种公理策略各复验 100 个变异样本。

## 第 158 阶段 · 用投影检查结构体消去规则

[实现和复验](tools/ELIMINATION.md) · [样例结果](tests/v5/rules/fixture.json) · [离线图解](tests/v5/rules/Index.html)

检查器从构造器和投影推导结构体消去器的计算规则。只有规则本身和展开后的证明都通过检查，调用才能成立。这次单独验证了 8 个消去器，并能区分计算规则被改动和证明本身错误。

Rules.lean 中的 23 条定理，上一版通过 5 条，本版通过 23 条。两种公理策略各复验 89 个变异样本。

## 第 157 阶段 · 检查结构体的依赖字段和投影

[实现和复验](tools/STRUCTURE.md) · [样例结果](tests/v5/records/fixture.json) · [离线图解](tests/v5/records/Index.html)

手写汇编现在可以沿着先前的字段检查后续字段的类型。全库严格模式核对了 12,120 个模块中的 585,804 条声明。第 155 阶段有 15,163 条通过，本次有 23,825 条通过，增加 8,662 条。通过项全部与官方结果一致，561,979 条仍不支持，拒绝 0 条。

Telescope.lean 中的 29 条定理，上一版通过 1 条，本版通过 29 条。两种公理策略各复验 72 个变异样本。

## 第 156 阶段 · 在 Windows 和 Linux 从汇编重建上游 Elan

[构建与复验](tools/ELAN-ELF.md) · [结果与摘要](tests/elanelf/results.json) · [Windows 构建程序](windows/build_elan_elf.py) · [Linux 最终链接器](linux/lean-link-elan.s)

以 Rust 版 Elan 4.2.4 的 Linux x86-64 构建为基准。两平台都从 929 份字段汇编重建目标文件和 164 份归档，用项目的汇编链接器生成相同的 5,416,952 字节 ELF。覆盖 81,848 条输入重定位和 19,239 条动态重定位。核定布局包含选节、符号地址和部分非执行元数据。重新生成布局需要 GNU 参考链接。

本地小包运行 `Win7-Test.cmd` 或 `sh Linux.sh`，完整包运行 `Full.cmd` 或 `sh Linux.sh`。每轮核对两平台的六个工具和五行 PASS。最后的 Linux 成品需要 musl 和匹配的动态库。借助离线 Elan 选择本地工具链后，直接编译 C、先产生 GNU 汇编、从目标文件再导出字段汇编三条路线得到相同的 ELF 目标文件。Windows 7 SP1 x64 保留静态检查与自测，尚待目标机验证。

## 第 155 阶段 · 用汇编检查共享子证明

[复验步骤](tools/SHARING.md) · [282 条新增记录](tests/v5/sharing/Gains.tsv) · [结果与摘要](tests/v5/sharing/results.json) · [交互图解源码](tests/v5/sharing/Index.html)

新程序 `lean-v5-share` 复用同一次验证中已成功解码的节点。在 12,120 个模块的 585,804 条定理记录中，严格通过 15,163 条，显式允许 propext 后另外通过 12,787 条。原有结果全部保留，新增 86 条严格通过和 196 条有条件通过。557,854 条仍不支持。两种输入逐字节一致，27,950 条通过记录的公理依赖都与本轮官方 Lean 提取结果一致。

本地解压 LeanAsm-Proof-Sharing.zip，Windows 双击 Win7-Test.cmd，Linux 运行 `sh Linux.sh`。两端都用 67 份字段汇编重建两个平台的程序。打开 Index.html 可对比一个 14 层样例和只改动 3 字节的错误证明。Windows 7 SP1 x64 已完成静态检查并附自测，尚待实机验证。

## 第 154 阶段 · 从汇编重建两个 Windows 窗口

[构建与复验](tools/GUI-REBUILD.md) · [窗口汇编](windows/studio.s) · [资源编译器](windows/lean-dialog.s) · [改标题实验](tests/gui/Title.html) · [验收记录](tests/gui/results.json)

从一个 .o 开始，窗口可以把它导出为字段汇编、重组成 .o、比较所有字节，再按偏移查看机器码和指令。独立小包运行 `Ready\LeanFieldDesk.exe`，完整开发包运行 `Open.cmd`。用 `Build-Custom.cmd` 可以改标题并重新生成图形程序。样例中 17,408 字节的窗口改了 14 个字节，全部集中在资源和 PE 校验和。

两个系统现在都能用手写 x86-64 汇编编译项目对话框和链接窗口。交叉生成的两个资源对象与 GNU windres 一致，两个窗口与 GNU ld 一致。小包在 Linux 重建的七个原版 Windows 程序也与本机版本逐字节相同。资源编译器只支持本项目的脚本子集。完整 Lean 代码生成仍使用官方工具链。Windows 7 SP1 x64 仅完成小包静态兼容检查，目标机请运行 `Win7-Test.cmd`。

## 第 153 阶段 · 从 Lean 到机器码

[开发包和构建步骤](tools/FIELD-VIEW.md) · [Lean 源码与证明](examples/ConditionDemo.lean) · [验收数据及五个离线包的摘要](tests/fieldview/results.json)

在现代 Windows 运行开发包的 `Open.cmd` 打开编译窗口，或用 `Test.cmd` 对比两个流程。第一条路线把 Lean 生成的 C 编译为 COFF，手写汇编工具再导出 .field64，重组并核对原对象。第二条路线先生成 Intel 汇编。示例的两份汇编文本不同，.o、指令清单和 .exe 逐字节相同。Windows 7 SP1 x64 请使用[独立小包](tests/fieldview/Inspect.txt)，仍待实机验证。

两种宿主已逐项核对 29,004 个对象的机器码清单，共 172,048,723 条指令。解压[浏览包](tests/fieldview/Listings.txt)后打开 Index.html。Linux 上的[补充自测](tests/fieldview/compiler/README.txt)实际运行七个程序，检查直接与延迟编译、证明重放、外部 GCC 和三份 ELF 对象。

## 第 152 阶段 · 从字段汇编重建两平台程序

[复建与使用](tools/FIELD-LINK.md) · [四份本地包的校验值](tests/fieldlink/results.json) · [一条指令的八种结果](tests/fieldlink/branch/README.txt)

两种宿主都能从每个平台的 12,120 份模块汇编还原库和驱动，导回的源清单一致。Windows 从两个起始程序生成两代工具，进而重建 Lean、Lake 和 Elan。Linux 完整包链接七个程序。两边都实测了 264 组 Mathlib 结果和错误输入。

先试小包中的 `Win7-Test.cmd` 或 `sh Linux.sh`。Windows 7 SP1 x64 仍须目标机运行。要看改变一条指令的效果，可以运行 LeanAsm-CMove 包，比较 `cmove` 与 `cmovne` 对八组布尔输入产生的差异。

## 第 151 阶段 · 看懂目标文件里的数据

[使用和复建步骤](tools/FIELDS.md) · [两套校验值](tests/payload/results.json) · [栈展开检查](tools/stack_frames.py)

打开本地包的 Index.html，搜索 `Mathlib.Data.Bool.Basic`，看同一模块的指令、符号、重定位与节数据。还可拖入 .s 或 .o，通过 SHA-256 找回它在清单中的位置。Frames.html 展示入栈指令与 Windows 展开记录怎样配合。只改一字节，检查器就能发现记录写了 48 字节，实际只分配了 40 字节。

新工具 `lean-fields` 把上阶段保留的 98,303,015 字节分成节数据和间隙。29,004 个普通对象已在 Windows 和 Linux 分别回装，两个平台的输出逐字节匹配原始输入。未定类型的数据仍用数值、零串或字符串表达。另有 10,371 个短导入记录沿用第 148 阶段的格式。

## 第 150 阶段 · 按模块名查找两套汇编

[按步骤重建](tools/TABLES.md) · [测试数据与包摘要](tests/tables/results.json) · [整套恢复脚本](tools/table_restore.py)

Windows 和 Linux 各有 12,120 个同名模块，编号一致。加上运行库、启动对象、Elan 和常规链接库成员，两套本地解压包分别含 16,709 份和 12,295 份独立 .s。打开包内 Index.html 可按名字、路径和摘要查找。第一次使用建议搜索 `Mathlib.Data.Bool.Basic`，将 Modules/07355.s 拖到 Rebuild.cmd，或复制页面里的命令。

`lean-table` 进一步把文件头、节表和字符串表写成汇编字段。Windows 与 Linux 对全部 29,004 份清单做了批量回装，逐字节核对了 2,174,071,608 个原始目标字节。再从解压包恢复了两套 .o 目录。98,303,015 个非执行数据与间隙字节仍以 .hex 保留。原有 lean-symbol 和 lean-library 继续保留。

## 第 149 阶段 · 符号表怎样改变调用目标

[汇编和自测说明](linux/SYMBOL.md) · [验收记录](tests/symbols/results.json) · [对调符号的脚本](tools/symbol_demo.py)

`lean-symbol` 在 x86-64 汇编中读写 COFF 和 ELF 的主符号、节辅助记录、弱引用与文件名。Windows 上逐个导出并回装 29,004 个普通目标文件，全部与原件逐字节一致。另一个检查器从二进制独立核对了 6,565,988 个主符号和 2,363,790 个辅助槽，并与先前的 .reloc64 清单对照指令和重定位。

从 Mathlib.Data.Bool.Basic 提取的两段函数体保持不变。只交换两处符号名称偏移，链接后的调用目标就从三元异或变成了进位。Windows 和 Linux 分别执行了两种版本，八个输入的结果掩码均从 150 变成 232。解压本地 LeanAsm-Symbols-Full.zip，打开 Index.html 检查变化，或在 Windows 运行 Win7-Test.cmd，在 Linux 运行 sh Linux.sh。Windows 7 SP1 x64 仍待实机运行。

## 第 148 阶段 · Windows 链接库与启动对象

[重建步骤](windows/LIBRARY.md)和[验收结果](tests/libraries/results.json)覆盖 29 个库与 3 个启动对象。Windows 和 Linux 均从汇编还原了相同的 66,062,337 字节。14,001 个成员可单独查阅。普通对象中有 374,868 条显式重定位记录。现代 Windows 完整包用两个起始程序重建两代工具，再链接 Lean、Lake 和 Elan。Windows 7 x64 请使用独立的 [Win7-Test.cmd](tests/libraries/Win7-Test.cmd) 自测。

## 第 147 阶段 · 把重定位记录接到完整程序

[重建步骤和验收说明](tools/REPACK.md)从同一个 Mathlib 调用出发，展示 .o 文件里的指令、符号和重定位表如何一同参与重新链接。Windows 和 Linux 宿主都已导出并重建两边各 12,120 个模块。运行时与 Elan 另有 1,131 个支持对象。[离线查询页生成器](tests/repack/viewer.py)可从两平台的 28 份样本还原全部 27,275 处引用。

完整 Windows 包以两个程序为起点，重复生成 44 个工具对象与 9 个工具，随后重建 Lean、Lake、Elan。Linux 包在两端产生相同的七个 Linux 程序。在 Linux 上运行了新生成的 Lean、Lake 和 Everything。两套程序均通过新证明、错误证明和 264 个计算结果的检查。大包仍依赖固定版本和参考链接布局。小包支持 [Windows 7 x64 自测](tests/repack/README.txt)，当前只有现代 Windows 实测和兼容性静态检查。[完整结果](tests/repack/results.json)列出了实际运行范围。

## 第 146 阶段 · 一条调用如何变成两个不同的程序

[重定位记录和实验](linux/RELOC.md)把 COFF 和 ELF 的重定位表也写成汇编。用项目自己的工具从真实 Mathlib 模块提取 `Bool.xor3` 和 `Bool.carry`。同一平台的两份调用方在链接前只有一个字节不同，链接后的程序分别算出和位与进位。Windows 和 Linux 各用 8 种输入复验这两个程序。

在 25,371 个目标上重建完整文件，独立核对 31,794,890 条重定位。同时按名称提取 24,246 对没有代码重定位的函数，逐份比较 48,492 段汇编。[结果](tests/reloc/results.json)与[查询页生成方法](linux/RELOC.md#按函数检索)附在仓库中。节头、符号表、字符串表和部分非代码数据仍按原始字节保留。

## 第 145 阶段 · 从目标文件按名字取出一个函数

[函数提取和两条汇编路径](linux/SLICE.md)用同一份 `Mathlib.Data.Bool.Basic` 比较 Clang 和 GCC。在 Windows 和 Linux 里各取五种 `Bool.xor3`，从完整 COFF 或 ELF 中找到起止位置，把恢复的指令装入已核对的调用模板。十个程序的 80 个结果与异或真值表相同。还核对了两种平台的 18 个完整目标文件，包含 GCC 生成的栈保护检查。

Windows 小包运行 `Win7-Test.cmd`，Linux 运行 `sh Linux.sh`。可用 `Index.html` 选择输入位和编译选项，对照原位置与调用模板位置。GCC 对照脚本从已生成的 C 开始。完整目标文件和单个函数的适用范围不同，含重定位的函数仍要保留调用方、被调用方及数据。见[固定样本摘要](tests/slice/expected.json)及[复验记录](tests/slice/results.json)。

## 第 144 阶段 · 在两种系统上从汇编链接七个 Linux 程序

[固定布局链接器](linux/PIE.md)从 ELF 目标和静态库取出代码，处理 6 种代码重定位，生成 PLT 跳板。在 Windows 和 Linux 上重建了 lean、lake、leanir、leanchecker、leanexport、leanc 和 everything。七份成品与 LLVM 参考输出分别逐字节相同。实际执行覆盖证明导出和回放、生成 IR 和 C、264 组 Mathlib 结果以及预期拒绝。

源码构建可运行 `make -C linux test-pie` 或 `python -B windows/build_pie.py --out pie-win`。已有[小包](tests/pie/README.txt)可重建三元异或示例。[完整包](tests/pie/FULL.txt)从 12,120 个模块和运行支持重新建库并链接。包内重建无需 LLVM。生成新布局仍依赖参考链接，布局保留符号绑定和非执行区字节。Windows 7 x64 只做小包静态检查，提供实机自测。详见[核对数据](tests/pie/results.json)。

## 第 143 阶段 · Windows 离线包与从 Lean 到机器码的对照

在解压后的 `LeanAsm` 文件夹打开 `Start.html`。[Windows 离线包说明](windows/DISTRIBUTION.md)列出了命令、离线输入和复现条件。两版共享的自测只使用随包程序与 Windows 系统命令。

| 版本 | 运行 | 清单与顶层校验文件 | 在本机检查 |
| --- | --- | ---: | --- |
| Windows x64 便携版 | `Win7-Test.cmd` | 3,071 | 29 组 |
| 现代 Windows x64 完整版 | `Test-All.cmd` | 91,269 | 50 组，含上面 29 组 |

`Bool-Test.cmd` 读取真实的 Mathlib COFF 和 ELF 模块，从新恢复的汇编分别取出 16 条指令，重建两个调用程序。在 Windows 上实际运行三元异或，八种输入的结果组成 `0x96`。完整版的 `Bool-Compile.cmd` 先从 Lean 重编译。比较同一平台的直接目标、编译器输出的汇编重新组装的目标、从目标文件恢复汇编再组装的目标，三份文件逐字节一致。Lean 生成的 C 保留计算，复查证明仍需保留源文件和编译后的模块记录。

[独立汇编校验器](windows/VERIFY.md)可以分开查程序、目标文件、汇编、Lean、C、编译后模块与库。完整版另附三份转存分卷的生成与合并脚本。Windows 7 x64 兼容范围仅涵盖便携版的静态检查，160 个 EXE 与 DLL 通过，实机结果待验证。

## 第 142 阶段 · 从完整静态库导出汇编并重建 Lean、Lake 和 Elan

[lean-fixed](tools/FIXED.md) 在 Windows 和 Linux 都能读写本项目两种目标格式的模块库。每个目标有 12,115 个库成员和 5 个程序入口。重新组装后，全部 24,240 个模块对象、两套索引与静态库逐字节匹配。运行支持与 Elan 的 1,131 个对象另行核对。详见[全量数据](tests/export/FIXED-STATS.json)和[三条路径的 Bool.xor3 示例](tools/FIXED.md#两种-s-有什么区别)。

小包运行 Win7-Test.cmd 或 `sh Linux.sh`。Windows 完整包在现代 Windows x64 上执行 Build.cmd，从 3 个引导程序、13,153 份汇编和配套输入重建工具链。Linux 全库包运行 Full.cmd 或 `sh Full.sh`，得到模块静态库和运行支持。Linux 的 7 个上游程序另用 LLVM 和指定系统文件完成了链接。固定映像的重建与手写编译器、证明内核的功能覆盖分别验收。

## 第 141 阶段 · 在 Windows 和 Linux 从同一份汇编重建 Linux 程序

[手写 ELF 链接器](linux/ELF-LINK.md) 直接从 177 份汇编源重建 2 份静态库、38 个程序和 7 个 Elan 入口。Windows x64 可以交叉生成全部 224 个 Linux 文件，并重建自身的 5 个 Windows 工具。Linux 用第一轮的汇编器与链接器再做一轮。两端的输出都跟独立的 GNU 对照逐字节核对。重建过程无需调用 GNU as、ar、ld、objcopy、Python 或官方 Lean。

在独立包中，Windows 运行 `Win7-Test.cmd`，Linux 运行 `sh Linux.sh`。想复核 Windows 交叉生成的结果，把产物里的 Second 目录复制到 Linux，再运行 `sh Linux.sh "/path/to/Second"`。源码构建和 96 组对照、31 组预期拒绝见[复验命令](linux/ELF-LINK.md)。初始工具和对照由 GNU 工具构建。

## 第 140 阶段 · 手写汇编从原始模块重建依赖图

[lean-edges](lean4/EDGES.md) 直接读取 .olean 及其附属文件。与 [lean-axioms](lean4/AXIOMS.md) 配合，从导入解析到最短公理路径均可用汇编程序离线完成。Windows 和 Linux 对 6 组完整导入与 1 个小样本核对了模块顺序、图文件及公理位集。样本的 4,504 个声明还逐条比对了类型、正文和构造函数引用。

Windows 运行独立包中的 `Win7-Test.cmd`，Linux 运行 `sh Test-Edges.sh`。打开 Index.html 看 `funext` 和 `Nat.add_zero`。完整库可另用 Check-Library.cmd 或 Check-Library.sh 验算。上述步骤需要已有的模块数据。证明类型检查、依赖遍历和运行时代码重组各有独立验收。

## 第 139 阶段 · 从定理追到公理

[依赖查看器](lean4/AXIOMS.md)支持按模块名与定理名查找记录，显示公理集合与最短引用路径。手写汇编程序 `lean-axioms` 读取直接引用图。Windows 与 Linux 版对 6 组全量导入、1 个小样本的输出一致。按模块首次覆盖组保留 585,804 条定理记录，可查看 1,360,011 条最短路径。导入环境影响了 155 条记录，网页保留了不同组的结果。

例如在独立包中运行 `Windows\lean-axioms.exe --path 213440 Classical.choice Graphs\Mathlib.bin`。Linux 使用 `./Linux/lean-axioms --path 213440 Classical.choice Graphs/Mathlib.bin`。第 139 阶段的直接引用通过 Lean 导出。依赖计算和第 138 阶段的证明检查分别统计。

## 第 138 阶段 · 分开核对证明依赖与运行时代码

[同一命题的两种证明](tests/v5/PROPEXT.md)比较了只改动一行证明的两份源码。官方 Lean 给出不同的公理报告，两个版本生成的 C 却相同。Windows 和 Linux 各自的三条目标文件路线均逐字节一致。独立包可运行脚本复验，也可在 Index.html 中搜索有条件通过的记录。

[手写检查器](lean4/cache-propext.inc)只在指定 `--with-propext` 时引入命题外延性的前提。全部 585,804 条记录中保留 15,077 条严格通过，另有 12,591 条依赖这一前提，558,136 条仍未支持。两类成功记录的公理依赖均已用官方 Lean 另行核对。

## 第 137 阶段 · Windows 离线套件

[便携版和完整版](windows/DISTRIBUTION.md)从 Start.html 打开本地导航。先用 Win7-Test.cmd 做 23 组便携测试。完整版的 Test-All.cmd 还会验证官方 SDK、Elan、Mathlib、从 96 份 Lean 源文件到合并程序的构建等，共 42 组。134 份便携 EXE 与 DLL 做了静态检查，Windows 7 x64 实机结果仍待补充。

这次收录了第 129 至 136 阶段的工具与例子。可用离线页面逐指令模拟，也可直接运行手写汇编程序。两套发行包内含 7 个模块的函数对照小样。完整的 12,120 个模块对照另行保存。[独立汇编校验器](windows/VERIFY.md)支持按 .lean、.c、.s、目标文件或 Windows 程序分别复查。

## 第 136 阶段 · 按名称运行与单步查看

[Lean216](lean4/SHELF.md) 在同一个 x86-64 程序中调用 212 个固定函数，支持编号、导出名与批量输入。其余四项保留运行时边界。两端均与原 C 和官方 Lean 运行库产生的 16,324 项结果一致。Windows 完整复验从 96 份 Lean 源码重建 C 和程序。独立包提供离线查看器，按指令对照 Windows、Linux 两种调用约定。

## 第 135 阶段 · 外部调用和长符号

[lean-c-extern](lean4/EXTERN.md) 为剩余的四项生成 COFF 与 ELF 目标。文件系统入口保留调用，三个不可达入口保留无返回行为。216 个固定标量导出中，212 个有独立执行路径，4 个依赖运行时。每个平台还核对了五个完整模块的两种汇编重建结果。

Windows 另有支持 4031 字节符号的可选链接器。全库的 517,741 条公开标签逐批作为测试数据的名称，507 个输出与 GNU ld 逐字节一致并通过执行检查。

## 第 134 阶段 · 消去比较闭包与常量字符串切片

[lean-c-closed](lean4/CLOSED.md) 生成两个独立程序。SignCmp 复用标量编译器编译被捕获的比较函数，JsxChar 将字符串切片编译为字符测试。两个平台各用原始 C 函数体对照 26,607,628 次，Windows 另用官方 Lean 运行库复核。三个完整模块的双平台目标也都从汇编重建。

固定样本中累计 212 / 216 项可生成独立程序，其中两项带非零前提。剩余一项需要文件系统，三项属于不可达分支。范围见[接续说明](CONTINUE_HERE.md)。

## 第 133 阶段 · 从函数名对照两条汇编路线

[离线查看器](tools/FUNCTIONS.md) 可以按模块或公开符号查找 Lean 模块、生成 C、编译器汇编、从 .o 恢复的汇编以及实际机器码。默认示例是 `Bool.xor3`，点选指令即可查看文件中的字节位置。可保存完整原文件。

Windows 和 Linux 各 12,120 份目标已重新恢复汇编并组装。每一份与同平台原目标逐字节相同，24,240 份恢复文本也与旧归档一致。完整版覆盖 517,741 对公开标签，小样版有 7 个模块、624 对标签。这个结果验证的是已有编译产物的往返过程。证明检查和直接从 C 编译的进度分别统计。

## 第 132 阶段 · 从公开函数名定位机器码

[手写汇编工具 lean-span](lean4/SPAN.md) 在 Windows 和 Linux 都能读取两种目标格式。用 `--find` 找符号，`--show` 查看函数的文件位置和字节。两种系统各自检查了同一批 24,240 份目标文件，逐文件的输出一致。

同一模块内共配对 517,741 个公开函数标签，含装箱函数和初始化入口。把每项与生成的 C 和原始反汇编逐一核对，共覆盖 Windows 的 81,210,327 条指令和 Linux 的 81,987,339 条指令。这是对现有编译产物的核验，不能作为整个上游的手写汇编覆盖率。

## 第 131 阶段 · 用汇编扫描 Mathlib 字符

[字符检查器](lean4/CHARS.md) 从 Mathlib 生成的 C 编译四个字符判断，在 Windows 和 Linux 上都用原 C 以及全部 1,112,064 个 Unicode 标量的 Lean 结果交叉核对。解压后可打开 `Inspect.html`，或用 `Windows\MathChars.exe --file Example.lean` 查看行列与码位。清单外字符不一定是语法错误。

四个判断中三个为新覆盖项，固定样本累计 210 / 216，涉及 82 个模块，其中两个函数有非零输入前提。便携自测在 Windows 使用 `Win7-Test.cmd`，在 Linux 使用 `sh Test-Chars.sh`。

## 第 130 阶段 · 把两个尾递归函数编译成位运算

[尾零计数编译器](lean4/CTZ.md)识别 Batteries 浮点模块中的两个非零辅助函数。Windows 和 Linux 每个平台都与原 C 代码比对 35,126,784 次，用 768 次额外检查验证截断后的零输入。独立程序在零输入时返回 256。Lean 证明覆盖循环终止和位运算公式，另有 576 个结果用于机器码复验。

固定样本中原有 205 项，加上这两个有输入前提的函数，共 207 项，涉及 82 个模块。Windows 用 `Win7-Test.cmd`，Linux 用 `sh Test-Ctz.sh`。完整目标文件的两种汇编见包内 `Modules`，选中函数见 `Selected`。

## 第 129 阶段 · 比较 Mathlib 的两种转换模式

[小自然数辅助函数](lean4/TAGS.md)让手写汇编编译器处理 `Mathlib.Tactic.DepRewrite` 的模式比较。两个平台各核对 65,536 对字节输入，Lean 另行证明两种实际构造器的顺序。固定标量样本中共支持 205 / 216 个导出。原始 C 和整模块的 Windows、Linux 对象均能从第 128 阶段完整工具链重新生成。

## 第 128 阶段 · 在一个 Windows 目录里复现五个实验

解压[Windows 离线包](windows/DISTRIBUTION.md)后打开 `LeanAsm/Start.html`。便携版运行 `Win7-Test.cmd`，覆盖 16 组。现代 Windows 完整版运行 `Test-All.cmd`，含便携部分共 29 组。两版都能用三个汇编工具从 157 份汇编重建 38 个程序与 7 个 Elan 别名，再用重建结果重复一次。Windows 7 x64 只作便携组件的静态兼容检查，目标机仍需自测。

新版[汇编校验器](windows/VERIFY.md)可用 `--objects` 只核对清单中的 .o 和 .obj，便携版 37 个、完整版 48 个。手写内核与查询器已同步到第 125 阶段。[八组证明样例](tests/v5/EXAMPLES.md)在 Windows 与 Linux 各有 104 条通过、21 条暂不支持。完整上游 SDK 和手写汇编子集的能力边界见[接续说明](CONTINUE_HERE.md)。

## 第 127 阶段 · 计算列表中的符号变化次数

[符号计数器](lean4/SIGNS.md)把两个跨文件编译的 Mathlib 函数与汇编入口链接起来。在包内运行 `Windows\SignChanges.exe --trace +0-++-` 或 `./Linux/signs --trace +0-++-`，可看到符号改变了三次。Lean 证明了递推算法与 Mathlib 定义一致。两个平台的程序分别通过全部 6,561 种八位序列的对照测试。

## 第 126 阶段 · 让汇编编译器读取两个模块

[跨文件调用](lean4/PAIRS.md)从四个真实 Lean 模块编译出两组符号与跟踪状态判断函数。两平台分别通过 106,582,299 次与 C 实现的结果比较，固定标量样本中已有 204 / 216 个导出通过。另对四个完整模块逐一重建 Windows 和 Linux 目标，包括从目标文件恢复汇编的路径。

## 第 125 阶段 · 在归约前比较表达式结构

[汇编内核](tests/v5/CONGRUENCE.md)在相同访问预算下通过了 `Nat.succ_mul`、`Nat.mul_comm` 等 [1,081 条新记录](tests/v5/CONGRUENCE.tsv)。完整导入图中共通过 15,077 / 585,804 条，保留前版所有通过项。用[定理索引](tests/export/LOOKUP.md)对照五个阶段的结果。三条 UInt 证明处在中间表达式深度上限，已加入单独回归。

## 第 124 阶段 · 复用闭合表达式的归约结果

[新旧内核对照](tests/v5/REDUCTIONS.md)增加 `Nat.pow_pos`、`Nat.sub_lt`、`Nat.add_left_comm` 等 257 条通过项。手写内核在 585,804 条定理记录中通过 13,996 条，另有 571,808 条暂不支持。前版通过项全部保留。用[定理索引](tests/export/LOOKUP.md)查看结果和模块编号，或在新实验包中重新检查证明。

## 第 123 阶段 · 一次解压，运行三组从 C 到机器码的实验

[Windows 离线包](windows/DISTRIBUTION.md)增加 `Start.html`、从 C 编译、Mathlib 字节函数和八位加法器。便携版有 14 组自测，完整版再加 11 组，包含在本机重建两个 Mathlib 模块。解压后可直接运行 `Win7-Test.cmd` 或 `Test-All.cmd`。

[独立校验器](windows/VERIFY.md)支持校验压缩包、整个解压目录、汇编文件或 EXE 和 DLL。程序由两份汇编目标链接，可用包内的三个工具重新组装并比较机器码。第 123 阶段发布清单和程序源码分开保存，见[固定记录](windows/verify-packages.json)。

## 第 122 阶段 · 把 Mathlib 的异或与进位编成八位加法器

[八位加法器](lean4/FLOW.md)从 Lean 输出的 C 中分别编译 `Bool.xor3` 和 `Bool.carry`，再把两个目标文件与汇编入口链接。Windows 和 Linux 上的 131,072 组结果都与 Lean 一致。输入 `255 1` 得到 `0 1`，分别表示低八位与进位。包内的 `Demo.html` 可以逐位翻转输入并查看机器码。

新增局部跳转支持。固定样本从 193 项增加到 200 项，剩下 16 项按预期拒绝。两个平台各与原 C 函数体做了 106,515,995 次比较。详见[支持范围与复现步骤](lean4/FLOW.md#局部跳转的范围)。

## 第 121 阶段 · 从真实 Mathlib 函数生成独立程序

[从 Mathlib.Data.UInt 到机器码](lean4/SCALAR.md)用手写汇编从 Lean 输出的 C 中读取标量函数。两个本机链接器把六份对象和一个入口合并为独立的 Windows 与 Linux 程序。对字节 0 到 255 的全部 1,536 项输出与 Lean 比较，另按目标核对完整模块的三种构建方式。离线包中打开 `Demo.html` 可切换平台，逐行查看机器码。

固定签名筛出 216 个候选，193 个通过，23 个按预期拒绝。两平台分别完成 72,633,883 次原 C 函数与汇编实现的返回值对照。参见[样本范围和复验步骤](lean4/SCALAR.md#库样本与独立验证)。

## 第 120 阶段 · 用手写汇编读取 Lean 生成的 C

[独立示例](lean4/FROM-C.md)从 `Arith.c` 选取 `l_mix`，直接生成 `.s`、`.o` 或本机程序。在 Windows 和 Linux 上，输入 `7 2` 得到 `22`，改动 C 中的一位数字后得到 `32`。13 个 UInt64 函数各测 64 组参数，核对直接编译、经 C 编译以及官方 Lean 的结果。仅支持固定形式的未装箱直线计算。

## 第 119 阶段 · Windows 便携版与完整版

[Windows 离线包](windows/DISTRIBUTION.md)把定理查询、序关系证明复查、两平台的模块数据和工具重建放在同一目录。便携包解压后双击 `Win7-Test.cmd`，运行 11 组测试。现代 Windows 完整包双击 `Test-All.cmd`，共 20 组，含 Lean 4.39、Mathlib、Elan、三程序重建以及真实 Nat 模块的 C 和两套汇编。每次测试写到单独的目录。

## 第 118 阶段 · 从三个程序重建 Lean、Lake 和 Elan

在现代 Windows x64 上，解压 `LeanAsm-Bootstrap.zip` 后双击 `Build.cmd`。[重建说明](windows/BOOTSTRAP.md)列出了每一步的输入和验收方法。脚本只使用随包的三个起始程序和系统工具，先从 42 份汇编连续两次重建七个工具，再由新工具读取 12,326 份 Lean 相关汇编和 785 份 Elan 汇编。核对 204 项输出后，运行新生成的 Lean 4.39、Lake 和 Elan 4.2.4。

[示例](examples/Rebuilt.lean)比较了两种传递性证明。两版生成的 C 和 IR 逐字节相同，私有分片不同，手写汇编检查器独立检查了两份证明。另一份调换参数的示例被编译器拒绝。另有[两套平台的代码对照](windows/proof-code/Compare.cmd)，分别测试只改证明和只改计算时目标文件的变化。上游程序的复现依赖固定版本的布局信息，手写内核的支持范围仍见第 117 阶段。

## 第 117 阶段 · 用汇编检查 Nat.le_trans

[序关系证明实验](tests/v5/HISTORY.md)在同一批 Lean 4.39 分片上运行两版手写检查器。`Init.Prelude` 从 72 条增加到 97 条，`Init.Data.Nat.Basic` 从 89 条增加到 159 条。对新增的 95 个证明逐个替换错误的证明体，检查器都拒绝。还可以用[同一计数类型上的两种关系](tests/v5/History.lean)测试它如何区分不同的声明。

完整导入图共 585,804 条，手写检查器通过 13,739 条，其中 Mathlib 8,113 条。[新增 302 条](tests/v5/HISTORY.tsv)，保留原有通过项，另有 572,065 条暂不支持。用[定理查询程序](tests/export/LOOKUP.md)可读取第 113、114 和 117 阶段的三份离线索引。

## 第 116 阶段 · 用三个汇编程序重建 Windows 工具

[纯汇编构建实验](windows/ASSEMBLY-BUILD.md)增加手写的 x64 链接器。解压 `LeanAsm-Assembly-Build.zip`，双击 `Win7-Test.cmd`。只用包内的汇编器、目标文件读取器和链接器加上系统命令，就能从 157 份汇编生成 38 个程序和 7 个 Elan 别名，包括三个工具本身。脚本再用第一轮生成的工具重建一次，逐字节核对两轮结果，最后用新生成的 `lean.exe` 编译两个 UInt64 示例。

开发机另用 GNU binutils 从手写源码构建，两个链接器的 38 个输出全部相同。范围限于本仓库的 Windows 工具集，使用的 Intel 汇编保留了目标文件布局。Windows 7 x64 仍需在目标系统运行自测。

## 第 115 阶段 · 用项目汇编器重组 Windows 工具

[自重建实验](windows/SELF-REBUILD.md)把 Windows 工具构建的全部 160 个目标文件导出为 279,775 行 Intel 汇编。双击独立包中的 `Win7-Test.cmd`，用项目自带的两个 x64 程序重组 160 份 COFF 并核对摘要和汇编原文。包中包含汇编器自身的汇编代码。

开发机再用 GNU ld 链接这些重组的目标文件，37 个程序和 7 个 Elan 别名逐字节匹配。此处验证的是本项目的 Windows 工具集。官方 Lean、Elan 和 Mathlib4 的构建范围另见[离线套件](windows/SUITE.md)。

## 第 114 阶段 · 直接用汇编复核 Nat.add_comm

解压 `LeanAsm-Kernel.zip`，Windows 运行 `Win7-Test.cmd`，Linux 运行 `sh Test-Kernel.sh`。新版可直接读取 Lean 4.39 的证明，在原有的 10 万次访问上限内检查 `Nat.add_comm`、`Nat.add_assoc` 等定理。查看[运行方法与复现实验](tests/v5/ASSOCIATIVE.md)和[逐条增量](tests/v5/ASSOCIATIVE.tsv)。

保留完整依赖后，手写检查器通过 13,437 条，其中 Mathlib 8,015 条。与上版相比新增 219 条，旧版通过的定理全部保留。还有 572,367 条尚无法判定。更新后的[查询工具](tests/export/LOOKUP.md)可同时读取第 113 和 114 阶段的索引，按名查询保存的结果。

## 第 113 阶段 · 用汇编按定理名查找模块

在 [Windows 和 Linux 共用的查找工具](tests/export/LOOKUP.md)中，用同一个程序查离线报告和提取汇编。解压 `LeanAsm-Theorems.zip`，在 Windows 上双击 `Find-Theorem.cmd` 或在命令行输入以下命令。

```bat
lean-module.exe --theorem Theorems.tsv Eq.symm
lean-module.exe --proofs Theorems.tsv m007978
```

Linux 上使用 `./lean-module`。查询 `Eq.symm` 得到 `m000655` 和 `Init.Prelude`。把编号交给 [`--extract`](tests/export/EXTRACT.md)，即可从对应平台的模块包提取可重组的汇编、二进制目标文件和指令清单。证明通常会被编译器擦除。

[共用汇编代码](lean4/module-proofs.inc)核对索引后查询第 110 阶段的 585,804 条定理记录，保留全部同名条目。当前通过数仍为 13,218。新版查找工具单独打包，第 112 阶段的完整包和便携包可以继续使用。

## 第 112 阶段 · 在 Windows 套件中试用新编译器

[现代 Windows 完整版和便携版](windows/SUITE.md)均含第 111 阶段的小型编译器、[区间实验](tests/uint64/window/README.txt)和第 110 阶段的[125 条定理样例](tests/v5/EXAMPLES.md)。请将各包解压到独立的新目录。

* 想看整个过程，可打开 `LeanAsm-Window\Index.html` 逐步查看条件跳转。运行 `LeanAsm-Window\Test-Window.cmd` 重新生成目标文件、汇编和程序，核对 32 组输入。
* 在现代 Windows 上，完整版的 `Test-All.cmd` 执行十七组离线自测，包含从汇编重建 Lean 与 Elan、从 Lean 经 C 编译和从已有 C 重新编译。
* 在 Windows 7 x64 上请用便携版的 `Win7-Test.cmd`。八组自测在本机 Windows 11 执行，44 个便携 PE 文件做了静态检查。Windows 7 实机结果仍待补充。
* 在 Linux x86-64 上继续使用独立的 [Linux 工具包](linux/README.md)。区间实验和定理样例也各有独立的跨平台 ZIP。

## 第 111 阶段 · 直接编译复合条件

[手写汇编编译器](lean4/uint64-compiler.s) · [运行和打包](lean4/UINT64-COMPILER.md#不经过-c-的区间判断) · [命令行测试](tests/uint64/conditions.py)

```lean
def inWindow (x lo hi : UInt64) : UInt64 :=
  if (lo ≤ x ∧ x < hi) ∨ (hi < lo ∧ (x ≥ lo ∨ ¬ hi ≤ x)) then 1 else 0
```

[Window.lean](examples/Window.lean) 判断一个值是否位于左闭右开的无符号区间。下界超过上界时区间跨过零。输入 `0 18446744073709551615 1` 输出 `1`，把第一个数改为 `1` 时输出 `0`。直接编译支持在条件中使用 `∧`、`∨` 和 `¬`，按优先级生成短路跳转。每个分支仍须通过编译检查。

[离线实验](tests/uint64/window/README.txt)演示三条编译路径。小型汇编编译器直接生成 COFF 或 ELF。完整 Lean 编译器使用加了输入输出入口的 [WindowMain.lean](examples/WindowMain.lean)，先生成 C，再编译成目标文件。第三次直接读取已有的 C。每条路线都能查看可重组的汇编。测试在同一路线中按字节比较文件，在不同路线间对照同一函数的返回值。

## 第 110 阶段 · 在相同的绑定环境中复用类型推导

[汇编实现](lean4/core-open.inc) · [跨环境反例](lean4/core-open-test.inc) · [复验步骤](tests/v5/SCOPED.md) · [新增的 49 条定理](tests/v5/SCOPED.tsv)

手写汇编检查器现在可以复用带局部变量的子项。它保留每个相关变量的类型，沿依赖向外检查，最多保存四层。上下文不同或依赖更深时，继续常规推导。每次检查的访问预算仍为 100,000 次。

完整导入图下通过 **13,218 / 585,804** 条，其中 Mathlib 7,928 条。原有通过项全部保留。其他 572,586 条暂不支持，拒绝 0 条。新增的定理来自 Lean SDK、Mathlib 和 Batteries。

第 110 阶段的[跨平台样例包](tests/v5/EXAMPLES.md)增加了 `Scoped` 模块，可以直接观察绑定深度的影响。8 个模块共 125 条定理，103 条通过，22 条暂不支持。第 109 阶段的两份 Windows 套件保留原来的 114 条样例和原检查器。

## 第 109 阶段 · Windows 离线套件

[完整包和便携包的使用与打包方法](windows/SUITE.md) · [Windows 工具](windows/README.md) · [Linux 工具](linux/README.md)

在现代 Windows x64 上解压完整包并运行 `Test-All.cmd`。十五组测试包括从汇编重建 Lean 和 Elan、对照两条编译路线，以及[用不同证明生成同一份机器码](windows/proof-lab/README.txt)。两个包均含第 108 阶段的汇编检查器和 114 条离线定理样例。检查器应给出 94 条通过、20 条暂不支持、0 条拒绝。

在 Windows 7 x64 上请用便携包，运行 `Win7-Test.cmd` 做七组自测。便携包内 42 个 PE 文件通过了静态检查，尚需 Windows 7 x64 实机验证。完整包使用现代 Windows 工具链。

## 第 108 阶段 · 封闭表达式的类型推导

[实现和复验](tests/v5/INFERRED.md) · [手写汇编](lean4/core-cache.inc) · [431 条新增定理](tests/v5/INFERRED.tsv) · [各库汇总](tests/v5/LIBRARY_RESULTS.tsv)

完整导入图中，汇编检查器通过 **13,169 / 585,804** 条定理，其中 Mathlib 7,902 条。上次通过的 12,738 条全部保留，新增 431 条，暂不支持 572,635 条，拒绝 0 条。

一次内核检查中，可以复用同一封闭表达式对象的推导结果。按名称检查时也使用导入图索引。第 108 阶段的[离线样例](tests/v5/EXAMPLES.md)中，`Shared.depth10` 也通过了，114 条样例合计 94 条通过、20 条暂不支持。

## 第 107 阶段 · 对照定理证明与机器码

[Windows 实验说明](windows/proof-lab/README.txt) · [离线证明样例](tests/v5/EXAMPLES.md) · [按库统计](tests/v5/LIBRARY_RESULTS.tsv)

同一个加法交换律有多种证法。两个程序导入 Mathlib，分别用 `Nat.add_comm x y` 和 `Eq.symm (Nat.add_comm y x)`。用完整 Windows 套件运行 [Test-Erasure.cmd](windows/proof-lab/Test-Erasure.cmd)，可看到两份 `.olean` 不同，而生成的 C、COFF、可重组汇编、反汇编清单和 EXE 逐字节相同。把证明换成 `by rfl`，Lean 会在生成 C 之前报告错误。

第 107 阶段的汇编检查器可以读取当时的离线包中的 7 组证明样例。总计 114 条定理，93 条通过，21 条触及目前的实现边界。样例中的逐条结果可与包内参考报告比较。

## 第 106 阶段 · 复用同一轮证明检查中已验证的声明

[复核方法和边界](tests/v5/SHARED.md) · [手写汇编](lean4/cache-local.inc) · [重复引用样例](tests/v5/Shared.lean)

在完整导入图的 585,804 条定理中，独立汇编检查器通过 **12,738 条**，其中 Mathlib 7,682 条。此前通过的 12,418 条全部保留。新增 320 条，暂不支持 573,066 条，拒绝 0 条。这里统计的是对证明的检查，目标文件的组装和字节核对另行统计。

## 第 105 阶段 · Windows 离线自测与两条编译路线

[完整包和便携包说明](windows/SUITE.md) · [从 Lean 开始的示例](windows/suite/WithMain.lean) · [打包程序](windows/suite.py)

在现代 Windows x64 打开完整包，双击 `Compare-Routes.cmd`。用 7 和 2 计算 `(x - y) * 3 + x`，两条路线都输出 **22**。将汇编中的乘数改为 5，两边都输出 **32**。脚本还从修改过的 Lean 源码重新生成目标文件，逐字节核对修改效果。

| 路线 | 生成过程 | 怎样核对 |
| --- | --- | --- |
| 手写汇编编译器 | UInt64 子集 → COFF → 汇编 → COFF → EXE | 原始目标文件和重组结果相同，改乘数后与新 Lean 源码生成的目标文件相同 |
| Lean 4.39 | Lean → C → COFF → 汇编 → COFF → EXE | 核对原件、重组结果和从 C 开始的构建，再对照修改后的目标文件与程序 |

两种编译器可以选用不同的指令。字节比较在每条路线内部进行。Lean 的 C 后端会擦除证明，独立检查定理仍要保留 `.olean` 等数据。便携包附有 `Win7-Test.cmd`。它在 Windows 上也能检查 Linux 的 ELF64 样例。

## 第 104 阶段 · 用汇编批量校验模块包

[完整核验流程](tests/export/EXTRACT.md) · [Windows 和 Linux 共用的汇编代码](lean4/module-audit.inc)

```bat
lean-module.exe --verify-all LeanAsm-Modules-Windows-x64.zip
lean-module.exe --verify-all LeanAsm-Modules-Linux-x64.zip
```

Linux 使用 `./lean-module`。每条命令检查 36,383 个文件，包含 12,120 组汇编、目标文件、指令清单，以及索引、许可证等 23 个文件。程序先校验内置摘要对应的文件清单，再逐个解压和核对内容。可先运行 `--verify-all Example.zip`，示例通过会显示 4 个文件。操作只读取 ZIP，无需 Python 或外部解压工具。证明检查范围见[第 101 阶段](tests/v5/RIGID.md)。

## 第 103 阶段 · 用手写汇编从 ZIP 直接取出模块

[离线自测、构建和使用说明](tests/export/EXTRACT.md) · [Windows 入口](windows/lean-module.s) · [Linux 入口](linux/lean-module.s)

选择一个模块，就可以取出 `Code.s`、`Module.o` 和 `Listing.txt`。两套命令共用[目录读取](lean4/module-zip.inc)和[索引查询](lean4/module-index.inc)代码，在写入前核对固定索引与三个文件的 SHA-256。Windows 版可以直接读取 Linux 包，Linux 版也能读 Windows 包。提取时无需安装 Python、Lean 或任何第三方解压工具。

```bat
lean-module.exe --find LeanAsm-Modules-Windows-x64.zip Mathlib.Data.UInt
lean-module.exe --extract LeanAsm-Modules-Windows-x64.zip m007978 WinUInt
```

## 第 102 阶段 · 从目标文件查看、修改和重组汇编

[两种目标格式的操作示例](tests/export/MODULES.md) · [ELF 清单](tests/export/Demo-ELF.txt) · [离线目录生成器](tests/export/module_catalog.py)

Windows x64 可用 `lean-elf.exe` 读写 Linux ELF64 目标文件。Linux 与 Windows 现在共用一份 x86-64 指令列表输出代码。清单列出节内偏移、文件偏移、指令字节和重定位。需要修改程序时，编辑同一模块的 `.s` 文件，再汇编成 `.o`。

以 `Mathlib.Data.UInt` 为例，Windows 包中有 2,265 条指令和 651 项重定位，Linux 包中有 2,255 条指令和 618 项重定位。两个平台各有 12,120 条索引记录，都已经逐项验证重组后的目标文件和恢复的汇编源码。这里统计的是可执行代码。证明检查的范围仍见[第 101 阶段报告](tests/v5/RIGID.md)。

## 第 101 阶段 · 减少重复检查，保留引用深度限制

同一条证明多次引用一个定义时，汇编检查器可以复用已经通过的通用检查。每次调用所用的具体宇宙层级、类型和证明仍需核对。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **12,418 条**，其中 Mathlib 7,523 条。比上一阶段新增 1,536 条，保留了之前通过的 10,882 条。暂不支持 573,386 条，拒绝 0 条。

[六个离线样例和两套自测脚本](tests/v5/EXAMPLES.md) · [Rigid.lean 示例和测试步骤](tests/v5/RIGID.md) · [逐库结果](tests/v5/LIBRARY_RESULTS.tsv) · [不同导入方式的差异](tests/v5/proofs.md)

## 第 100 阶段 · 根据构造器判断命题的索引

`Int.NonNeg` 把一个整数作为索引。汇编程序现在能核对这类命题的引入规则，并在证明其他命题时使用它。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,882 条**，其中 Mathlib 6,724 条。比上一阶段新增 6 条，保留了之前通过的 10,876 条。暂不支持 574,922 条，拒绝 0 条。

[Indexed.lean 示例和测试步骤](tests/v5/INDEXED.md) · [逐库结果](tests/v5/LIBRARY_RESULTS.tsv) · [不同导入方式的差异](tests/v5/proofs.md)

## 第 99 阶段 · 带上界证明的记录

`Fin n` 含一个自然数 `val` 和一个 `val < n` 的证明。现在可以检查这一类两个字段相互依赖的记录，包括读出证明、重建记录和使用递归器。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,876 条**，其中 Mathlib 6,724 条。比上一阶段新增 180 条，保留了之前通过的 10,696 条。暂不支持 574,928 条，拒绝 0 条。

[Bounded.lean 示例和测试步骤](tests/v5/BOUNDED.md) · [逐库结果](tests/v5/LIBRARY_RESULTS.tsv) · [不同导入方式的差异](tests/v5/proofs.md)

## 第 98 阶段 · 带固定输入类型的转换和运算

`NatCast A` 的字段可以把自然数送入类型 `A`。这次扩展还覆盖左右两个位置上带固定类型的运算，例如自然数幂和自然数倍数。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,696 条**，其中 Mathlib 6,639 条。比上一阶段新增 155 条，保留了之前通过的 10,541 条。暂不支持 575,108 条，拒绝 0 条。

[DataFields.lean 示例和测试步骤](tests/v5/DATA_FIELDS.md) · [逐库结果](tests/v5/LIBRARY_RESULTS.tsv) · [不同导入方式的差异](tests/v5/proofs.md)

## 第 97 阶段 · 三个类型参数的二元运算

同一个二元运算可以接收两种类型，再返回第三种类型。例如 `HAdd A B C` 的字段类型是 `A → B → C`。汇编检查器现在能检查这类结构的投影、构造、递归器和 η 规则。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,541 条**，其中 Mathlib 6,554 条。比上一阶段新增 996 条，保留了之前通过的 9,545 条。暂不支持 575,263 条，拒绝 0 条。

[Heterogeneous.lean 示例和测试步骤](tests/v5/HETEROGENEOUS.md) · [逐库结果](tests/v5/LIBRARY_RESULTS.tsv) · [不同导入方式的差异](tests/v5/proofs.md)

## 第 96 阶段 · 顺序读取完整依赖图

用手写汇编把 Lean 4.39 缓存及依赖封装成一个[二进制流](tests/v5/PACKED_LIBRARY.md)，可在 Windows 和 Linux 之间传递。接收端逐片验证，重建导入图，再独立检查证明。下面的例子在 Windows 便携包根目录的新 cmd 窗口中执行，请使用空闲的输出文件名。

```bat
set "LEAN_PATH=examples\v5"
bin\lean-v5-check.exe --pack-library --lean-path < examples\v5\modules.nul > graph.bin
set "LEAN_PATH="
bin\lean-v5-check.exe --packed-library < graph.bin
```

在同一份快照中，汇编写入器从 12,120 个模块生成 8,166,129,705 字节。另从整合包中的原始分片独立生成一次，两个流的 SHA-256 一致。顺序输入和直接打开文件时，585,804 条定理的名字、顺序、状态、诊断和模块汇总逐字节相同。其中 9,545 条通过，576,259 条暂不支持，拒绝 0 条。三组小样本在 Windows x64 和 Linux x86-64 之间也逐字节吻合。

## 第 95 阶段 · 在汇编内核中核验小自然数证明

[离线样例](tests/v5/SMALL_NAT.md)把 `2 = Nat.succ (Nat.succ Nat.zero)` 交给手写汇编程序。带样本的便携包已包含所需分片。在 Windows 命令提示符中运行以下命令，成功时退出码为 0。

```bat
bin\lean-v5-check.exe --explain examples\Nat\SmallNat.olean SmallNat.t Init.Prelude=examples\Nat\Init\Prelude.olean
```

把 `SmallNat.t` 换成 `--all`，13 条定理中 12 条通过。剩下的 `SmallNat.over` 使用 65，超过当前上限 64。程序会标明停在字面量检查处，返回 1。另有 8 个替换了证明体的反例均被内核拒绝。

Windows 上对 [12,120 个模块](tests/v5/LIBRARY_RESULTS.tsv)加载完整导入图，汇编内核独立通过 **9,545 / 585,804** 条，比第 94 阶段增加 **2,376** 条。其中 Mathlib 增加 1,326 条，Lean SDK 增加 947 条。之前通过的 7,169 条全部保留。其余 576,259 条暂不支持，拒绝 0 条。[上游内核重放](tests/v5/README.md)单独统计。Windows 便携包在本机通过 331 项自测和 4 项补充测试，Linux x86-64 在离线虚拟机中通过构建、回归测试和包内自测。

## 第 94 阶段 · 用汇编定位定理检查的停止位置

手写的 `lean-v5-check` 增加 [`--explain` 选项](tests/v5/DIAGNOSTICS.md)。它能标出检查停在类型还是证明体，显示相关引用名，并区分缺少可用声明、出现公理、归纳规则未获验证和内核拒绝等情况。以带 v5 样例的 Windows 便携版为例，在命令提示符中执行以下命令。

```bat
bin\lean-v5-check.exe --explain examples\v5\RelationForward.olean chained
bin\lean-v5-check.exe --explain examples\v5\RelationForward.olean chained RelationTests=examples\v5\RelationTests.olean
```

第一次显示 `type`、`unresolved` 和 `RelationTests.Same`。第二次提供实际依赖，检查通过。用六个 Init 模块的 662 条定理复验，单独检查通过 71 条，加载导入后通过 260 条。两个配置分别保留了旧版的全部检查结果。剩余 402 条中，314 条停在归纳声明。可用[报告工具](tests/v5/explain_report.py)逐行对照新旧结论、汇总仍需实现的功能。

## 第 93 阶段 · 用手写汇编处理多进制整数

两个平台的 UInt64 编译器都能直接读 `0b`、`0o`、`0x` 前缀和带下划线的整数。用[拼接两个字节](examples/JoinBytes.lean)的例子，在第 93 阶段便携目录试运行 `examples\JoinBytes.exe 18 52`（Windows）或 `examples/JoinBytes 18 52`（Linux）。结果是 4660，也就是十六进制的 `0x1234`。

[手写词法分析器](lean/frontend/lexer.s)逐位计算低 64 位并保留溢出记录。这条路线可以直接生成汇编、COFF、ELF64 和独立程序，适用范围见 [UInt64 子集](lean4/UINT64-COMPILER.md#多进制整数)。[回归用例](tests/uint64/numerals.py)会比较不同写法产生的字节，并检查输入错误时是否留下不完整输出。命令行参数仍使用十进制。

## 第 92 阶段 · 用汇编查看 Windows 目标文件

将 Lean-Builder 生成的 `Direct.obj` 或 `Program.o` 拖到 [Inspect-Object.cmd](windows/Inspect-Object.cmd)。[LeanInspect](windows/INSPECT.md) 生成可重新组装的 `Program.s`，重新组装到 `Program.o` 并核对原始 COFF。随后，[手写 x64 程序](windows/listing.inc)列出每条指令在节内和文件内的位置、原始字节、指令文本，以及重定位字段和目标符号。

- 单独查看受支持的目标文件只用三份汇编程序。运行 [打包器](windows/inspect_build.py) 可得到带示例、PE 检查报告和离线自测的独立工具包。用 [独立检查脚本](tests/export/native_listing_check.py) 可从 COFF 头和原始数据复核清单。
- 本阶段[新编译的 Windows 驱动](windows/BUILDER.md#从-c-先生成目标文件)在 `--via-object` 以及相应的 C 输入路线使用手写清单。Lean 源码到 C、C 到目标文件和最终链接仍分别使用 Lean、Clang 和 LLD。第 91 阶段发布的整合包保留原有程序，[驱动更新包](windows/BUILDER.md#与第-91-阶段并排使用)使用单独目录。
- 以 `mix x y = (x - y) * 3 + x` 为例，手写 UInt64 路线生成 362 字节的 COFF，经 C 编译的模块为 3,321 字节。两边各自恢复汇编并重新组装后，目标文件都与各自原件逐字节相同。把乘数改为 5，经 C 路线的函数和包装函数各有一条 `lea` 需要修改。加入命令行入口后，入口内联的计算也需修改。手改汇编后链接的程序与修改 Lean 后重新编译的程序逐字节相同，12 组输入得到相同结果。
- Linux 侧增加了[用 LLVM 构建和运行三种 ELF 工具](linux/README.md#用-llvm-交叉构建三个-linux-工具)的入口。用 [编码表测试](tests/export/form_count_check.py) 可独立核对 GNU as 和 Clang 生成的 x64 指令表。

## 第 91 阶段 · 同时重建 Windows 上的 Lean 与 Elan

[整合包](windows/COMPLETE.md#从已验收的整合包更新)收录 12,326 份 Lean 相关汇编和 785 份 Elan 汇编。现代 Windows x64 下运行 `Test-All.cmd`，最后两组调用 [Elan](windows/ELAN-LINK.md) 和 [Lean](windows/LINK-SOURCES.md) 各自的手写 x64 链接器。两者都能从包内的汇编、清单和固定布局生成经核对的程序，无需外装链接器。

- [代理打包器](windows/elan_proxies.py)使用已经重建并通过验证的 Elan 4.2.4 创建三个入口。Lean 与 Lake 代理选择同包工具链。[更新脚本](windows/update_complete.py)从经核对的整合包保留 SDK 和证明复核程序，同步更新 Studio 旁的 COFF 工具和手写内核检查器。
- 独立的 [x64 汇编校验器](windows/VERIFY.md)可在更换磁盘后读取发布包，或按内置清单摘要验证解压目录。用 `VerifyAssembly.exe --batch --sources 目录` 可只检查汇编输入。它不会启动目录里的程序。
- 处理自己的 Lean 文件可双击 [LeanAsmStudio.exe](windows/BUILDER.md#在窗口里编译)。默认路线从生成的 C 编译出 `Direct.obj`，还原 `Program.s`，再组装 `Program.o`。反汇编清单供查阅。完整证明复核仍要读取对应版本的模块缓存。Windows 7 的静态检查和自测仅覆盖便携目录。

## 第 90 阶段 · 直接从 785 份汇编重建 Windows Elan

在现代 Windows x64 上解压[新版 Elan 重建包](windows/ELAN-LINK.md)并双击 `Build-Elan.cmd`，在新建的 `Run-*` 中查看 `MATCH.txt` 和 `elan.exe`。运行 `.\elan.exe --version` 应显示 `elan 4.2.4`。无需安装 Rust、Lean、GNU 或 LLVM 工具。

- [手写链接器](windows/coff-link.inc)与 Lean 共用符号解析、重定位和 PE 表生成代码，[GNU 格式支持](windows/gnu-coff.inc)负责对齐、文件名和辅助符号。固定的[布局](windows/elan-layout.json)覆盖 699 个输入成员，处理 281,461 条 COFF 重定位。新版包移除了 GNU ld 及其四个 DLL。
- 含调试信息的 `elan.exe` 与 GNU 参考结果逐字节相同，长度为 14,736,064 字节。整套 179 项结果相同。用本次生成的 Elan 和第 89 阶段重建的 Lean、Lake [复验 28 项命令及代理操作](tests/export/elan_check.py)，全部通过。另见[布局和输出检查](tests/export/elan_layout_check.py)。

## 第 89 阶段 · 从汇编重建全部 Windows 版 Lean 链接输入

在现代 Windows x64 上双击 [Build-Lean.cmd](windows/LINK-SOURCES.md)，可从 12,326 份汇编重建 Lean、Lake 和其余七个程序。包中保留两个手写汇编引导工具、九份固定布局、清单和许可，不再携带预编译的 `.a`、`.o` 或外部链接器。运行 `LeanRebuild.exe --check-inputs` 可单独做内存检查，`--inputs` 会将配套库和启动对象保存到新目录。

- [归档汇编器](windows/link-inputs.s)从 3,041 个含代码成员、589 个纯数据成员和 10,371 个短导入对象重建索引和库。29 个库与 3 个启动对象逐字节匹配原件，合计 66,062,337 字节。详见[输入清单](windows/link-sources.json)与[复验脚本](tests/export/lean_link_sources_check.py)。
- [手写链接器](windows/COFF-LINK.md)直接使用内存中的依赖。完整重建的 25 个结果与第 85 阶段参考输出共 3,344,277,058 字节相同。测试覆盖中文及带空格和特殊字符的路径，10 处修改均在创建输出目录前被拒绝。检查其他源码仍需匹配的 SDK 和 `.olean`。

## 第 88 阶段 · Windows 链接依赖的汇编回编

便携版在 Windows 和 Linux 上都能读取新增的 [x87 和向量指令](tools/RECOVERY.md#windows-链接依赖的指令和数据)。运行 `bin/lean-assemble --check examples/Vector.s examples/Vector.obj` 核对同一份样例。Windows 也可以直接双击 `Win7-Test.cmd`，本机通过 311 项自测和导入检查。

- [导出与回编](windows/lean_inputs.py)逐个检查了第 87 阶段 32 个预编译依赖中的 3,041 个含代码成员。共 8,700 个代码节，回编的目标文件共 26,338,273 字节，与原件完全相同。包含 96,926 条 EVEX 指令。[覆盖记录](tests/export/LINK-CODE.json)可用 [复验脚本](tests/export/lean_inputs_check.py)核对。
- 14 个成员的字符串、跳转表和浮点数使用特定类型的数据行，修改测试全部被拒绝。原有 12,120 个模块、174 份运行时等汇编和 785 份 Elan 源仍通过回编。纯数据成员、短导入记录和其余归档结构另计。

## 第 87 阶段 · Windows x64 手写汇编链接器

在新版独立包的 `Lean-Rebuild` 目录双击 `Build-Lean.cmd`。[汇编链接器](windows/coff-link.inc)已编进 `LeanRebuild.exe`。本机从 12,294 份汇编重新建库，生成九个程序。运行重建只使用驱动和 `bin/lean-pack.exe`，二者只导入 `KERNEL32.dll` 和 `SHELL32.dll`。详见[使用方法、布局格式与复现步骤](windows/COFF-LINK.md)。

- 在输入的 COFF 上解析符号，计算 64,750,512 处重定位，生成导入跳转、异常目录和基址重定位表。九个 EXE 共 2,284,812,288 字节，与 LLVM 参考结果全部相同。加上 4 个库和 12 个目标文件，合计 3,344,277,058 字节逐一匹配。
- 配合对应的离线 SDK 通过 19 项功能检查及 3 项补充检查，包含错误源码、错误证明和 264 组输入。独立重建包的七次输入篡改均被拒绝。
- 适用范围为固定版本的九个程序。开发机用 LLVM 产生[布局](windows/lean_layout.py)，用户端不需要 LLVM 链接器。另有 32 个启动对象及依赖库随包提供。第 85 阶段整合包保留原来的参考实现。Windows 7 x64 请使用[便携包自测](windows/README.md)。

## 第 86 阶段 · 自然数索引上的证明

[手写汇编检查器](lean4/cache-order.inc)支持 `Nat.le` 和 `Nat.LE` 这类有起点和终点的递归命题。它检查起点、后继所属的自然数类型、两条构造器和依赖消去器。4.19 的两个计算规则校验通过后才能归约。4.39 的 v5 缓存没有保存这两条规则，检查器只使用核对过的类型。详见[范围和反例](tests/core-check/cache.md#自然数索引上的证明)。

- Windows x64 [带导入的全库检查](tests/v5/proofs.md#带导入的全库检查)通过 **7,169 / 585,804** 条。保留此前 7,131 条，14 个模块新增 38 条，包含 `Nat.le_of_eq` 和 `PiNat.mem_cylinder_iff`。仍有 578,635 条暂不支持。`Mathlib.olean` 导入闭包里的 581,541 条与全库逐项一致。
- [索引关系样例](tests/core-check/OrderTests.lean)和[跨模块样例](tests/core-check/OrderForward.lean)在两种缓存格式上共 883 项，740 处独立篡改均被拒绝。4.19 固定样本通过 435 / 1,612 条。
- [Windows 便携包](windows/README.md)带齐两种缓存时有 309 项自测，另比较两份导入报告。[Linux 便携包](linux/README.md)也提供索引关系样例。Windows 7 x64 仅完成静态兼容检查，实机入口为 `Win7-Test.cmd`。

## 第 85 阶段 · Windows 一键从汇编重建 Lean

[离线重建包说明](windows/LEAN-REBUILD.md) · [x64 汇编驱动](windows/rebuild.s) · [重建输入与输出清单](windows/lean-rebuild.json) · [整合包](windows/COMPLETE.md)

在现代 Windows x64 上解压 `Lean-Rebuild-Windows-x64.zip`，双击 `Build-Lean.cmd`。程序会在新的 `Run-*` 目录生成 `lean.exe`、`LakeMain.exe`、`Everything.exe` 等九个程序。看到成功提示后打开 `MATCH.txt` 查看每一个参考摘要。单独运行 `LeanRebuild.exe --lean` 可只链接 Lean。用 `--check` 可在内存里核对两组汇编。

- 12,120 份模块汇编加 174 份内核、运行时、求解器和入口汇编。用[手写建库器](tools/PACK.md)重建四个库和十二个目标文件，再用包内 LLVM 链接器完成链接。用户无需另装 Python、Clang 或 Lean。打包用的开发脚本、链接器、启动对象和外部库仍有各自的依赖。
- 从中文路径实测，4 个库、12 个目标文件和 9 个 EXE 共 **3,344,277,058 字节**，逐字节比对一致。六处独立的损坏输入均被拒绝。[交叉检查](tests/export/lean_rebuild_check.py)用已有的模块和运行时报告独立推导参考值。
- 完整 Windows 包可选入 Lean 重建，与 Elan 代理和 Elan 重建一起启用时，`Test-All.cmd` 运行七组自测。编译新源文件和核对证明仍需配套的 `.olean`。手写证明检查范围见第 84 阶段。Windows 7 x64 仅做了[独立便携包](windows/README.md)的兼容检查。

## 第 84 阶段 · 三分支枚举与同类型字段

[手写汇编检查器](lean4/cache-alternatives.inc)能处理 `Ordering` 的三种情况和 `Int.ofNat`、`Int.negSucc` 这样的构造器对。检查器先核对声明、每个字段和消去规则，再按已知的构造器归约。主项是变量时保留原来的分支表达式。详见[支持范围](tests/core-check/cache.md#三分支枚举与同类型字段)。

- Windows x64 [带导入的全库检查](tests/v5/proofs.md#带导入的全库检查)通过 **7,131 / 585,804** 条。原有的 6,753 条全部保留，76 个模块增加 378 条，包含 `Int.ofNat.inj` 和 `Int.negSucc.inj`。仍有 578,673 条暂不支持。只从 `Mathlib.olean` 开始，11,542 个模块中的 581,541 条判定与全库逐项一致。
- [两个版本的分支用例](tests/core-check/AlternativeTests.lean)和[跨模块用例](tests/core-check/AlternativeForward.lean)共 920 项，764 处独立篡改都未通过。4.19 的固定样本仍通过 432 / 1,612 条。
- [Windows 便携包](windows/README.md)含两套缓存时有 285 项自测，另比较两份导入报告。[Linux 便携包](linux/README.md)也能运行这组分支样例。Windows 7 x64 只做了静态兼容检查，实机自测入口是 `Win7-Test.cmd`。

## 第 83 阶段 · 成员关系、映射和双参数运算

手写检查器可以核对 `Membership`、`SMul`、`Pow` 等[双参数单字段结构](tests/core-check/cache.md#双参数单字段结构)。例如判断 `x ∈ s` 时，先确认成员关系定义的两个参数，再取出唯一的字段。投影类型[同时代入两个实参](lean4/expr-instantiate.inc)。[汇编实现](lean4/cache-dual.inc)还会查验 `outParam` 等标记定义的类型和函数体。

- Windows x64 运行 [`--library`](tests/v5/proofs.md#带导入的全库检查)，通过 **6,753 / 585,804** 条。旧通过项全部保留，341 个模块新增 1,090 条，其中 Mathlib 增加 1,070 条。还有 579,051 条暂不支持。独立运行 `--closure` 得到的 581,541 条判定和全库中对应项一致。
- [4.19 固定输入](tests/core-check/imported-passed.tsv)通过 432 / 1,612 条。[单字段测试](tests/core-check/DualTests.lean)和[跨模块测试](tests/core-check/DualForward.lean)覆盖 1,482 项，1,314 处独立篡改均未通过。
- [Windows 便携包](windows/README.md)启用两套缓存后有 261 项自测，另比对两份导入报告。[Linux 便携包](linux/README.md)可通过 `DUAL_FIXTURES` 加入同一组样例。现代 Windows 的[编译窗口](windows/BUILDER.md#在窗口里编译)可以从 Lean、C、目标文件或汇编开始。

## 第 82 阶段 · 汇编内核检查单字段结构

[Windows](windows/README.md) 和 [Linux](linux/README.md) 的缓存检查器共用[九种字段形状](lean4/cache-operation.inc)。包括默认值、一元与二元运算、谓词、关系、返回其他数据类型的函数和容器。可处理 `Inhabited`、`LE`、`LT`、`BEq` 和 `Array` 等声明。按类型和规则核验，投影时将实际参数代入字段类型。

- Windows x64 对固定 4.39 快照运行 [`--library`](tests/v5/proofs.md#带导入的全库检查)，12,120 个模块中通过 **5,663 / 585,804** 条，保留旧版 4,818 条并新增 845 条。其余 580,141 条暂不支持。Mathlib 自身通过 3,130 / 478,189。这里仅统计手写内核的检查结果。[官方内核重放](windows/COMPLETE.md)另计。
- 两端均对[单字段样本](tests/core-check/cache.md#单字段运算与谓词)执行 1,203 项检查，包括 996 处独立篡改。固定 4.19 样本通过 427 / 1,612 条。4.39 六个 Init 模块提供依赖后通过 257 / 662 条。不同配置可能重复检查同一条定理。
- Windows 便携包启用两套缓存后共 237 项自测，另比对两份导入报告。现代 Windows 的 Lean、C、汇编和目标文件构建窗口见下一节。

## 第 81 阶段 · 在 Windows 窗口里从 Lean、C、汇编或目标文件开始

现代 Windows x64 使用[离线整合包](windows/COMPLETE.md)。在 `Lean-Builder` 目录双击 [`LeanAsmStudio.exe`](windows/BUILDER.md#在窗口里编译)，选“有 main 的程序”，保持两项勾选并点击“开始构建”。从“C 源码”“汇编”“反汇编”分别查看生成文件。用“打开输出目录”找到 `Program.exe`。窗口不会启动生成的程序。请只处理可信输入，Lean 可以在编译时运行代码。

`Lean → Program.c → Direct.obj → Program.s → Program.o → Program.exe`

[窗口](windows/studio.s)及[命令行驱动](windows/builder.s)由手写汇编实现。Lean 的 C 后端和 Clang 负责前两步。`lean-object` 还原符号、指令和重定位，`lean-assemble` 将汇编重组为 COFF。目标文件只忽略四字节时间戳，其余字节必须相同。LLVM 生成阅读清单并完成链接。只有证明或库定义时可取消链接。

已经有本工具生成的 `.o` 或 `.obj` 时，拖进窗口即可还原、组装和核对。还原的 `.s` 可交给手写汇编器继续构建。用 Clang 直接生成的 `.s` 请取消第一项。要使用手写 UInt64 子集编辑器或进行 Windows 7 x64 自测，见[便携版](windows/README.md#先运行便携包)。

[两组本机测试](tests/export/BUILDER.tsv)使用 `Probe.lean` 和完整导入 Mathlib 的 `Everything.lean`。每组运行 77 次进程检查，七条构建路线产生的 EXE 在同一组内逐字节一致。每条路线的 262 个输入都得到与离线参考程序相同的输出。

## 第 80 阶段 · 手写内核按导入关系检查整份模块清单

Windows x64 已对同一份 Lean 4.39 开发快照的全部 12,120 个模块运行 [`--library`](tests/v5/proofs.md#带导入的全库检查)。[汇编程序](lean4/cache-batch.inc)载入导入图，只允许声明引用自己能导入的模块。每条定理单独重建证明和检查环境。独立的读取程序逐项核对模块边界、定理名和顺序。

| 检查方式 | 模块 | 通过 | 暂不支持 | 内核拒绝 |
| --- | ---: | ---: | ---: | ---: |
| 不加载依赖，逐模块检查 | 12,120 | 77 | 585,727 | 0 |
| 从 `Mathlib.olean` 出发，含传递依赖 | 11,542 | 4,793 | 576,748 | 0 |
| [给出全部模块名并加载依赖](tests/v5/LIBRARY_RESULTS.tsv) | 12,120 | 4,818 | 580,986 | 0 |

三行覆盖范围有重叠。完整清单中有 585,804 条定理记录，其中 Mathlib 通过 2,441 / 478,189。手写内核仍只支持部分 Lean。暂不支持的证明没有得到结论。官方内核重放、汇编代码重建和这里的手写证明检查分别统计。

新增[单元素 η 规则](lean4/core-unit.inc)及[等式消去时的定义相等检查](lean4/core-indexed.inc)。[Windows 便携包](windows/README.md)带两套缓存时提供 213 项自测，`Win7-Test.cmd` 还会比对两份导入报告。Linux 对应测试见 [check.sh](linux/check.sh)。Windows 7 x64 实机仍待验证。

## 第 79 阶段 · 用手写汇编验证可选值、链表与和类型

[检查器](tests/core-check/cache.md#可选值、链表与和类型)根据完整声明和计算规则识别 `Option`、`List`、`Sum` 和 `PSum` 的形状。链表消去在尾部递归。跨模块使用的构造器必须与相应的类型及宇宙实例匹配。

| 输入 | 手写检查器通过 | 相比第 68 阶段增加 |
| --- | ---: | ---: |
| Lean 4.19，显式提供依赖的九个计数模块 | 412 / 1,612 | 33 |
| Lean 4.39 快照，带导入的六个 Init 模块 | 247 / 662 | 24 |
| 同一快照，全库逐个模块独立检查 | 77 / 585,804 | 8 |

[4.19 的固定通过集合](tests/core-check/imported-passed.tsv)含 108 条 Mathlib 定理和 304 条 Init 定理。[4.39 的两组结果](tests/v5/proofs.md)有重叠。以上只统计手写规则的覆盖，与上游内核重放独立。未覆盖的缓存可能需要更多声明、归约规则或运算预算。在这批样本之外，`Option.pbind_map` 仍可能耗尽检查预算。

[Windows](windows/README.md) 带两套样例时运行 197 项自测。[Linux](linux/README.md) 打包可提供 `VARIANT_FIXTURES`。两端对同样的 772 次缓存篡改均未放行。运行 `branches.py --variant` 可复验。

## 第 78 阶段 · 从 785 份汇编离线重建 Windows Elan

解压配套的 `Elan-Rebuild-Windows-x64.zip`，双击 [Build-Elan.cmd](windows/Build-Elan.cmd)，在新创建的 `Elan-数字-数字` 目录里查看 `elan.exe`。整合包中相同的入口位于 `Elan-Rebuild` 子目录。命令行加 `--check` 可只验证组装和归档。需要从仓库生成离线包时，见[输入与构建说明](windows/ELAN-ASSEMBLY.md#一键重建与独立链接)。

在前一阶段的 609 份源码上增加 [176 个 MinGW 对象的汇编](tools/elan-startup.json)，涵盖此次实际链接用到的四个独立对象和七个库的 172 个成员。手写汇编工具在 Windows 和 Linux 上分别生成 169 个库、8 个独立对象和 `ld.rsp`，这 178 个结果逐个匹配。最终链接由随包 GNU ld 完成。重建不需要本机安装 GCC、Rust、LLVM 或 Python，输入包中也没有成品 Elan 或现成静态库。

在现代 Windows 的中文空格路径里从 ZIP 解压重建，EXE 与重新生成 Rust 标准库的参考版逐字节一致，28 项离线复验通过。`Images/e660.s` 示例把内嵌的两个浮点常量标成 `.quad`，后续的 [x87 指令](lean4/amd64-x87.inc)单独回编。新增 17,430 条指令已与 LLVM 对照。整合包的 [Test-All.cmd](windows/Test-All.cmd) 可把 Elan 重建作为第六组测试。Windows 7 检查仍限独立便携版。

## 第 77 阶段 · 用手写汇编重建 Elan 的全部链接输入

把 Windows 便携版的 `examples\Elan` 文件夹拖到 [Build-Library.cmd](windows/Build-Library.cmd) 可试验四个小样例。Linux 用 `bin/lean-pack --check-elan examples/Elan`。这项测试已加入两端便携包。Windows 全量包的 WinCheck 现有 179 项。

[完整输入](tools/PACK.md#重建-windows-elan-的链接输入)使用带 `ELAN.tsv` 的 `Elan-Windows-Images`。`lean-pack --elan Elan-Windows-Images ElanLink` 从 609 份定长汇编直接生成 160 个 Rust 库、2 份导入库、4 个独立目标和 `link.rsp`。GNU 符号目录、COFF 第二张索引和长名称表均由汇编代码生成。这一步可以离线执行，无须 Python、Rust、LLVM 或其他归档器。

Windows 和 Linux 上均已对照[全部 167 个摘要](tools/elan-inputs.json)。用 MinGW 链接后，`elan.exe` 与第 76 阶段重建版逐字节一致，28 项离线测试均通过。[链接和复验](windows/ELAN-ASSEMBLY.md#直接用汇编程序组库)另需安装相应工具。此处处理的是 Windows 目标文件。Windows 7 的兼容检查仅针对便携工具。

## 第 76 阶段 · 从 609 份定长汇编重新生成 Windows Elan

[Elan 4.2.4 的重建步骤](windows/ELAN-ASSEMBLY.md#从-coff-定长汇编重新组装)从 `Elan-Windows-Images` 目录开始。可先把 `Images\e473.s` 拖到 [Asm-To-Object.cmd](windows/Asm-To-Object.cmd) 生成一个 COFF。完整流程用 `lean-assemble` 重建 609 个目标文件，借助 Python、LLVM 和 MinGW 组库并链接。全部 167 个链接输入及 `elan.exe` 与重新生成标准库的同版参考构建逐字节一致，28 项离线测试均通过。原始 Cargo 构建的标准库代码有差异，两个版本的程序摘要分列在[对照记录](tests/export/ELAN-ASSEMBLY.json)中。

手写的 x86-64 读写器增加了 VEX、YMM、BMI 等指令形式。Elan 的 [2,449 个代码段](tests/export/ELAN-IMAGES.json)含 1,589,777 条指令和 114,311 条代码重定位。Linux 和 Windows 上均实测了 Elan 加前两阶段的运行时共 955 个输入，全部可以转成定长文本再恢复到原始字节。测试只读写 AVX 编码，不要求宿主运行 AVX 指令。

## 第 75 阶段 · 用手写汇编重建内核、运行时和求解器的静态库

Windows 把 `examples\Images` 拖到 [Build-Library.cmd](windows/Build-Library.cmd)。在任一平台也可执行 `bin/lean-pack --archive examples/Images NewImages`，将 `NewImages/libImages.a` 和 `examples/ImageExpected.a` 逐字节比较。该项测试也已加入 [Win7-Test.cmd](windows/Win7-Test.cmd)。

[完整模式](tools/PACK.md#从运行时汇编直接建库)用 `--images` 读取第 74 阶段的汇编，重建三份带索引的库、程序入口和配套文件。两端都能处理 COFF 和 ELF。工具从目标文件符号表重新生成索引，无须原始目标文件、归档工具或外部汇编器。Windows 本机构建的 18 个文件与 Linux 虚拟机构建的 12 个文件均与[参考值](tools/image-inputs.json)一致。

两端另用 `lean-pack` 将各自的 12,120 个模块重建成主库和五个入口。用相应平台的链接器、启动文件和系统库重新链接后，[Windows 的 9 个和 Linux 的 7 个程序](tests/export/ASSEMBLY-RESULTS.json)均与参考程序逐字节相同。Windows [编译工具包](windows/BUILDER.md#从工作副本构建)也能直接使用这个 `Support` 目录。

## 第 74 阶段 · 保留内核和运行时目标文件的完整布局

把 `examples\Demo.o` 拖到 [Object-Image.cmd](windows/Object-Image.cmd)，或在便携包目录运行 `bin/lean-object --image examples/Demo.o fixed.s`。用 `bin/lean-assemble --check fixed.s examples/Demo.o` 比较整份文件。把 `je` 改成 `jne`，再用 `bin/lean-assemble fixed.s changed.o` 写回，整个示例只会改一个字节。

[两边的程序](tools/RECOVERY.md#整份运行时目标文件的回编)都能读取本项目的 COFF 和 ELF 格式。手写汇编器逐条重建指令，按原偏移保存符号、重定位和异常处理数据。Windows 本机和 Linux 虚拟机核对了[全部 346 份输入](tests/export/IMAGE-RESULTS.json)，涵盖 Lean C++、CaDiCaL、平台代码、程序入口和辅助文件。合计 1,023,822 条指令，两个平台上生成的文本及写回的文件分别逐字节相同。

## 第 73 阶段 · 内核、运行时和求解器的指令回编

Windows 的 77 个 Lean C++ 单元和 92 个 CaDiCaL 单元，加上 Linux 的 170 个单元，共有 10,840 个非空代码节。[手写汇编](lean4/amd64-render.inc)逐条解码和回编了其中的 998,760 条指令，机器码逐字节一致。也用相同方法复测了原来两批共 167,405,416 条 Lean 指令。

[对照测试](tools/RECOVERY.md#内核运行时与求解器的指令)包括线程局部存储、原子操作、向量指令和需要保留位移宽度的重定位位置。没有完整输入时，运行[小型回归](tests/export/render_check.c)也能检查扩展的拼写和拒绝条件。这一阶段的计数只覆盖指令流。

## 第 72 阶段 · 在 Windows 窗口中编辑汇编并生成 EXE

打开 [Windows 便携版](windows/QuickStart.txt)的 `LeanAsm.exe`。启动时上方是 `mix` 源码，下方是可编辑的汇编。把下方 `movabs rax, 0x0000000000000003` 的最后一位改为 `5`，点“链接 .exe”保存为 `Edited.exe`。再点上方的“生成 .exe”保存为 `Original.exe`。在命令提示符中分别传入 `7 2`，两个程序会输出 `32` 和 `22`。

窗口也能打开本项目的 UInt64 汇编、还原 `.o`、保存修改后的 `.s` 和写回 `.o`。[测试](tests/uint64/desktop-files.inc)通过实际编辑控件改值，保存并重新打开文件，再与命令行生成的结果逐字节比较。两个平台的 `--compile-u64-exe`、`--link-u64-o` 现在也能把程序输出到[重定向的二进制管道](lean4/UINT64-COMPILER.md#直接生成可执行程序)。

## 第 71 阶段 · 修改 UInt64 汇编后重建程序

把便携包里的 `examples/Mix.s` 复制到新文件，找到 `movabs rax, 0x0000000000000003`，把最后一位改成 `5`。在 Windows 把修改后的文件拖到 [Build-UInt64.cmd](windows/Build-UInt64.cmd)，在新目录运行 `Program.exe 7 2`。原来的 `22` 变成 `32`。在 Linux 可按[相同示例](lean4/UINT64-COMPILER.md#把汇编写回目标文件)运行 `--assemble-u64` 和 `--link-u64-o`。

[手写汇编器](lean4/uint64-assemble.inc)接受本机 UInt64 编译器生成的规范文本。它重新计算位移，再由读取器核对指令、栈和分支，完整比对文本后才发布目标文件。未经改动的 `.s` 应生成逐字节相同的 `.o`。完整 Lean 工具链的汇编使用另一套[模块转换工具](tools/RECOVERY.md)。

## 第 70 阶段 · 用手写汇编直接生成可执行程序

Windows 便携包中，把 `examples\Mix.lean` 拖到 [Build-UInt64.cmd](windows/Build-UInt64.cmd)。在新目录运行 `Program.exe 7 2`，结果为 `22`。Linux 便携包中执行 `bin/lean --compile-u64-exe examples/Mix.lean ./mix`，再运行 `./mix 7 2`。

同平台的 [UInt64 小编译器](lean4/UINT64-COMPILER.md#直接生成可执行程序)还可以通过 `--link-u64-o` 从 `.o` 写出相同程序。[启动代码](lean4/uint64-program.inc)和[Windows](windows/uint64-image.inc)、[Linux](linux/uint64-image.inc)的链接步骤都由手写汇编完成。生成的程序无需 Lean、C 编译器或系统链接器。每个平台的[九组对照](tests/uint64/program.py)比较目标代码和完整文件，再执行已知样例。完整的 Lean 4 与 Mathlib 程序请使用 [Lean-Builder 的 C 和目标文件路径](windows/BUILDER.md)。

## 第 69 阶段 · 恢复中断的 Windows 解压

[整合包脚本](windows/combined.py)先验证并保留 ZIP，再解压到新目录。使用此脚本解压时若发生中断，可给同一条校验命令加上 `--resume` 继续。脚本重新核对已写文件和压缩包的内容，遇到本地改动就停止。详见[命令和限制](windows/COMPLETE.md#中断后继续解压)。已解压的程序无需 Python 即可使用。

## 第 68 阶段 · 手写内核验证零、后继和归纳

用 `lean-v5-check` 或 `lean-cache-check` 检查[归纳样例](tests/core-check/PeanoTests.lean)时，检查器会核对两个构造器、归纳原理和两条计算规则。处理后继时，递归调用必须使用前驱。对未知的值，两条计算规则都不适用。当前范围限于[零与后继](tests/core-check/cache.md#零与后继)这一种递归结构。

4.19 的固定输入新增 `Nat.succ.inj`，通过 379/1,612。4.39 的六模块带依赖测试新增 `Nat.succ.inj` 和 `Nat.brecOn.eq`，通过 223/662。全库单模块通过 69/585,804，见[手写检查器结果](tests/v5/PROOF_RESULTS.tsv)。其余 585,735 条标为暂不支持。

## 第 67 阶段 · 手写内核检查依赖对与子类型

对 `z : Sigma β`，第二个字段的类型是 `β z.fst`。[汇编实现](lean4/core-record.inc)现在会先找出第一个字段，再构造第二个字段的类型。`Subtype` 也按同一方式核对值和该值满足的性质。支持范围和反例见[依赖对与子类型](tests/core-check/cache.md#依赖对与子类型)。

Lean 4.19 的 1,612 条固定样本通过 378 条，比上一版多 15 条。Lean 4.39 的六个 Init 模块带依赖通过 221/662，全库单模块通过 68/585,804。逐行对照保留了已有通过项。这是手写检查器的覆盖率，[上游内核重放](windows/BOOTSTRAP.md)单独统计。

## 第 66 阶段 · Windows 先编译目标文件，再还原汇编

把一个可信的 `.lean` 文件拖到整合包的 [Lean-Builder\Build-File.cmd](windows/Build-File.cmd)。选 **3** 生成 C、目标文件、可重新组装的汇编及反汇编清单。选 **4** 还会把重新组装的 `Program.o` 链接成原生程序，输入需要有 `main`。每次使用新的输出目录。

`.lean → Program.c → Direct.obj → Program.s → Program.o → Program.exe`

此处的 `Program.s` 由手写的 `lean-object.exe` 还原，`lean-assemble.exe` 重新编码并检查，`Program.disasm.txt` 供阅读。若只需要 `.o → .s → .o`，驱动及这两个转换器即可独立工作。生成 C、直接编译目标文件、输出反汇编清单和链接仍使用配套工具链。

[两个测试程序](tests/export/VIA-OBJECT.json)各做了 59 项检查，五条构建路线分别运行 262 个输入。对每个程序，所有路线的可执行文件和运行输出都逐字节相同。[使用说明](windows/BUILDER.md)介绍了与直接输出汇编、早期手写 UInt64 生成器的区别。

## 第 65 阶段 · 用手写汇编直接生成带索引的静态库

把 Windows 便携包的 `examples\Library` 文件夹拖到 [Build-Library.cmd](windows/Build-Library.cmd)，或在 Linux 包内执行 `bin/lean-pack examples/Library NewLibrary`。两边的 [lean-pack](lean4/pack-modules.inc) 都能读取本项目还原的汇编，生成 `libLeanAsm.a`。从已解压目录到建库完成，无需 Python、LLVM 或外部归档工具。

完整测试覆盖每个平台的 12,120 个模块。其中 12,115 个放入库，5 个入口单独输出。独立检查了 [Windows 的 549,439 条](tests/export/PACKED-WINDOWS.json)和 [Linux 的 540,792 条](tests/export/PACKED-LINUX.json)符号索引。每个平台的 22 个输出文件均与参考版相同。再用配套链接工具重建 9 个 Windows 程序和 7 个 Linux 程序，16 份摘要全部一致。[建库说明](tools/PACK.md)列出了范围、命令和复验方法。

## 第 64 阶段 · Linux 纯汇编写回 ELF64

在 Linux 便携包内执行 `bin/lean-assemble examples/Demo.s rebuilt.o`，再用 `cmp rebuilt.o examples/Demo.o` 检查。也可直接用 `bin/lean-assemble --check examples/Demo.s examples/Demo.o`。这个[静态程序](linux/lean-assemble.s)与 Windows 共享指令编码和名称排序，用独立的 [ELF 写入器](linux/elf-assemble.inc)重建符号、常量池和重定位。

隔离的 Linux x86-64 虚拟机逐个组装 12,120 份汇编，得到的 1,085,340,712 字节与参考目标文件逐字节相同。开发机使用这些文件重新索引静态库并链接，7 个程序的 SHA-256 全部与基线相同。详见[验收记录](tests/export/ASSEMBLED-LINUX.json)和[复验方法](tools/RECOVERY.md#linux-便携汇编器)。

## 第 63 阶段 · Windows 纯汇编写回目标文件

在 Windows 便携包中，把 `examples\Demo.o` 拖到 [Object-To-Asm.cmd](windows/Object-To-Asm.cmd)。出现 `MATCH` 后，把生成的 `.s` 拖到 [Asm-To-Object.cmd](windows/Asm-To-Object.cmd)，即可得到新的 `.o`。也可用 `bin\lean-assemble.exe --check examples\Demo.s examples\Demo.o` 直接复核。这两个转换程序只使用系统 DLL，无需另装编译器。

[指令编码器](lean4/amd64-encode.inc)把 Intel 指令写成机器码。[COFF 写入器](windows/coff-assemble.inc)重建节、符号、跳转和重定位。输入限于 `lean-object` 产生的规范文本。对 12,120 份汇编逐个启动实际 EXE，生成的 995,065,429 字节全部符合时间戳已归零的参考文件。随后用独立工具索引静态库并链接，9 个程序的 SHA-256 也与基线相同。[验收记录](tests/export/ASSEMBLED-WINDOWS.json)与[复验方法](tools/RECOVERY.md#windows-便携汇编器)包含范围和限制。

## 第 62 阶段 · 用手写汇编从 Linux ELF64 还原源码

在 Linux 便携包内运行 `bin/lean-object examples/Demo.o restored.s`，再用 `cmp restored.s examples/Demo.s` 比对。这个[静态程序](linux/lean-object.s)通过系统调用读写文件，与 Windows 共享[指令解码](lean4/amd64-decode.inc)和[跳转恢复](lean4/recover-x64.inc)。[ELF 实现](linux/recover-elf.inc)单独处理节、符号、显式重定位加数和常量池。

在隔离的 Linux x86-64 虚拟机中，从 12,120 个 ELF64 目标文件还原了 84,051,520 条指令。开发机另用 LLVM 23 重新组装，静态库与 7 个程序的 SHA-256 全部相同。[验收记录](tests/export/PORTABLE-LINUX.json)和[复验步骤](tools/RECOVERY.md#linux-便携版还原)分别列出归档、程序和测试范围。

## 第 61 阶段 · 用手写汇编把 Windows 目标文件还原为源码

在 Windows 便携包内，把 `examples\Demo.o` 拖到 [Object-To-Asm.cmd](windows/Object-To-Asm.cmd)，或运行 `bin\lean-object.exe examples\Demo.o restored.s`。这条路线保留跳转标签、符号和重定位。[解码器](lean4/amd64-decode.inc)和 [COFF 读取器](windows/lean-object.s)用汇编写成，运行时只需 Windows 系统 DLL。

固定构建中的 12,120 份 AMD64 COFF 经独立还原和重汇编，忽略时间戳后逐字节相同。重新链接的 9 个程序与基线 SHA-256 相同。[验收数据](tests/export/PORTABLE-WINDOWS.json)与[复验方法](tools/RECOVERY.md#便携版还原与独立验证)记录了适用范围。该阶段的便携工具只生成汇编。第 63 阶段加入了便携写回器。

## 第 60 阶段 · 手写汇编内核检查乘积和提升类型

[声明检查](lean4/cache-product.inc)和[结构体等式与消去](lean4/core-product.inc)覆盖 `Prod`、`PProd`、`PLift`、`ULift` 和 `PULift` 的指定结构。投影按实际参数取类型，构造器可与同一对象的全部投影组成的值比较。[两版缓存的正反测试](tests/core-check/cache.md#乘积与提升类型)还验证同形异名、宇宙参数错序和字段替换。

4.19 的 1,612 条固定导入样本通过 363 条。4.39 的 662 条 Init 样本带导入时通过 204 条，单独检查全库 585,804 条记录时通过 66 条。其他记录列为暂不支持。[独立检查器的结果](tests/v5/PROOF_RESULTS.tsv)与上游内核重放分开统计。

## 第 59 阶段 · Linux 完整包与三轮上游内核复核

[Linux 重编报告](tests/export/REBUILD-LINUX.json)核对了 SDK、依赖和 Mathlib 的 12,120 个模块。用从 ELF 还原的汇编重新链接 7 个程序，搭配重建的模块数据组成[完整离线包](linux/FULL.md#从还原的汇编生成完整包)。[Alpine 离线自测](tests/export/LINUX-REBUILT.json)包括完整导入 Mathlib、重编 C、解释执行与本机程序对照。

Windows 上的[三轮上游内核复核](tests/export/REPLAY-COMPARISON.json)覆盖 585,804 条定理记录，15 份输出逐字节一致。复核使用 `.olean` 中的证明项，手写汇编检查器的覆盖率另计。

## 第 58 阶段 · Windows 手写汇编驱动从 COFF 还原汇编

把本工具链生成的目标文件拖到 [Recover-Object.cmd](windows/Recover-Object.cmd)，也可以用 [LeanAsmBuild.exe --recover](windows/BUILDER.md#从目标文件还原)。驱动用汇编读取 COFF 节、符号和重定位，结合 LLVM 解码器输出带标签的 `.s`，重新组装后核对目标字节。[完整记录](tests/export/NATIVE-RECOVERY.json)覆盖 12,120 个模块、静态库与 9 个重新链接的 Windows 程序。每个示例还从 Lean、C、直接输出的汇编和还原的汇编四条路径生成 EXE 并比较运行结果。

## 第 57 阶段 · 从目标文件恢复可重新组装的汇编

[从 .o 开始](tools/RECOVERY.md)适用于本项目导出的 Windows AMD64 COFF 和 Linux x86-64 ELF64。各自的 12,120 个模块都能恢复出有指令、符号和重定位表达式的 Intel 汇编。重新组装后逐个比对，再分别重建 12,115 个成员的静态库与 5 个入口。[两平台验收记录](tests/export/OBJECT-RESULTS.json)列出恢复包、静态库和重新链接的程序摘要。

## 第 56 阶段 · 从汇编重建 Windows 版 Elan

[609 份汇编的恢复流程](windows/ELAN-ASSEMBLY.md)可在没有 Rust 和 Cargo 的机器上重新组装并链接。使用原始 Rust 运行库的对照模式与 Cargo 版程序字节相同。运行库也从汇编恢复的版本使用不同机器码，两者各通过 28 项离线测试。[两种模式的记录](tests/export/ELAN-ASSEMBLY.json)分开给出程序摘要、输入数量和动态库依赖。

## 第 55 阶段 · 用重建的编译器重新生成全部模块

- 从源码重编 2,890 个 SDK、427 个依赖与 8,803 个 Mathlib 模块。所有 C 文件和 Windows 三个完整的模块归档均与参考版逐字节一致。详见[复现命令](windows/BOOTSTRAP.md#重建全部模块)和[实际摘要](tests/export/REBUILD-RESULTS.json)。
- 单独检查 9,230 个非 SDK 模块的缓存，55,380 份文件中 55,376 份相同。四份私有缓存的字节有差异。用 Lean 读取后逐项比较，1,131 条声明的类型、值与递归规则一致，含 967 条定理。
- 现在可以分批编译同一套新生成的 C，并按平台检查 Windows COFF 与 Linux ELF64，支持断点恢复。重新打包的 Windows 离线编译器通过 19 项命令和 264 个数值输入测试。

## 第 54 阶段 · Windows 自测处理调度延迟

[自测程序](windows/README.md#汇编实现)到达时限后先检查子进程是否已经结束，读取剩余输出，再核对字节与退出码。报告区分超时和结果不符。Windows 便携包 112 项本机自测通过，另测了计时器回绕和持续运行的子进程。

## 第 53 阶段 · 从汇编源码重建 16 个程序

[只用汇编输入重建](tools/ASSEMBLY.md)覆盖每个平台的全部 12,120 个 Lean 模块、运行时、求解器及程序入口。Windows 的 9 个 EXE 和 Linux 的 7 个 ELF 均与参考程序逐字节相同。[验收记录](tests/export/ASSEMBLY-RESULTS.json)列出归档和程序摘要。链接仍需平台库，证明复核仍需 Lean 缓存文件。

## 第 52 阶段 · 手写汇编核对 Subsingleton 形状的证明

- [单个全称证明字段](tests/core-check/cache.md#单个全称证明字段)支持验证构造器、投影和依赖消去。关系族也要经过检查。负例包括只用公理声明关系、颠倒端点及混用相同布局的不同声明。
- 固定依赖下，4.19 通过 345 / 1,612，新增 12 条。4.39 的六模块样本通过 185 / 662，新增 10 条。单模块检查仍为 60 / 585,804。两边原通过项全部保留。Windows 便携包共 112 项自测。

## 第 51 阶段 · 手写汇编检查空类型与单元素类型

- [构造器和消去规则](tests/core-check/cache.md#空类型与单元素类型)支持 `PEmpty`、`PUnit` 及结构相同的声明。只在单条证明内复用同一模块视图的名称查找，仍逐次复核类型和证明。
- Lean 4.19 的固定依赖样本从 325 增至 333 / 1,612。Lean 4.39 的[逐模块结果](tests/v5/proofs.md)从 56 增至 60 / 585,804，六个 Init 模块加载依赖后从 160 增至 175 / 662。这两项统计范围有重叠。

## 第 50 阶段 · Linux 上的完整 Lean 和 Mathlib 离线包

- [从汇编构建并运行](linux/FULL.md)包含七个 ELF64 程序。由 77 个 Lean C++ 单元、92 个 CaDiCaL 单元和单独的 Linux 平台模块还原运行时，结合全库模块归档重新链接，七个程序逐字节一致。
- 在隔离的 Alpine 3.22 x86-64 虚拟机里核查 72,780 个文件，实测导入 Mathlib、SAT 求解、拒绝错误证明和 264 组输入。见[测试结果](tests/export/LINUX-RESULTS.json)。该包依赖 musl 和说明列出的系统库。

## 第 49 阶段 · Windows 上从汇编重新链接 Elan

- [上游 Elan 4.2.4](windows/ELAN.md) 经过 150 个 Rust 单元和 163 个原生库成员的重新汇编，得到 311 份去重后的汇编代码。重新链接的程序与同一次 Cargo 构建的 EXE 逐字节相同。保留 Rust 标准库、导入桩和系统工具链库。
- 离线检查覆盖 28 个场景，包括选择本地工具链、代理 Lean 与 Lake、执行程序及拒绝错误证明。[整合包](windows/COMPLETE.md)可额外包含独立的 Elan 目录与第五组自测。详见[构建记录](tests/export/ELAN-RESULTS.json)。

## 第 48 阶段 · Windows 求解器的汇编链接

- [CaDiCaL 构建](windows/SOLVER.md)从固定源码生成 92 份汇编和 AMD64 COFF。与直接编译逐一对照，92 份全部相同。静态库还核对了每个成员和符号索引。
- Lean、Lake、检查工具和测试程序共 8 份链接记录使用同一求解器库。[原生测试](tests/export/Solver.lean)检查临时假设、两种模型和空子句，得到 `UNSAT SAT SAT UNSAT`。见[构建摘要](tests/export/SOLVER-RESULTS.json)。

## 第 47 阶段 · 用重建的编译器再编译 Lean SDK

- Windows x64 上，用汇编链接的 `lean.exe` 从空模块目录开始[重编 SDK](windows/BOOTSTRAP.md)。2,890 个模块的 C 输出逐字节一致，重新生成的汇编、COFF、反汇编和整个 SDK ZIP 与对照相同。
- 再次生成静态库并链接编译器，普通版和 UTF-8 版分别与各自首轮的 EXE 逐字节相同。两种程序加载新生成的模块，10 项独立测试全部通过。缓存文件另外比对，17,328 个文件中 81 个在版本与提交标记之外仍有差异。见[实测摘要](tests/export/SDK-RESULTS.json)。
- 重建的 SDK 由上游内核重新检查，覆盖 99,880 条定理记录。另在完整基线上重放 12,120 个模块，共 585,804 条定理记录。接受的公理、跳过的声明与手写汇编检查器的覆盖率分别统计。

## 第 46 阶段 · 手写汇编检查可判定命题

- 新的[声明读取器](lean4/cache-decision.inc)支持两种 `Decidable` 结构。Lean 4.19 的两支构造器可以携带否定或肯定证明。4.39 的单构造器可携带一个值及其满足条件的证明。[两平台样例](tests/core-check/cache.md#可判定命题)还检查依赖字段、跨模块调用和非法引用。
- Lean 4.19 的固定样本新增 43 条通过，保留上阶段全部 282 条。Mathlib 通过 91/817，Init 通过 234/795。两种格式另有 301 次检查，包括 220 次单独变异。Windows 便携包自测增至 86 项。
- Lean 4.39 的[六个 Init 模块](tests/v5/proofs.md)补齐依赖后通过 160/662。全库单模块模式通过 56/585,804。两种模式有重叠，不能相加。上游内核复核另计。

## 第 45 阶段 · 手写汇编检查见证与依赖字段

- [声明读取器](lean4/cache-witness.inc)按结构核对 `Nonempty` 和 `Exists` 一类的命题。[归约器](lean4/core-witness.inc)使用已核对的计算规则提取见证及其证明。Windows 便携包的 [Win7-Test.cmd](windows/Win7-Test.cmd) 包含 74 项检查。Linux 包的 [check.sh](linux/check.sh) 使用同一套正反例。
- Lean 4.19 的[固定样本](tests/core-check/cache.md#测试结果)中，Mathlib 通过 79/817，Init 通过 203/795。上阶段通过的 216 条均保留，新增 66 条。两种缓存另测了 199 次，其中包含 136 个分别改动的输入。
- Lean 4.39 的[六个 Init 模块](tests/v5/proofs.md)在有依赖时通过 138/662。全库单模块检查通过 48/585,804。这个数字只衡量手写规则的覆盖范围。使用上游内核的 [Kernel-Replay](windows/COMPLETE.md) 另行报告。

## 第 44 阶段 · 手写汇编内核核对两个构造器和分支

- [读取器](lean4/cache-branch.inc)按结构识别形如 `Bool` 和 `Or` 的归纳声明。[归约器](lean4/core-branch.inc)区分两侧构造器、嵌套归约和暂时无法计算的参数。Windows 便携版自测增加到 64 项，随包附有 [Win7-Test.cmd](windows/Win7-Test.cmd)。
- Lean 4.19 的[固定依赖样本](tests/core-check/cache.md#测试结果)中，Mathlib 通过 49/817，Init 通过 167/795。两套缓存的[分支测试](tests/core-check/branches.py)包含 177 个独立改动的反例。
- Lean 4.39 的[六个 Init 模块](tests/v5/proofs.md)提供依赖后通过 135/662，比上一版多 17 条。单模块模式在 585,804 条定理记录中通过 45 条。手写汇编验证器只覆盖有限的类型和规则，另有一套使用上游内核的全库复核流程。

## 第 43 阶段 · Windows 离线整合包与证明复核

- [Windows 离线整合包](windows/COMPLETE.md)包含原生 Lean 与 Mathlib、编译工具、证明复核和独立的手写汇编便携目录。现代工具使用[汇编写入的 UTF-8 资源](windows/utf8.s)。在 Windows 11 x64 的中文和空格目录解压运行四组自测后，全部 73,298 个发布文件通过校验。Windows 7 兼容检查只覆盖便携目录。
- [本机验收记录](tests/export/COMPLETE.json)包含两个从 Lean、C 和汇编构建的样例及 Init 复核。重建的上游内核从空环境载入 687 个模块，检查了 49,313 条定理记录，包含 1,048 条额外验过证明体的重名记录。手写汇编内核的独立覆盖范围见第 41 阶段。

## 第 42 阶段 · 在 Windows 上把自己的 Lean 文件编到 EXE

- [LeanAsmBuild](windows/BUILDER.md) 可从单个可信的 `.lean` 文件生成 C、Intel 汇编、COFF、带重定位的反汇编清单和本机程序。随包工具支持从 C 或汇编重新构建，保留 `.olean` 供证明检查。命令行驱动用 GNU 汇编实现，编译使用重建的 Lean 和随包的 Clang/LLVM。
- 两个[对照样例](tests/export/BUILDER.tsv)包含精简导入和完整 `import Mathlib`。每个样例从 Lean、C 和汇编三种输入生成的 EXE 逐字节相同，262 个输入的结果都与参考程序一致。该工具面向现代 Windows x64。Windows 7 使用下方的手写汇编便携包。

## 第 41 阶段 · 在手写汇编内核中检查异构相等

- [声明读取器](lean4/cache-indexed.inc)和[归约器](lean4/core-indexed.inc)支持形如 `HEq` 的双索引自反关系，以及无参数空命题和单元素命题的消去。识别依据是声明和规则的结构。两套缓存入口共用内核。Windows 便携包已包含 54 项自测。
- Lean 4.39 的六个 Init 模块提供依赖后，662 条定理有 118 条通过、544 条暂不支持、0 条拒绝。`apply_eqRec`、`HEq.symm` 和 `HEq.trans` 现在通过。[单模块全量检查](tests/v5/proofs.md)中，585,804 条记录有 35 条通过，其余缺少依赖或超出支持范围。这两组有重叠。
- Lean 4.19 的[固定依赖测试](tests/core-check/cache.md#测试结果)中，Mathlib 通过 47/817，Init 通过 144/795。每个 Mathlib 定理都用原始和压缩输入分别检查。两平台的自定义关系测试包含 71 个单独改动过的反例。

## 第 40 阶段 · 从汇编重建 Windows 上游内核和运行时

- [重建流程](windows/RUNTIME.md)覆盖所选 Windows 配置的 77 个上游 C++ 编译单元。经汇编和直接编译的 COFF 目标只清零时间戳后逐字节一致。新 `lean.exe` 由这两个 C++ 库、两个入口目标和第 38 阶段的模块库链接，仍使用第三方原生库。
- [离线测试包生成器](windows/offline.py)包含 Lean、Lake、LeanExport、LeanChecker、LeanIR、完整 Mathlib 示例和 12,120 个模块的数据。解压到不同位置，通过[离线自测](windows/Offline-Test.cmd)和 [18 项独立进程测试](tests/export/offline_check.py)，包括篡改证明的反例与完整 Mathlib 导出 C 的对照。
- 这是现代 Windows x64 工具。已有模块数据取自快照。这里的证明重放使用上游内核，项目独立的手写汇编内核覆盖率另计。

## 第 39 阶段 · Windows 上运行重新汇编的 Lean 模块

- [现代 Windows 构建说明](windows/ASSEMBLY.md)提供精简的 Lean 前端、两个 Mathlib 程序和 Lake 入口。完整 `import Mathlib` 的程序保留了全部 8,803 个 Mathlib 模块的初始化符号。运行时无需 Lean DLL。
- [25 项进程测试](tests/export/windows_native.py)包含证明正反例、元数据、C 输出、错误处理和四种执行方式各 264 个输入。使用重建前端再次编译前端入口和完整导入程序，生成的两个 EXE 分别与第一次构建逐字节一致。
- 这组构建使用已有的模块数据、C++ 内核和运行时，要求现代 Windows。Windows 7 的静态检查和自测仍针对便携包。

## 第 38 阶段 · 两个平台的完整模块导出与静态库

- 同一份 4.39 快照在 Windows x64 和 Linux x86-64 各导出 [12,120 个模块](tools/RESULTS.tsv)，包括 2,890 个 SDK 模块、7 个依赖包的 427 个模块、8,803 个 Mathlib 模块。每个平台都有 517,741 个公开函数标签，包含初始化、装箱和辅助函数。
- [复现方法](tools/README.md#静态库)提供 Lean、C、Intel 汇编、可重定位目标和反汇编清单。两平台逐模块核对了输入、重组结果和符号。各自的 `libLeanAsm.a` 含 12,115 个模块，另存五个带入口的目标。Linux 用整库链接测试程序并运行，12 个函数的 133,136 个结果全部通过。
- 这些是编译器生成的汇编。便携版的手写内核、第三十七阶段的证明覆盖率和 Windows 7 静态检查范围保持不变。Git 保存导出与验证工具、测试和摘要，大体积生成文件留在本地。

## 第 37 阶段 · 刚性宇宙层级的等价判断

- [汇编实现](lean4/core-level.inc)在结构不同的情况下可以判断含 `max`、`imax` 和后继的表达式是否对所有参数取值都相等。精确比较最多处理七个不同参数，超过资源上限会保守地返回失败。[5,260 对样本](tests/core-check/README.md#刚性宇宙层级)在两平台的两条汇编路径中结果一致，并与 Lean 4.39 的 `Level.isEquiv` 相符。
- `ChoiceProof` 增加六个通过的层级变换样例。Windows 包的 48 项自测包含其中两条。对六个 Init 模块再测，附带依赖的 662 条定理中 56 条通过、606 条暂不支持。`apply_eqRec` 的声明类型现在通过了检查，证明体仍未通过。未附带依赖的 [12,120 个模块](https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly/blob/stage37/tests/v5/PROOF_RESULTS.tsv)结果与上一阶段一致。

## 第 36 阶段 · 批量复核与逐库覆盖率

- `lean-v5-check ROOT.olean --all` 按缓存中的顺序逐项检查，支持 `--lean-path` 与显式依赖。`--batch` 接受 NUL 分隔的模块路径，每次独立检查一个模块。用法与状态码见[批量检查](tests/v5/proofs.md#批量检查)。
- Windows 全量[结果](https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly/blob/stage36/tests/v5/PROOF_RESULTS.tsv)覆盖 12,120 个模块，定理名称和顺序与同版 Lean 的记录逐项一致。在不提供外部模块时，585,804 条中有 33 条通过，585,771 条暂不支持。另选六个 Init 模块的 662 条定理，在提供依赖后有 56 条通过，605 条暂不支持，1 条被当前内核拒绝。六模块的两种结果已在 Linux 逐条复验。未通过不表示命题为假。

## 第 35 阶段 · 用汇编内核复核 Lean 4.39 的证明子集

- [lean-v5-check](tests/v5/proofs.md) 可从完整分片重建受支持的类型与证明，并交给独立汇编内核逐项检查。支持显式提供依赖，也可通过 `--lean-path` 读取导入图。原 `lean-cache-check` 保留 4.19 格式。两个程序都不会自动转交给官方 Lean。
- 两平台分别执行 [131 项测试](tests/v5/proofs.py)，包括官方模块中的 `Eq.symm`、`Eq.trans`、`congrArg`、`Iff.mp` 等定理。25 处独立改动包括互换两条不同类型的证明。被替换的表达式虽然仍然闭合，类型检查会拒绝。当前仅支持有限的构造和消去规则，前两阶段的全量统计不能算作证明通过数。

## 第 34 阶段 · 定理证明的表达式图

- [汇编遍历器](mathlib4/v5_expr.inc) 从 v5 类型和定理证明的根出发，检查表达式引用、共享节点、环和绑定变量。运行 `bin/mathlib-v5 --expr examples/PartExample.olean AssemblyV5.flipEquality` 可看到类型与证明分别有 16 和 18 个不同的表达式节点。Windows 加 `.exe`。
- [全量对照](tests/v5/EXPR_RESULTS.tsv)覆盖 12,120 个模块的两种视图。完整视图的 585,804 条证明按每个根分别去重后共计 197,784,967 个节点。Windows 的节点数和 `sorryAx` 标记与同版本 Lean 逐条一致，Linux 另行核对五个模块。
- `--expr` 也报告当前表达式是否直接引用 `sorryAx`。[专门用例](tests/v5/DirectSorry.lean)区分直接引用和经其他定理间接引用。即使两个标志都是零，也不能据此断定证明成立或依赖中没有占位证明。详见[对照方法](tests/v5/README.md)。

## 第 33 阶段 · 在汇编中读取 Lean 4.39 的完整模块

- [mathlib-v5](mathlib4/module_v5.s) 按顺序读取 `.olean`、`.olean.server` 与 `.olean.private`，支持查询名字、列举全部声明和定位类型与定理证明的根节点。加 `--public` 可只读公开分片。随包样例 `AssemblyV5.flipEquality` 在公开分片中是 `stored-axiom`，在完整模块中是 `stored-theorem`。
- [对照测试](tests/v5/README.md)覆盖 8,803 个 Mathlib 模块、427 个依赖模块和 2,890 个 Lean 工具链模块。Windows 汇编程序的两次输出分别与官方 Lean 的 `readModuleDataParts` 逐字节一致。完整视图含 884,765 条声明，其中 585,804 条保存为定理。这里统计文件内容，尚未检查这些证明是否成立。

## 第 32 阶段 · Lean、Mathlib 批量汇编与可运行示例

- [批量工具](tools/README.md)从工具链副本重编已安装的 Lean 模块，读取已构建的 Mathlib 和依赖包中的 C 文件。分别生成 Windows 和 Linux 汇编、可重定位目标文件、反汇编清单。每份汇编都重新组装并与直接编译 C 的目标文件比对。ZIP 内含可搜索的离线索引、逐文件摘要和函数符号表。
- 从 `Init.Data.UInt.Basic`、`Mathlib.Data.UInt`、`Mathlib.Data.Bool.Basic` 选取 12 个不依赖运行时的函数，保留 [Win64](windows/lean-math.s) 与 [System V](linux/lean-math.s) 两套真实指令。两边的便携包均带 `lean-math-check`。[手写汇编驱动](tests/export/leaf.s)核对 133,136 个结果。常规构建直接组装仓库中的源码，不需要官方工具链。
- 此处的 12 个函数取自编译器输出。它们与手写运行时可分别复验。上游编译会擦除证明，导出指令不等于重新检查定理。独立内核的验证范围仍见第 29 阶段。

## 第 31 阶段 · 从目标文件还原可重新组装的汇编

- 新增手写的[目标文件读取器](lean4/uint64-decode.inc)。对本项目 `--compile-u64-o` 生成的目标文件运行 `bin/lean --disassemble-u64-o examples/Mix.o > recovered.s`。Linux 使用 ELF64，Windows 使用 AMD64 COFF。Windows 窗口可点“反汇编 .o”，再点“另存 .s”。
- [往返测试](tests/uint64/recover.py)覆盖常量、栈槽、嵌套条件、函数调用与错误输入。42 个程序分别对比源文件生成的汇编、直接生成的目标文件及还原后重新组装的版本。格式限制与[使用方法](lean4/UINT64-COMPILER.md)见编译器说明。其他工具产生的目标文件可以用 `llvm-objdump -dr` 查看指令和重定位。

## 第 30 阶段 · 运行时字符串

- [字符串汇编实现](lean4/string-core.md)增加 26 个入口，处理 UTF-8 构造和修复、字节位置、截取、写时复制、字符列表、字节数组及字符串散列。两边的便携包都可运行 `bin/lean-runtime-check strings`，Windows 使用 `.exe` 后缀。
- [对照驱动](lean4/string-oracle.c)覆盖全部双字节输入、Unicode 编辑和长列表等情形。两平台的 70,402 条结果与官方 Lean 4.19.0 参考输出逐行一致。

## 第 29 阶段 · 等式消去和结构中的蕴含

- [汇编读取器](lean4/cache-indexed.inc)根据声明的实际类型识别带索引的自反关系，检查构造器、依赖消去器、宇宙实参和计算规则。[内核](lean4/core-indexed.inc)可检查 `Eq.symm`、`Eq.trans`、`Eq.subst`、`congrArg`，以及同一形状的自定义关系。结构字段支持命题间的蕴含，可用来检查 `Iff.mp` 和 `Iff.mpr`。
- 在 Windows 与 Linux 上分别验证了[134 个正反例](tests/core-check/relations.py)，其中含 48 处独立改动。提供[固定的十个模块](tests/core-check/imported.py)后，六个 Mathlib 模块可通过 36/817，三个 Init 子模块可通过 114/795。Mathlib 原始与压缩输入的 817 对结果全部一致。未提供外部模块时仍为 4/817。见[验证边界](tests/core-check/cache.md)。

## 第 28 阶段 · 闭包调用和惰性求值

- 两个平台共享[闭包和 Thunk 汇编实现](lean4/closure.md)。支持 1 到 16 个参数的直接调用以及大元数的数组调用，可分批传参、处理多余参数和管理共享引用。多个读者同时请求同一个惰性值时只执行一次计算。
- 发布包新增 `bin/lean-runtime-check`，Windows 加 `.exe`。两边的独立汇编自测均通过。Windows 上与官方 Lean 4.19.0 比对了 3,600 条测试记录，Linux 在虚拟机中执行同一测试并与官方结果逐行核对。未实现完整的任务调度和并发运行时。

## 第 27 阶段 · 跨模块证明、定义与结构投影

- 汇编命令 `lean-cache-check ROOT THEOREM --lean-path` 可从 `LEAN_PATH` 读取普通导入，最多载入 1,024 个模块。省略该开关时，仍由调用者逐个指定依赖，程序忽略环境中的搜索路径。
- 新内核先检查被引用的安全定义的类型和定义体，再展开使用。它能从缓存验证一类无递归的 Prop 结构、构造器和投影，支持 `Fact.out`、`Fact.elim` 和自定义结构。具体限制见[缓存验证](tests/core-check/cache.md)。
- 六个固定 Mathlib 模块的 817 条定理，仅给单模块时有 4 条通过、813 条超出支持范围。原始模块与压缩归档逐条一致。Windows 和 Linux 使用[同一组 81 个测试](tests/core-check/native.py)，包括错误字段、定义体、导入环、同名声明及 72 个模块的导入图。

## 第 26 阶段 · 按平台构建和直接写入 ELF64

- 两个平台使用同一个 `--compile-u64-o INPUT OUTPUT` 命令直接写出本机目标文件。[x64 编码器](lean4/uint64-x64.inc)处理机器指令和分支修正。[Linux ELF64](linux/uint64-format.inc) 与 [Windows COFF](windows/uint64-format.inc) 各自实现文件格式及导出约定。
- 在仓库根目录使用 `make -C linux package` 生成含自测的 Linux 便携包，原有 `make` 目标保持可用。Windows 可按[构建和打包步骤](windows/README.md)生成含中文窗口和离线自测的 ZIP。
- [编译路线对照](windows/LAB.md)说明了手写汇编、官方 Lean 生成 C、目标文件及反汇编文本四者的区别。

## 第 25 阶段 · Windows x64

- 解压便携包后打开 `LeanAsm.exe`，可载入示例、检查支持的证明、生成汇编、保存 `.o` 目标文件。`WinCheck.exe` 直接运行自测，`Win7-Test.cmd` 额外保存系统版本和退出码。
- `bin\lean.exe --compile-u64-o examples\Mix.lean demo.o` 直接生成可链接的 AMD64 COFF，入口名为 `lean_u64_eval`。现有 `--compile-u64` 仍输出汇编源码。
- 缓存证明检查继续使用 Lean 4.19.0 的 v2 格式。Windows 增加两个已验证的 Lean 4.39 开发构建的 v5 元数据查询。完整导入 Mathlib 的试验使用独立的官方工具链副本。
- Windows 11 x64 已运行本机测试。Windows 7 x64 目前通过静态兼容检查，仍待实机复验。详见[构建、使用及验证](windows/README.md)。

| 项目 | 此版本实现 | 上游基线 |
| --- | --- | --- |
| Lean 4 | 独立静态程序可检查部分命题策略和依赖类型源码，可把部分 UInt64 函数编译成汇编或直接生成本机目标文件。原生运行时覆盖内存、自然数算术、对象数组、表达式和层级构造、抽象、代入与归约等。缓存命令可直接检查部分闭证明，沿导入图递归验证同模块及跨模块引用。| [v4.19.0 · 6caaee842e94](https://github.com/leanprover/lean4/tree/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime) |
| Elan | 可离线安装管理器和六个代理，通过 `lean`、`lake` 等六个标准命令名代理已安装工具链，解析工具链描述符和目录名，可从本地 tar、tar.gz 和 tar.zst 发行归档安装固定工具链，从参数、环境、项目文件和本机设置选择工具链并启动命令，支持设置默认工具链、列举、链接和卸载工具链，设置目录覆盖、显示当前选择及版本、定位或运行所选工具链上的命令。可离线解析本机已安装的 stable、beta 和 nightly 频道，并用 `dump-state --no-net` 输出选择状态。 | [v4.2.4 · 227caca13372](https://github.com/leanprover/elan/blob/227caca133724d5516bee25c2aeb3e609478f2d8/src/elan-dist/src/dist.rs) |
| Mathlib4 | 将 `Nat.succ_injective` 表示为汇编数据，提供汇编证明检查器和 Lean 证明导出程序。直接查询编译好的 `.olean`，支持流式接收声明名称，可沿导入遍历、批量索引声明、导出定理的类型、证明和元数据。可从压缩缓存列出导入关系、在内存中逐模块重放证明，按模块恢复所需依赖或批量恢复完整 Mathlib 缓存供官方 Lean 导入，直接读取 `.ltar`、建立跨归档声明索引并以流式输入复用同一索引，并用任意精度自然数执行 `Nat.pair`、`Nat.unpair`、整数对数的向下、向上取整，整数平方根及余数计算、二进制置位索引及可寻址索引的斐波那契数计算。 | [v4.19.0 · c44e0c8ee63c](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/Mathlib/Data/Nat/Basic.lean#L55) |

对固定版本的 6,306 个 Mathlib 模块运行了受限证明检查，319,670 条定理记录的分类与验证范围见[证明重放实测](mathlib4/REPLAY.md)。存放已编译模块的 `.olean` 和压缩的 `.ltar` 均可批量读取。[全库模块清单与复现](mathlib4/CATALOG-FULL.md) · [模块缓存配置与发布版耗时](mathlib4/CATALOG-ASSOCIATIVITY.md)

## 构建与验证

在 Linux x86-64 上用 GNU Make 和 Binutils 从本目录构建。运行测试还需常见的 shell 命令行工具、GNU tar 和 Python 3。

```sh
make
make test
```

构建产物按项目存放在 `build/{lean4,elan,mathlib4}/`。其中包括两种 Lean 汇编静态库、统一的 lean 命令、闭项检查器、缓存定理检查器、命题源码检查器、UInt64 编译器、本地工具链管理器、启动代理、证明导出程序，以及读取 `.ltar`、LGZ 流和 `.olean` 的三个命令。

```sh
build/lean4/lean --version
build/lean4/lean tests/frontend/core/accept.lean
build/lean4/lean --compile-u64 tests/uint64/modules/let-branch.lean
build/elan/elan-asm-descriptor parse leanprover/lean4:v4.19.0
build/elan/elan-asm-descriptor dir leanprover--lean4---v4.19.0
build/elan/elan-asm-run /path/to/lean-4.19.0-linux lean --version
build/elan/elan-asm-proxy lean +/path/to/lean-4.19.0-linux --version
build/elan/elan toolchain list
build/mathlib4/export-lean
make test-upstream LEAN=/path/to/lean-4.19.0-linux/bin/lean
build/mathlib4/mathlib-ltar --list /path/to/cache.ltar
# 以下两条命令使用 Mathlib/Data/Set/Defs 对应的归档
build/mathlib4/mathlib-ltar --lookup SetDefs.ltar Set.ext
build/mathlib4/mathlib-ltar --term SetDefs.ltar Set.ext
build/mathlib4/mathlib-olean --term /path/to/Mathlib/Data/Nat/Basic.olean Nat.succ_injective
```

`make test` 运行独立的汇编测试。`make test-lean` 需要官方 Lean v4.19.0。它把证明证书转换为 Lean 源码，再由官方 Lean 检查该命题的证明。`make test-upstream` 还会用系统链接驱动和官方 Lean 动态库分别链接对照程序，逐行比较原生数据访问器、函数应用链以及松散绑定变量位移入口的结果。

## 第二十四阶段

- `lean-cache-check ROOT THEOREM MODULE=FILE...` 现在能从原始 `.olean` 或单模块 `.ltar` 直接建立最多 32 个模块的导入环境。汇编程序规范化逻辑模块名，读取普通导入，计算传递闭包并拒绝环；仅在根模块可达的缓存中按完整名称解析声明，不能用未导入模块注入同名定理。
- 跨模块引用仍逐项检查被引用定理的声明类型和证明，并在调用方的实际宇宙层级重新检查实例。固定 Lean 4.19.0 生成的三层缓存验证了直接引用、传递引用和符号宇宙；原始与压缩输入混用均通过。16 个端到端案例还覆盖缺少中间模块、缺少叶模块、逻辑名冒充、重复模块、跨模块同名声明、截断缓存和篡改后的导入环。
- 该入口尚不自动搜索整个工具链或 Mathlib 缓存，也不能解析一般定义、归纳常量和投影。未提供但与当前证明无关的导入允许缺席；证明实际引用它时会拒绝。本阶段扩展的是独立汇编缓存内核，不把官方 Lean 的测试编译过程计作产品实现。

## 第二十三阶段

- [缓存检查器](tests/core-check/cache.md)支持同模块定理之间的引用。它按实际依赖顺序验证证明，并对有宇宙参数的定理分别检查通用声明与实例。互相引用、缺失声明和损坏的依赖都会被拒绝。
- [汇编内核](lean4/STANDALONE.md)新增带已检查常量表的内部入口。1,000 轮对象身份、作用域与引用计数测试通过。三种缓存格式及错误输入合计 164 次调用与预期一致。
- [直接依赖统计](tests/core-check/dependencies.py)检查了固定版本的 48,940 条工具链定理和 817 条 Mathlib 样本。后者有 813 条引用模块外的声明，另有两条需要本模块的归纳类型和投影支持。这批 Mathlib 样本能直接验证的仍为两条。两项语法统计都不代表已验证的证明数量。

## 第二十二阶段

- 新增独立的 [Lean 汇编运行时和类型检查器](lean4/STANDALONE.md)。整库静态链接检查无未解析符号。12 种 Expr 构造器的 14,649 条记录在官方实现和两种汇编链接方式下相同。另有 [37,149 组 Nat 算术](lean4/nat-arith.md)、[4,950 组数组操作](lean4/array-core.md)及[内存管理测试](lean4/standalone-memory.md)。
- [依赖类型源码](lean/frontend/CORE.md)支持显式参数、依赖函数、同文件已验定义和局部绑定。910 条源码判定与官方一致。[内核对照](tests/core-check/README.md)另测 296 组固定输入和 30,000 组生成输入，包含 η、证明无关性以及错误证明。
- [正式版 1,471 个模块的表达式对照](lean4/EXPR-SHIFT.md)覆盖 7,102,388 个模块内去重节点。位移、代入和抽象共 142,047,760 次比较全部一致。仍待使用汇编工具链从源码构建这些模块。
- [命题检查器](lean/frontend/README.md)新增 apply、all_goals、<code>&lt;;&gt;</code>、focus、目标轮换等。134 份固定样例与 6,282 组生成用例通过。两种源码检查路径仍有各自的语法及检查规则。
- [编译器](lean4/UINT64-COMPILER.md)可编译局部 let、if 分支及无符号比较。42 个程序的 2,688 个机器码结果与官方一致。新分支测试的 1,200 个表达式中仍有 240 个只被官方接受。
- [缓存读取和原生检查](tests/core-check/cache.md)支持直接输入 .olean 或 .ltar。六个真实模块的 817 条定理中，新内核分别从原始和压缩模块中通过相同的两条，其余 815 条尚不支持。与旧重放器的全库统计分列。
- [统一入口](lean4/lean-command.s)支持命题文件、依赖类型文件和 UInt64 编译三种模式。使用 Elan 从离线包安装后，实测三种模式均可独立运行。

## 第二十一阶段

- Mathlib 的 319,670 条定理中，汇编程序重放通过 9,931 条，覆盖 2,275 个模块。其中 5,422 条同时通过声明类型检查，4,509 条以声明类型良构为前提，309,739 条仍未验证。相较上一阶段，新增通过 1,473 条，另有 333 条补上声明类型检查。[逐条清单](mathlib4/proof-results.tsv) · [规则与限制](mathlib4/RULES21.md)
- 新增乘积、子类型与存在量词的部分依赖类型检查。对 319,670 条记录逐一比对，汇编与独立分类程序给出的结果一致，7,317 个命题类型通过官方内核复验。[声明类型检查](mathlib4/statement21.md)
- 官方 Lean 复核可以从本机压缩缓存按批次恢复依赖，换用新名称重新提交每条定理，核验后丢弃临时环境。本阶段通过汇编重放的 9,931 条原始类型与证明均已由官方内核重新检查通过。可运行 `test-replay-closure-kernel` 复验。[复验步骤](mathlib4/RECHECK-DEPENDENCIES.md)
- Lean 前端支持 `constructor`、`left`、`right` 和嵌套分支，可顺序完成多个目标。120 份固定样例和 4,642 个生成测试均与官方 Lean 一致。[支持的策略](lean/frontend/README.md)
- Lean 运行时增加 10 个抽象、自由变量替换及装箱入口。20,064 次构造表达式对照与 6,394 次真实缓存表达式往返测试通过。[ABI 和测试](lean4/EXPR-ABSTRACT.md)
- Elan 新增非交互式离线安装器。管理器和六个命令代理可独立安装。22 次调用与官方 4.2.4 一致，通过代理编译得到的 Lean 测试模块和直接编译结果逐字节相同。[使用独立目录安装](elan/MANAGER.md)

## 第二十阶段

- `mathlib-ltar --replay-module ARCHIVE_DIR LEAN_LIB_DIR MODULE...` 从本机压缩缓存按导入关系检查定理。顶层 `Mathlib` 可达全部 6,641 份归档。程序逐份核验 SHA-256，在内存中解码、重放并释放模块，无需写出约 4.38 GB 的编译模块树。[调用方法、输出格式和错误处理](mathlib4/CACHE-CLOSURE.md)
- 6,306 个 Mathlib 模块的 319,670 条定理中，有 8,458 条通过汇编重放。4,678 条同时通过声明类型检查，3,780 条以声明类型良构为前提。本阶段新增通过 1,691 条，并为另外 530 条原有证明补上类型检查。两组都通过了官方 Lean 的逐条复核。[证明规则](mathlib4/RULES20.md) · [声明类型](mathlib4/statement20.md) · [复核结果](mathlib4/replay-kernel-oracle.md)
- Lean 前端支持 `let`、`have` 和单目标 `by` 脚本中的 `intro`、`exact`、`assumption`。101 份固定样例和 3,562 组生成测试均与官方 Lean 判定一致。[语法和限制](lean/frontend/README.md)
- Lean 运行时新增 15 个 ABI 入口，涵盖变量代入、头部 β 归约、可选的 ζ 归约和数组反转。22,308 组构造表达式对照和 19,182 组真实缓存代入对照均通过。构造节点、分配内存等仍依赖官方运行时。[运行时覆盖](lean4/EXPR-INSTANTIATE.md)
- Elan 增加 `dump-state --no-net`，用 JSON 报告已安装工具链和当前选择。64 次调用的输出、退出状态和设置变化均与官方 4.2.4 一致。[离线查询](elan/MANAGER.md)

## 第十九阶段

- `mathlib-ltar --restore-module NEW_DIR ARCHIVE_DIR LEAN_LIB_DIR MODULE...` 从本地压缩缓存计算指定模块的依赖，验证每份归档的 SHA-256，只恢复需要的 `.olean`。从固定版本的 6,641 份归档读取的 33,342 项直接导入与官方 Lean 全部一致。`Mathlib.Tactic.DeclarationNames` 只需 3 份归档，`Batteries.Data.List.Basic` 只需 6 份，两者均已独立编译验证。[按模块使用与复验](mathlib4/CACHE-CLOSURE.md)
- 对已有归档列表，`--restore-olean` 可以只发布编译模块。顶层 `Mathlib` 的精简树含 6,641 个文件，合计 4,381,906,320 字节，逐文件与官方 leantar 相同。使用官方 Lean 编译 `import Mathlib` 后，测试输出与完整缓存恢复结果一致。[全库复验](mathlib4/CACHE-RESTORE.md)
- 汇编 Lean 前端增加否定和子表达式类型标注。77 份固定样例及 2,790 组证明和语法组合均与官方 Lean 4.19.0 判定一致。运行时移植了 20 个与宇宙层级相等、构造器查询有关的 ABI 入口，新增 4,755 条结果及引用计数等对照记录。[前端支持范围](lean/frontend/README.md) · [运行时验证](lean4/LEVEL-COMPARE.md)
- 汇编 elan 从本机安装目录解析 `stable`、`beta` 和 `nightly`。89 次命令与官方 elan 4.2.4 的离线行为一致，另从项目的 `stable` 配置实际选中 Lean 4.19.0 并编译证明。[工具链选择](elan/SELECTION.md)
- 官方 Lean 内核从直接依赖环境重新检查了 134 个 `Mathlib.Data.Nat.*` 和 `Mathlib.Logic.*` 模块中的全部 6,100 条定理。汇编规则在这批记录中验证了 144 条，全库仍累计通过 6,767 条。[模块重建的范围、计数与反例](mathlib4/REPLAY-MODULE-KERNEL.md)

## 第十八阶段

- 汇编程序逐模块检查 Mathlib 的 319,670 条定理记录。本阶段新增 176 条存储证明通过。另有 370 条原先以声明类型良构为前提的记录，现在也能验证声明类型。累计通过 6,767 条，其中 2,791 条同时通过封闭类型检查。累计通过的原始类型和证明均由官方 Lean 内核复核。[覆盖与模块重放命令](mathlib4/REPLAY.md) · [官方内核结果](mathlib4/replay-kernel-oracle.md)
- 独立声明类型检查现在支持限定载体上的 `Exists`、`Nonempty`、`Subsingleton` 和 `Ne`。单独验证为 `Prop` 的声明类型从 3,774 个增加到 5,071 个。[宇宙、绑定变量和反例](mathlib4/statement18.md)
- Lean 汇编前端支持 `↔`、`<->`、双向蕴含的构造和应用，以及自反、对称和传递。与官方 Lean 4.19.0 对照，65 个源文件样例、2,204 个证明或语法组合的判定均相同。[前端语法与复验](lean/frontend/README.md)
- Elan 的 `toolchain gc` 可以列出使用中的工具链及使用者、报告未使用的候选项，并支持 JSON 和显式清理。[本地管理命令与适用范围](elan/MANAGER.md)

## 第十七阶段

- 从 6,306 个 Mathlib 归档和 335 个外部依赖归档恢复顶层 `import Mathlib` 的完整缓存。汇编恢复器生成的 46,487 个文件均与官方 leantar 逐字节相同。经汇编 Elan 启动官方 Lean 4.19.0 后，导入、三个新证明的编译和错误证明拒绝测试通过。[完整缓存、复现命令与实测](mathlib4/CACHE-RESTORE.md)
- `mathlib-ltar --stdin0` 可连续查询、导出或重放同一压缩归档中的声明。6,306 个 Mathlib 模块上的 790,502 条声明查询均与官方枚举一致。[压缩缓存命令](mathlib4/LTAR.md)
- Lean 汇编前端增加析取、两条引入规则及分情况证明。56 个固定文件和 954 个证明与目标的组合均与官方 Lean 4.19.0 判定一致。[文法与证明规则](lean/frontend/README.md)
- Elan 增加纯汇编 gzip/DEFLATE 发行包安装。已安装官方 Linux Lean 3.51.1 完整 gzip 发行包和 4.19.0 完整 Zstandard 发行包，并通过代理编译和卸载测试。[离线安装验证](elan/INSTALL.md)
- `mathlib-pairing log B N` 与 `clog B N` 以任意精度计算自然数对数的向下、向上取整。1,486 个结果同时与整数参考计算及官方 Mathlib 缓存编译的实现一致。[定义与边界测试](mathlib4/NAT-LOG.md)

## 第十六阶段

- Lean 新增 `Expr.Data` 的七个投影、相等比较、应用元数据合成及对应装箱入口，共 18 个 ABI 入口。47,656 条固定版本差分记录逐项比较返回值、心跳、真实应用对象的存储值和单线程、多线程或持久对象的引用计数。[紧凑元数据布局与复验](lean4/EXPR-DATA.md)

## 第十五阶段

- Lean 新增两个表达式判定函数及其两个装箱入口，沿应用的函数端寻找 lambda，处理元数据和可选的 let 展开。用官方构造的表达式对照了返回值、对象所有权和运行时心跳计数，共 62,200 条记录。[头部 β 归约条件](lean4/EXPR-HEAD-BETA.md)
- `mathlib-olean --stdin0 --lookup FILE.olean` 从标准输入连续读取以 NUL 结尾的声明名，在一次进程内查询已解包模块。保留输入顺序和重复项，同一文件可以跨系统命令行参数长度限制连续查询。6,306 个真实缓存模块的 790,502 条查询全部匹配官方枚举。在单模块的 42,080 次热查询中，六轮耗时中位数从 3.773 秒降至 3.015 秒。[缓存命令](mathlib4/README.md)
- `mathlib-pairing bitindices N` 接受十进制自然数，按从低到高的顺序列出二进制展开中为 1 的位置。输入可超过 64 位。例如输入 18446744073709551617，返回 `[0, 64]`。[定义、输出与固定版本 Mathlib 对照](mathlib4/BIT-INDICES.md)
- `lean-u64-compile` 可以把按位运算和逻辑移位编译为 x86-64 机器指令。左移和右移的位数均按 64 取余。36 个文件产生的 2,304 个原生结果与官方一致。另测 610 个混合表达式，双方均接受的 428 个表达式产生 1,284 个相同结果。其源码语法、类型限制和可运行示例见 [UInt64 编译器](lean4/UINT64-COMPILER.md)。
- Elan 的离线安装支持 tar 中指向已解包普通文件的硬链接。用含真实 Lean 4.19.0 文件的发行包子集验证了硬链接安装、代理启动、生成与官方逐字节相同的 `.olean` 及卸载。另用完全由本仓库汇编构建的安装包，从 UInt64 源码经 Elan 选择工具链、汇编、链接到原生 ELF 执行，返回预期的 52532。[归档范围与复验](elan/INSTALL.md)

## 第十四阶段

- Lean 源码检查器支持 `True`、`False`、合取和投影，例如 `And.intro h.right h.left`。检查器会推导这些规则的隐式命题参数。48 个文件的接受或拒绝结果与官方 Lean 一致。[源码前端](lean/frontend/README.md)
- UInt64 编译器接受同一文件中先声明后调用的函数及常量。新增 5 个多定义文件，320 个调用结果与官方实现一致，含六个参数的重排、嵌套调用和局部名称遮蔽。[调用约定与样例](lean4/UINT64-COMPILER.md)
- Lean 的自然数比较增加 10 个与发行版兼容的 ABI 入口，另有 7 个对应上游头文件内联函数的可调用入口。214,144 条直接对照记录、108,490 条现有表达式调用记录均匹配。[自然数比较](lean4/NAT-COMPARE.md)
- `elan toolchain install` 能从指定本地目录读取固定版本的 `.tar` 或 `.tar.zst`，用汇编解包，并在检查通过后一次性发布到工具链目录。实际测试分别安装了独立汇编检查器和官方 Lean 4.19.0 发行包的五个文件。[归档布局、限制与验证](elan/INSTALL.md)
- 存储证明的汇编检查增加 619 条，覆盖量词否定、双重否定、与 True 的等式及证明无关性。固定全库共 319,670 条记录，当前 2,245 条同时通过封闭声明类型和证明检查，4,346 条在给定良构声明类型下通过，313,079 条仍未验证。通过汇编重放的 6,591 条均已用官方内核逐条复核原类型和证明。[新规则与测量](mathlib4/RULES14.md) · [官方内核复核](mathlib4/replay-kernel-oracle.md)

## 第十三阶段

- `lean-check` 能直接读取 Lean 源码，检查由命题变量和蕴含组成的定理。支持命名或匿名绑定、函数应用、嵌套 lambda，以及调用同一文件中先前已证明的定理。包含有效和错误写法的 27 个固定文件，在汇编程序和官方 Lean 中得到相同判定。[命题证明前端](lean/frontend/README.md)
- `lean-u64-compile` 将单个 UInt64 算术定义编译成可直接汇编和链接的 x86-64 函数。支持最多六个形参、任意长度的十进制字面量（受源码大小限制）、加减乘除、取余及一元负号。生成代码保留 UInt64 溢出、除以零和对零取余的上游语义。16 个定义共 1,024 个返回值与官方 Lean 一致。[文法、ABI 与复现](lean4/UINT64-COMPILER.md)
- `mathlib-catalog --stdin0` 可以连续读取任意批量的 NUL 分隔名称。790,502 条热索引声明查询由 4.549 秒降至 0.654 秒，输出逐字节一致；对 319,670 条缓存定理的流式重放也与按优先级解析后的预期分类一致。[条件与完整数据](mathlib4/CATALOG.md)
- 汇编 Elan 可以直接以 `lean`、`lake`、`leanc`、`leanchecker`、`leanmake`、`leanpkg` 六种命令名启动所选工具链。独立测试将仓库的汇编前端注册成项目工具链，并经 `lean` 代理检查有效和错误的定理。[命令行为](elan/MANAGER.md)
- Lean 的十个 Name 操作 ABI 入口与固定上游对照，另提供一个严格结构比较入口。官方固定版遇到某些数字名称哈希碰撞时会将不同名称判为相等；需要精确兼容或完整结构比较的调用者可以分别选用相应入口。[具体样例与对照](lean4/NAME-BASIC.md)
- 上游完整 Git 文件树及分组条目数已固定，可用三个上游仓库复核。各组件的完成条件与尚缺验证项目见[完整移植验收基线](verification/inventory/README.md)。

## 第十二阶段

- Mathlib 缓存中的 5,972 条存储证明通过汇编重放，其中 2,054 条也通过声明类型检查。新增覆盖 1,719 条定理记录。[证明规则与全库实测](mathlib4/REPLAY.md)
- `mathlib-catalog certify-prop INDEX peirce` 从缓存中的命题生成独立的 Lean 证明文件。全库 59 条经典命题的生成结果，在仅导入 Init 的官方环境中均通过了原声明类型的内核检查。[生成与复验](mathlib4/PROP-CERTIFICATE.md)
- 批量导出证明图时，汇编程序合并多个完整文本行后写出。已对原始模块与压缩归档计时并逐字节核对结果。[输出缓冲与实测](mathlib4/GRAPH-WRITE.md)
- Lean 新增六个宇宙层级查询函数及其六个装箱入口，与官方实现对照了 4,608 条观测。[宇宙层级遍历](lean4/LEVEL-TRAVERSE.md)
- Elan 支持卸载本地链接和已安装的固定版本工具链。解除本地链接时保留链接目标。[卸载行为与例外](elan/MANAGER.md)

## 第十一阶段

- 跨归档索引保存每条声明在模块数组里的序号，直接定位后再次核对完整名称，旧索引可以继续使用。[索引格式与实测](mathlib4/CATALOG-ORDINAL.md)
- 证明检查新增等式、合取和双条件规则，封闭命题检查扩展到部分带宇宙参数的局部类型和函数。[全库重放结果](mathlib4/REPLAY.md)
- 自然数运算新增 `mathlib-pairing fib N` 和 `fibpair N`，分别计算斐波那契数及相邻两项。[定义与对照](mathlib4/FIB.md)
- Lean 移植了元数据剥离以及遍历全称量词的五个函数和五个装箱入口。[遍历规则与上游对照](lean4/EXPR-BINDERS.md)
- Elan 新增 `elan show`，可查看本地已安装工具链、当前选择原因和编译器版本。[命令范围](elan/MANAGER.md)

## 第十阶段

- 从索引、压缩归档或已解包模块直接运行受限证明检查；支持的规则和全库逐项结果见[证明检查](mathlib4/REPLAY.md)。
- 跨归档缓存可设置 1–64 个槽，保留 64 MiB 的常驻映像预算。[参数、对照负载和计时](mathlib4/CATALOG-ASSOCIATIVITY.md)
- Lean 新增五个按名称或参数个数识别表达式的函数及五个装箱入口。107,520 条纯汇编对照记录与官方库一致。[表达式识别与运行时依赖](lean4/EXPR-RECOGNIZE.md)
- Elan 新增目录工具链覆盖项的列举、设置与移除，支持子目录继承和清理已失效的目录。[Elan 本地命令](elan/MANAGER.md)

## 第九阶段

全库缓存对照覆盖 Mathlib v4.19.0 的 790,502 条声明和 319,670 条定理记录。缓存读取和图导出已有全库覆盖；Lean 编译器、内核及 Mathlib 定理的独立汇编移植仍在进行。

- 新增 `mathlib-olean --terms FILE THEOREM...`，可直接从已解包模块中依序导出多条定理；跨归档命令 `mathlib-catalog terms` 可保留两个模块的解码映像。[缓存查询](mathlib4/CATALOG.md)
- Lean 新增 36 个汇编入口，识别表达式构造器、宇宙层级或字面量的形状。与官方动态库对照了 55,296 条含返回值、心跳和引用计数的记录。[Lean 表达式查询](lean4/EXPR-SHAPE.md)
- Elan 新增 `elan default TOOLCHAIN`，可将默认工具链写入本地设置。[Elan 管理命令](elan/MANAGER.md)
- `mathlib-pairing sqrtrem N` 输出整数平方根及余数，例如 `sqrtrem 27` 输出 `5 2`。已同官方 Lean 加载固定版本 Mathlib 所得结果对照。[多精度自然数运算](mathlib4/PAIRING.md)

## 第八阶段

`mathlib-ltar --terms` 和 `mathlib-catalog terms` 支持一次命令读取多个定理，连续读取同一归档时复用已解码的模块。[批量导出定理](mathlib4/CATALOG.md)

## 第七阶段

- **跨归档缓存查询**。为一批 `.ltar` 建立一次本地索引，随后按声明名称查种类和来源文件，或直接按定理名称导出证明。在固定版本 `Mathlib/Data/Nat/` 下全部 80 个模块上核对了 4,786 条声明。3,134 个定理共 709,180 行类型和证明图与查询官方解包文件的结果逐字节一致。[命令、优先级与文件格式](mathlib4/CATALOG.md) · [真实样本与计时](mathlib4/CATALOG-CORPUS.md) · [自然数目录全量核对](mathlib4/CATALOG-NAT-CORPUS.md)
- **Mathlib4 自然数配对**。新增两个真正执行数学计算的汇编函数 `Nat.pair`、`Nat.unpair`。独立程序支持超出 64 位的自然数，包含多精度算术与整数平方根。对公开缓存中编译出的上游实现完成了 1,848 次正反向对照。可用 `build/mathlib4/mathlib-pairing pair 3 5` 得到 28，反向运行 `unpair 28` 得到 `3 5`。[定义与对照测试](mathlib4/PAIRING.md)
- **Lean 绑定变量**。移植表达式中松散绑定变量的下标提升和降低，包括两个闭包入口。对 13 个模块中 61 个定理的 3,197 个表达式节点，与官方内核接口对照 38,364 次，比较返回结构、原节点是否复用和心跳增量。[运行时依赖与验证](lean4/EXPR-SHIFT.md)
- **Elan 本地命令**。新增 `elan which COMMAND` 和 `elan run TOOLCHAIN COMMAND [ARG...]`，用于定位命令和在已安装工具链下启动进程。另用官方 Elan 4.2.4 核对了 150 次离线调用的输出和退出状态。[Elan 管理命令](elan/MANAGER.md)

## 第六阶段

- **Mathlib4 压缩缓存**。`mathlib-ltar --lookup` 和 `--term` 在内存中还原选中的模块，`--cat` 可输出指定成员。13 份真实缓存的 91 个成员都与 leantar 0.1.15 解包结果逐字节相同。官方 Lean 枚举的 1,804 个声明和额外 13 次缺失查询均符合预期，61 个定理导出的 5,292 行类型和证明记录与读取已解包模块的结果一致。[命令和格式](mathlib4/LTAR.md) · [LGZ 对象重建](mathlib4/lgz.md)
- **Lean 4**。新增查找函数头、统计和收集参数、按上限剥离函数应用等 8 个定义，共 13 个 ABI 入口。用官方 v4.19.0 在 97 组对象图上逐入口对照，1,261 条记录一致。生成数组、处理大自然数和释放引用仍调用 Lean 运行时。[应用链入口与验证](lean4/EXPR-APP.md)
- **Elan**。`elan toolchain link NAME PATH` 注册已有的本地工具链，`elan toolchain list` 按上游规则列举。65 个场景的标准输出、标准错误、退出状态与目录状态均与 Elan v4.2.4 一致。其中一项对 1,548 个名称排序。[本地工具链管理](elan/MANAGER.md)

这批缓存共有 39 个 Zstandard 帧、70 个压缩块。汇编解码结果与系统 libzstd 逐字节一致。Zstandard 字典沿用 leangz v0.1.15 的 486,250 字节静态数据，以汇编数据指令保存。缓存命令和本地 Elan 命令均静态链接。热缓存单核测试中，从压缩包导出 `Set.ext` 的中位耗时为 1.832 ms，先强制解包再查为 8.429 ms，查询已有 `.olean` 为 0.257 ms。真实缓存的下载标识、校验和、声明核对及测速方法见[真实缓存验证记录](mathlib4/LTAR-CORPUS.md)。

## 第五阶段新增能力

- **Lean 4** 的原生访问器处理表达式哈希、变量标志、绑定方式，以及宇宙层级的哈希、深度和参数标志。用官方库对照的 15,360 条测试记录逐字节相同。另在 705 条真实定理上核对了 1,116,728 个返回值。[原生 ABI 与复现命令](lean4/KERNEL-DATA.md)
- **Elan** 新增 `elan-asm-proxy`。在实际项目目录运行 `elan-asm-proxy lean --version` 即可检查所选工具链。支持目录覆盖、祖先目录中的 `lean-toolchain` 及 `leanpkg.toml`、安装目录和默认工具链。138 次成功启动的标准输出、标准错误与退出状态和官方 Elan 4.2.4 相同。设置格式和选择优先级见[本地工具链选择](elan/SELECTION.md)。
- **Mathlib4** 的 `--term` 可展开全部六种 `DataValue`，包括嵌套语法、语法位置、共享文本及有符号大整数。从四个真实模块导出的 705 条定理共 117,664 条图记录，与 `Lean.readModuleData` 对照一致，另核对了每条定理的两个根偏移。`mathlib-ltar` 能读取未解包归档的目录和注释。对照了 76 个真实归档的 532 条成员记录。[元数据记录格式](mathlib4/TERM-METADATA.md) · [压缩缓存目录](mathlib4/LTAR.md)

## 第五阶段批量缓存查询耗时

用同一组参数对第四阶段和第五阶段汇编读取器交替计时，预热文件页缓存，计入进程启动、查找以及写出结果的时间。真实文件的正确性由使用官方 Lean 4.19.0 接口的独立程序核对。84 个模块共 17,828 条声明的输出、缺失项和重复查询均通过比较。其中 59 个模块达到了索引门槛，含 17,044 条声明。

| 查询工作量 | 第四阶段中位数 | 第五阶段中位数 |
| --- | ---: | ---: |
| `Mathlib.Data.Nat.Init` 全部 502 条声明 | 1.760 ms | 0.433 ms |
| `Mathlib.Tactic.Linter.FlexibleLinter` 全部 917 条声明 | 7.424 ms | 3.202 ms |
| `Lean.Meta.Basic` 全部 2,246 条声明 | 26.130 ms | 8.127 ms |
| 从 `Mathlib.Data.Nat.Basic` 递归查询 130 个混合名称 | 35.515 ms | 35.185 ms |
| 从同一入口递归查询 128 个均缺失的名称 | 202.318 ms | 54.378 ms |

单文件各计时 31 次，递归各计时 17 次。两组递归查询均访问 1,307 个模块。混合组取 `Mathlib.Data.Nat.Init` 声明表中每四条的第一条，再加入根模块声明、重复的 `Nat.succ` 和一个缺失名。该组中位数接近；明显提速出现在同一文件的大批量查询和持续存在大量缺失名称的递归查询。测试没有计入下载、解压、编译和内核证明检查。

## 第一至四阶段验证记录

- 哈希与固定提交编译出的 C++ 实现逐项比较 18,344 次，覆盖非对齐输入、尾部长度、随机种子和内存页边界。
- UTF-8 的 11 个入口与官方 Lean 4.19.0 发行版直接对照，覆盖全部 256 个单字节分类和 65,536 种双字节输入，以及固定种子的随机用例。
- UTF-8 余下 8 个公开符号通过 36,444 项上游对照。将三个汇编对象合并并替换进官方 `libleanrt.a` 副本后，使用官方 `leanc` 链接的 Unicode 程序运行成功。涉及 `std::string` 和 `std::vector` 的重载仍使用官方发行版的 libc++/libc++abi。仅构建汇编归档与运行 `make test` 无需链接这些库。
- Mathlib4 的 `--term` 与官方 `Lean.readModuleData` 逐节点比较了 `Mathlib.Data.Nat.Basic`、`Mathlib.Data.Nat.Init`、`Mathlib.Logic.Basic` 和 `Mathlib.Data.Set.Defs` 的全部 705 条真实定理，117,338 条数据记录一致。另用官方序列化的 13 个测试项覆盖全部 12 种 `Expr` 构造器。
- Elan 启动器通过 26 项受控测试，其中 16 项与官方 4.2.4 二进制的输出和退出状态一致。回归测试进入 `make test`。
- Elan 的 37 项汇编测试通过。另依据固定上游提交的规则对照了 402,234 个描述符输入和 97,656 个目录名输入。
- Mathlib4 的 16 项汇编测试通过。官方 Lean 4.19.0 接受了从证书生成的 `Nat.succ_injective` 同命题证明。

## Mathlib4 缓存验证与耗时

用 Lean 4.19.0 的 `Lean.readModuleData` 编译对照程序。在 83 个真实 `.olean` 模块上，模块计数和 15,582 条声明的分类查询结果均与汇编工具一致。30 项独立汇编测试通过。

对官方缓存的 `Mathlib/Data/Nat/Basic.olean` 预热后，分别为两种实现启动 31 次进程。下表为中位耗时，计入进程启动、文件访问、查询和输出。

| 相同的查询 | 使用官方 Lean 接口的对照程序 | 汇编读取器 |
| --- | ---: | ---: |
| 查询 `Nat.succ_injective` | 25.498 ms | 0.282 ms |
| 批量查询同一模块的 49 条声明 | 24.498 ms | 0.301 ms |

该测试只比较单模块的缓存元数据查询，未测量完整导入、编译或证明复核。不同机器和冷缓存下的耗时可能不同。

## 递归缓存查询核验

导入路径在 1,555 个真实 `.olean` 上与 Lean 对照，5,397 个普通导入路径一致，另外验证了仅运行时导入跳过。36 项查询与官方 `Lean.importModules` 及基于 `Lean.readModuleData` 的逐模块查找结果一致。随包测试覆盖菱形依赖、路径优先级、提前命中和缺失状态。

以 `Mathlib.Data.Nat.Basic` 的真实缓存为入口，对比两种广度优先的声明查询。预热文件缓存后各运行 11 次，计入进程启动和输出，取中位耗时。对照程序用 Lean 的 `Lean.readModuleData` 读取模块。

| 查询 | 访问模块数 | Lean 对照 | 汇编 |
| --- | ---: | ---: | ---: |
| 单个根模块声明 | 1 | 25.800 ms | 0.466 ms |
| 9 条本地及传递依赖声明 | 171 | 31.886 ms | 3.522 ms |
| 上述 9 条加一条缺失声明 | 1,307 | 64.691 ms | 21.100 ms |

上述结果衡量缓存声明查询。缓存下载、Lean 环境构建和内核证明复核均不计时。

## 覆盖范围

产品代码使用 GNU 汇编。Make、shell 和 Python 负责编排构建及测试，部分对照驱动使用 C 或 Lean。独立检查器、编译器和缓存命令运行时无需安装 Lean。供官方进程互操作的静态库仍会使用宿主内存管理和 C++ ABI。Elan 代理运行所选工具链中的实际命令。

Lean 的通用前端与编译器、完整内核、标准库及 Lake，Elan 的联网下载与在线安装、在线频道解析和自更新，以及 Mathlib4 全部定理和策略的源码移植仍待完成。读取缓存中的证明和元数据后，通用证明类型检查仍由 Lean 内核承担。三个完整上游项目的全套测试尚未运行。
