# Linux x86-64

第 173 阶段可在仓库根目录运行 `make -f linux/build.mk c-body BUILD_DIR=build` 构建 [C 函数体编译器](../tools/C-BODY.md)。解压便携包后，进入 `LeanAsm-Body` 运行 `sh Linux.sh`，重建两个平台的编译器并核对 70,712 个目标文件。Linux 测试使用隔离的 x86-64 虚拟机。

第 172 阶段的 [Linux 包](global/README.txt) 提供六个使用真实 Lean 运行时的程序及重链接脚本。在 Alpine x86-64 或配套 musl 环境执行 `sh Test.sh --verify`。Linux 端独立重建六个 ELF，整包在离线虚拟机中复验。

第 171 阶段用 `make -C linux c-global` 构建全局对象访问编译器，或用 `make -C linux global-fields` 进行字段往返和链接核对。在便携包中运行 `sh Linux.sh` 可复验 30 批双目标输出和两条运行路径。[全局对象说明](../tools/C-GLOBAL.md)

第 170 阶段用 `make -C linux proof-scan` 构建无 C 运行库的 x86-64 记录核对器。在离线包运行 `sh Linux.sh` 可重建两个目标文件并验证 56 条真实样例。用 `./Linux/lean-proof-scan 386682 < Review.bin` 复核一条历史误拒。[全库复验说明](../tools/PROOF-SCAN.md)

第 169 阶段把 9,663 个闭包调用函数放进完整静态库。在 Linux x86-64 musl 包中运行 `sh Test.sh --verify` 再运行 `bin/Shift 3 13 -4 7`。独立版使用 `sh Linux.sh`。构建支持前置 ELF 节头表的查看器可用 `make -C linux front-fieldview`。[实测数据与复验方法](../lean4/TRANSLATE.md)

第 168 阶段的[独立汇编运行时](../lean4/BOXED.md)提供静态 x86-64 ELF。解压后运行 `sh Linux.sh`，或用 `./Linux/Object 1516` 检查大参数回调。完整复建和共享地址空间测试已在隔离 Linux 环境通过。

第 167 阶段运行 `make -C linux -j2 apply-fields` 构建 lean-c-apply。解压本地离线包后运行 `sh Linux.sh`，可自动重建两个平台的工具、执行 96,630 次试验并核对两种目标格式。[闭包调用说明](../tools/C-APPLY.md) · [验证数据](../tests/apply/results.json)

第 166 阶段的 [Linux 使用说明](initializers/README.txt)包含示例、依赖和重新链接命令。在解包后的目录运行 `sh Test.sh --verify`。用 [Relink.py](initializers/Relink.py) 复验两个目标文件和三个程序。[实际链接和运行结果](../tests/init/linked.json)

第 165 阶段使用 `make -C linux -j2 init-fields` 构建 lean-c-init。Linux.sh 重新生成两个平台的编译器，在 Linux 执行 Mathlib 受控依赖图和 68 批双格式编译。[重现步骤](../tools/C-INIT.md)

第 164 阶段从仓库根目录运行 `make -C linux -j2 depth-fields depth-stress`，构建静态检查器并复验 34 个 ELF 对象。见[深度检查说明](../tools/DEPTH.md)。

第 163 阶段使用 `make -C linux -j2 mix-fields` 构建 `lean-c-mix`，可在 x86-64 Linux 上同时编译和恢复 COFF、ELF。[操作说明](../tools/C-MIX.md)包含两种格式的复验步骤。

第 162 阶段运行 `make -C linux -j2 make-fields`，构建 [双目标编译器](../tools/C-MAKE.md)。可执行文件是 `build/lean4/lean-c-make`，离线包运行 `sh Linux.sh`。

第 161 阶段运行 `make -C linux -j2 call-fields`，构建 [双目标编译器](../tools/C-CALL.md)。可执行文件是 `build/lean4/lean-c-call`，离线包运行 `sh Linux.sh`。

第 160 阶段运行 `make -C linux -j2 leaf-fields`，构建 [双目标编译器](../tools/C-LEAF.md)。可执行文件是 `build/lean4/lean-c-leaf`，离线包运行 `sh Linux.sh`。

第 159 阶段运行 `make -C linux -j2 defaults-fields defaults-stress`，构建 [结构体检查器](../tools/DEFAULTS.md)。小包在 Linux x86-64 使用 `sh Linux.sh`，应看到 10 行 PASS。

第 158 阶段运行 `make -C linux -j2 rules-fields rules-stress`，构建 [结构体检查器](../tools/ELIMINATION.md)。小包在 Linux x86-64 使用 `sh Linux.sh`，应看到 8 行 PASS。

第 157 阶段运行 `make -C linux -j2 records-fields records-stress`，构建 [结构体检查器](../tools/STRUCTURE.md)。小包在 Linux x86-64 使用 `sh Linux.sh`，应看到 7 行 PASS。

第 156 阶段运行 `make -C linux -j2 test-elan-elf`。使用[汇编链接器](lean-link-elan.s)从 172 份输入生成上游 Linux Elan 4.2.4，核对 81,848 条输入重定位。完整包运行 `sh Linux.sh`。布局依赖和运行环境见[构建说明](../tools/ELAN-ELF.md)。

第 155 阶段使用 `make -C linux -j2 share-fields share-stress` 构建[共享证明检查器](../tools/SHARING.md)，验证 33 份 ELF 字段汇编和静态库。独立离线包运行 `sh Linux.sh`，同时核对 Windows 版本的文件摘要。

第 154 阶段支持[交叉生成 Windows 窗口](../tools/GUI-REBUILD.md)。运行 `make -C linux -j2 test-gui-tools gui-fields`。独立包中执行 `sh Linux.sh --custom`，依次检查静态 ELF 工具、COFF 对象、资源和 PE 映像。Linux 核对文件，窗口在 Windows 上运行。

第 153 阶段加入[指令清单与编译检查](../tools/FIELD-VIEW.md)。运行 `make -C linux -j2 test-fieldview` 检查查看器。用[补充自测](../tests/fieldview/compiler/README.txt)对七个重建程序、证明、分步生成的 C 和三份 ELF 对象进行复验。指定 `LEAN_CC` 指向 GCC。

第 152 阶段用[字段汇编链接七个 Linux 程序](../tools/FIELD-LINK.md)。在仓库根目录运行 `make -C linux test-field-link`。解压完整包后运行 `sh Full.sh`，再将重建结果目录和匹配的 musl 根目录传给 Smoke.sh。另有 `sh Flip.sh` 可在单字节实验包里运行。

第 151 阶段的[数据字段汇编器](../tools/FIELDS.md)使用 `make -C linux test-fields` 构建与测试。解压后运行 `sh Linux.sh`，对照两种目标格式。既有恢复脚本可以直接处理新包。

第 150 阶段的[完整对象汇编器](../tools/TABLES.md)使用 `make -C linux test-table`。解压后执行 `sh Linux.sh`，整套恢复使用 `sh linux/Restore-Tables.sh PACKAGE OUTPUT`。Windows 和 Linux 目标都可在本宿主回装。

第 149 阶段的[符号表汇编与自测](SYMBOL.md)使用 `make -C linux test-symbol`。完整样例包在可执行目录里运行 `sh Linux.sh`，检查两代 lean-symbol、24 份对象和两个实际调用结果。

第 148 阶段增加[链接库组装与自测](../windows/LIBRARY.md)。运行 `make -C linux test-library` 生成 lean-library。独立包内以 `sh Linux.sh` 组装三个本机工具和 32 份 Windows AMD64 链接输入。

第 147 阶段增加[含重定位记录的建库与压缩节检查](../tools/REPACK.md)。使用 `make -C linux -j2 test-repack test-reloc-z`。小包运行 `sh Linux.sh`。完整包运行 `sh Full.sh` 链接七个 Linux 程序。提供匹配的 musl 根目录后，运行 [Smoke.sh](../tests/repack/Smoke.sh) 检查新程序和证明。

第 146 阶段增加[重定位表的汇编导出和回装](RELOC.md)。在仓库根目录运行 `make -C linux test-reloc`，生成 build/lean4/lean-reloc。独立包内运行 `sh Linux.sh`，重建工具与模块，核对两套调用方并执行 Linux 的求和位、进位程序。

第 145 阶段增加[按名称提取函数](SLICE.md)，运行 `make -C linux test-slice` 构建并测试。离线包运行 `sh Linux.sh` 验证 18 个原始目标和五个 Linux 程序。可用 `sh From-C.sh` 另行检查 GNU GCC 与 as 生成的两种输出。

第 144 阶段增加[固定布局的动态程序链接器](PIE.md)。运行 `make -C linux -j2 test-pie` 做基础检查，追加 `PIE_KIT=/path/to/LeanAsm-PIE` 验证真实样本。完整包中运行 `sh Full.sh` 可以重建全部 7 个程序。运行它们还需要 x86-64 musl 及相符的动态库。

第 142 阶段增加[从源码和静态库双向重建](../tools/FIXED.md)。执行 `make -C linux -j2 test-fixed` 可生成 build/lean4/lean-fixed。双平台小包中运行 `sh Linux.sh` 测试 28 份真实汇编，完整 Linux 模块库运行 `sh Full.sh`。重建的 Native 和 Support 可交给[完整链接步骤](../tools/ASSEMBLY.md#linux-x86-64)。

第 141 阶段增加[手写 ELF 链接器和两轮重建](ELF-LINK.md)。用 `make -C linux -j2 test-elf-link ELF_OUT=/tmp/lean-elf-kit` 从源码核对。独立包内运行 `sh Linux.sh`。另有 Windows 的输出时，可以传入 Second 目录比较 224 个共享文件。

第 140 阶段增加[直接读取模块引用](../lean4/EDGES.md)。用 `make -C linux edges axioms scalar-images` 构建。独立包运行 `sh Test-Edges.sh`。另有完整的固定版本工具链时，运行 `sh Check-Library.sh "$LIB"` 复核七张图。

第 139 阶段新增[公理依赖和最短路径](../lean4/AXIOMS.md)。源码构建 `make -C linux axioms scalar-images`。在独立包中运行 `sh Test-Axioms.sh` 和 `./Linux/lean-axioms --path 7 Quot.sound Graphs/Init.bin`。GNU ld 可用时也会核对重链后的 ELF。

第 138 阶段的[命题外延性实验](../tests/v5/PROPEXT.md)使用 `make -C linux cache-check`。解压对应的独立包后，运行 `sh Test-Propext.sh`。Linux 会复核 ELF 指令和 COFF 完整映像。

第 136 阶段增加[可按编号运行的 Lean216](../lean4/SHELF.md)。独立包执行 `sh Test-216.sh`，然后试用 `./Linux/Lean216 --list Bool` 和 `./Linux/Lean216 100 1 0 1`。

第 135 阶段增加[外部调用与重组工具](../lean4/EXTERN.md)。执行 `make -C linux c-extern`，独立包内运行 `sh Test-Extern.sh`。用 `./Linux/RootProbe` 查询当前目录中的 Mathlib。

第 134 阶段增加[正负号比较和 JSX 字符判断](../lean4/CLOSED.md)。用 `make -C linux c-closed` 构建。独立包内运行 `sh Test-Closed.sh`，可直接执行 `./Linux/SignCmp 1 0` 和 `./Linux/JsxChar 60`。

第 133 阶段增加[函数对照页](../tools/FUNCTIONS.md)。在本机用现代浏览器打开解压后的 `Index.html`，可以搜索公开符号，在 Windows 与 Linux 两栏查看目标字节、编译器汇编和从 .o 恢复的汇编。小样版包含 624 对标签。

第 132 阶段增加 [lean-span](../lean4/SPAN.md)。用 `make -C linux span` 构建。独立包内运行 `sh Test-Span.sh`，用 `./Linux/lean-span --find xor3 Windows/Basic.o` 查询 Windows 目标文件。

第 131 阶段增加 [Mathlib 字符检查器](../lean4/CHARS.md)。用 `make -C linux c-chars` 构建专用编译器。在独立包内执行 `./Linux/mathchars --file Example.lean`，并以 `sh Test-Chars.sh` 复验汇编、目标文件、链接和全部 Unicode 标量。

第 130 阶段新增[尾零计数](../lean4/CTZ.md)。用 `make -C linux c-ctz` 构建。独立包内执行 `sh Test-Ctz.sh`，核对两个程序、576 项 Lean 结果和 16 个边界示例。

第 129 阶段新增[小自然数辅助函数](../lean4/TAGS.md)。用 `make -C linux c-tags` 构建，或在独立发布包运行 `sh Test-Cast.sh`，核对两个模式的全部四个比较结果。

第 127 阶段增加[符号变化计数](../lean4/SIGNS.md)。在包内运行 `sh Test-Signs.sh` 或 `./Linux/signs --trace +0-++-`。从源码复验用 `make -C linux test-signs` 并设置 `PAIRS_DIR` 和 `SIGNS_OUT`。

第 126 阶段增加[跨文件编译](../lean4/PAIRS.md)。从源码运行 `make -C linux c-pair`，从包内执行 `sh Test-Pairs.sh` 或 `./Linux/Different 1 2`。

第 125 阶段的[结构比较](../tests/v5/CONGRUENCE.md)新增 1,081 条通过记录。可在对照实验包中执行 `sh Test-Kernel.sh`。

第 124 阶段的[归约实验](../tests/v5/REDUCTIONS.md)新增 257 条通过项。运行 `make -C linux test-core-keys` 检查冲突与引用释放。在实验包内执行 `sh Test-Kernel.sh`。

第 122 阶段增加[逐位加法器](../lean4/FLOW.md)。运行 `make -C linux c-flow` 构建读取器。完整验证使用 `test-add8`。便携包内运行 `sh Test-Add8.sh`。

第 121 阶段增加[真实 Mathlib 标量函数](../lean4/SCALAR.md)的读取、汇编和静态链接。在包内运行 `sh Test-Mathlib.sh`，从源码运行 `make -C linux c-scalar scalar-images scalar-link`。独立程序 `./Linux/byte-table 65` 能直接显示六项结果。

第 120 阶段新增[直接读取生成的 C](../lean4/FROM-C.md)的汇编程序。运行 `make -C linux c-u64` 构建，在 `LeanAsm-From-C.zip` 解压目录运行 `sh Test-C.sh` 核对四个 ELF 程序。

第 117 阶段的[序关系证明实验](../tests/v5/HISTORY.md)增加 `Nat.le_trans` 和 `Nat.succ_lt_succ` 等 302 个通过项。解压 `LeanAsm-Kernel.zip` 后执行 `sh Test-Kernel.sh`，用两版手写检查器复验相同的证明分片。另可用[定理查询程序](../tests/export/LOOKUP.md)查看三版离线结果。

第 115 阶段在两端共用新的 x64 指令和 COFF 扩展重定位检查。Linux 下可用 `python3 tests/export/self_image_check.py /path/to/bin/lean-object /path/to/bin/lean-assemble` 复验。也可以用同一批[Windows 工具的汇编](../windows/SELF-REBUILD.md)测试跨平台重组，Linux 端只读取和写入 COFF 文件。

第 114 阶段的[定理对照实验](../tests/v5/ASSOCIATIVE.md)可单独运行。解压 `LeanAsm-Kernel.zip` 后在包内执行 `sh Test-Kernel.sh`，用两个 ELF64 程序检查同一组分片并核对 Windows 生成的报告。

第 113 阶段为独立的 [lean-module](../tests/export/LOOKUP.md) 增加定理和模块查询。在 `LeanAsm-Theorems` 中运行 `./lean-module --theorem Theorems.tsv Eq.symm` 查看记录，运行 `sh Test-Lookup.sh` 自测。提取汇编需要另备对应平台的模块 ZIP。

第 111 阶段为 UInt64 条件增加 `∧`、`∨`、`¬` 和括号。用[区间示例](../examples/Window.lean)观察跨过零时的短路跳转。解压[离线实验包](../tests/uint64/window/README.txt)后运行 `sh Test-Window.sh`，核对 ELF64 目标文件、汇编和独立程序。脚本会在临时目录生成新文件，并测试 32 组输入。

第 110 阶段的[汇编检查器](../tests/v5/SCOPED.md)会核对局部变量的依赖环境。解压[第 110 阶段的离线样例](../tests/v5/EXAMPLES.md)后运行 `sh Test-Examples.sh`。预期 103 条通过、22 条暂不支持、0 条拒绝。可以比较 `Scoped.four` 与 `Scoped.farDeep` 的结果。

第 108 阶段的[汇编检查器](../tests/v5/INFERRED.md)能复用封闭表达式的推导结果，按名称查询也使用导入图索引。可以先试 `Shared.depth10`，再核对全部 114 个样例。第 108 阶段包预期 94 条通过，20 条暂不支持，0 条拒绝。

第 108 阶段的离线证明样例含 7 个模块。在解压目录执行 `sh Test-Examples.sh`，脚本将逐条核对报告。两个平台使用相同的 Lean 模块和参考值。

第 106 阶段的 [lean-v5-check](../tests/v5/SHARED.md) 在同一次父声明检查中复用已核验的结果。两个平台可以读取同一个 `Shared.olean` 样例和配套的导入分片，预期 12 条通过、1 条超出内核预算。

运行 `sh linux/build-module.sh` 可以单独生成静态命令 `build/linux-module/lean-module`。它从配套的 ZIP 直接取出选定模块，两个目标平台的文件都可读取。运行 `./lean-module --verify-all Example.zip` 可先核对示例。[命令和安装说明](../tests/export/EXTRACT.md)

本目录维护 Linux 的[构建规则](build.mk)、[ELF64 目标文件写入器](uint64-format.inc)、[打包脚本](package.sh)和[离线自测](check.sh)。Linux 与 [Windows](../windows/README.md) 共享 [Lean 前端](../lean/frontend/)、[Lean 内核和运行时](../lean4/)、[Elan](../elan/) 及 [Mathlib 缓存读取器](../mathlib4/)。通用汇编只维护一份。Windows 的 COFF 和 Linux 的 ELF64 由各自平台写出。

第 96 阶段的 `lean-v5-check` 可以把根模块和导入的原始分片写成[一个二进制流](../tests/v5/PACKED_LIBRARY.md)。`--pack-library --lean-path` 负责写出，`--packed-library` 从标准输入复验，不访问 `LEAN_PATH`。包内 `check.sh` 会比较两种读取方式的结果，并检查无效输入会被拒绝。

第 95 阶段支持[小自然数、带数据参数的结构和零字段消去](../tests/v5/SMALL_NAT.md)。打包时设置 `NAT_FIXTURES`，便携包的 `check.sh` 会离线复验 12 条证明，并确认数值 65 在当前范围之外。

第 94 阶段的 `bin/lean-v5-check` 支持[定理诊断](../tests/v5/DIAGNOSTICS.md)。带 v5 证明样本的包可用 `bin/lean-v5-check --explain examples/v5/RelationForward.olean chained` 查看未解析的引用。再用 `LEAN_PATH=examples/v5 bin/lean-v5-check --explain examples/v5/RelationForward.olean chained --lean-path` 复验加载导入后的结果。

需要在 Linux 上导入完整 Mathlib 或使用上游编译器时，请看[上游 Lean 4.39 离线包](FULL.md)。该包已在 Alpine 3.22 x86-64 下通过[离线自测](../tests/export/LINUX-REBUILT.json)。下文是手写汇编工具的构建和自测。

用 `--listing` 查看节内偏移、文件偏移、原始字节和重定位。修改时请使用普通恢复模式写出的 `.s` 文件。可在 [Windows 和 Linux 模块目录说明](../tests/export/MODULES.md)里查看如何重建同一模块，并将两种目标文件分开核对。

在 Linux 便携包里，`bin/lean-object` 用手写汇编从本项目的 LLVM ELF64 模块还原 Intel 汇编。它是静态可执行文件，无动态加载器依赖。[批量恢复](recover_modules.py)使用 Python 调度独立进程。包内 `bin/lean-assemble` 可直接把这些规范文本写回 ELF64。需要第三方工具复验时，可按[验证说明](../tools/RECOVERY.md#linux-便携版还原)使用开发机上的 LLVM。

## 从仓库根目录构建

需要 GNU Make 和 GNU Binutils。离线测试另用系统 shell、Python 3、awk、tar 等常规命令。GNU tar 与 gzip 用于打包。原有根目录下的 `make`、`make test` 仍有效。

```sh
make -C linux -j4
make -C linux -j4 test
make -C linux package
```

发布包位于 `build/LeanAsm-Linux-x64.tar.gz`，包含静态命令、独立运行时库、示例、校验清单和自测。自测会创建临时目录，隔离 Elan 配置。复制到其他 Linux x86-64 电脑时保留目录结构和相对符号链接。

```sh
tar -xzf build/LeanAsm-Linux-x64.tar.gz
sh LeanAsm-Linux-x64/check.sh
```

包内 `bin/lean-runtime-check` 独立验证闭包、引用计数、惰性值和 [UTF-8 字符串](../lean4/string-core.md)。使用 `bin/lean-runtime-check strings` 仅测试字符串。`make -C linux test-strings` 另检查两个错误入口。运行 `make -C linux test-closure` 还会检查五个错误入口。与官方 Lean 的对照步骤见[闭包调用](../lean4/closure.md)。

## 用 LLVM 交叉构建三个 Linux 工具

已有 Clang 和 LLD 时，可从 Windows 或 Linux 构建独立的 `lean-object`、`lean-assemble` 和 `lean-pack`。三者直接使用 Linux x86-64 系统调用，无需 C 运行库。此命令只构建这三个 ELF64 程序。完整便携包仍用上面的 GNU Make 入口。

```sh
python3 -B linux/llvm_tools.py --out ../LinuxTools
```

在 Windows 上可改用 `python`，并用 `--clang` 和 `--lld` 指定 `clang.exe` 和 `ld.lld.exe` 的位置。构建后把三个程序和 `SHA256SUMS.txt` 放在 Linux x86-64 上同一个目录中。确认文件来自自己的构建，回到同版本源码根目录运行

```sh
(cd ../LinuxTools && sha256sum -c SHA256SUMS.txt)
chmod +x ../LinuxTools/lean-object ../LinuxTools/lean-assemble ../LinuxTools/lean-pack
python3 -B linux/llvm_tools.py --check ../LinuxTools
```

[验证脚本](llvm_tools.py)检查 ELF 入口、可执行段、静态链接和摘要，再实际运行三个帮助入口及四组测试。测试覆盖还原、重组、固定布局和静态库。仅检查二进制格式无法发现所有运行时错误。例如 Intel 语法里的标签差值用作立即数时，显式的 `OFFSET` 可以避免汇编器把长度解释成内存地址。

## 从目标文件还原 Intel 汇编

在已解压的便携包里运行下面的命令。输出名必须未被占用。把文件名换成 `-` 会写入标准输出。

```sh
bin/lean-object --listing examples/Demo.o listing.txt
bin/lean-object examples/Demo.o restored.s
cmp restored.s examples/Demo.s
bin/lean-object examples/Demo.o -
```

只处理可信的本项目 LLVM x86-64 ELF 模块。工具读取符号、RELA、常量池和 `.llvm_addrsig`，恢复本地跳转、GOT 与 PLT 引用。输入上限 128 MiB，输出上限 512 MiB。它不会执行输入，可将生成的汇编交给下文的写回器验证。`Mix.o` 由小型 UInt64 编译器直接写出，沿用 `--disassemble-u64-o`。

`make -C linux test-linux-object` 在临时目录测试中文路径、标准输出、拒绝覆盖以及 40 份异常输入。[固定构建的验收数据](../tests/export/PORTABLE-LINUX.json)还记录了全库重建后的 7 个程序。

## 从 Intel 汇编写回 ELF64

```sh
bin/lean-assemble examples/Demo.s rebuilt.o
cmp rebuilt.o examples/Demo.o
bin/lean-assemble --check examples/Demo.s examples/Demo.o
```

写入时请使用新文件名。`--check` 在内存中组装，比较整个目标文件，不会执行它。只支持 `lean-object` 的规范文本。`make -C linux test-linux-assembler` 检查 40 份异常输入、符号跳转、改动后的指令和中文路径。参见[复验方法](../tools/RECOVERY.md#linux-便携汇编器)和[全库数据](../tests/export/ASSEMBLED-LINUX.json)。

## 保留运行时目标文件布局

```sh
bin/lean-object --image examples/Demo.o image.s
bin/lean-assemble --check image.s examples/Demo.o
bin/lean-assemble image.s image.o
cmp image.o examples/Demo.o
```

[定长文本](../tools/RECOVERY.md#整份运行时目标文件的回编)支持本项目导出的 x64 ELF 与 COFF，重建时保留原有容器格式。可以等长修改机器指令。Linux 测试包括两个平台的示例、移走原文件后回编、单字节修改和错误输入。

`sh check.sh` 还会把 `examples/Vector.obj` 导出成汇编，与 `examples/Vector.s` 比对后回编。这份 Windows COFF 示例只读写字节，不执行其中的向量或 x87 指令。见[链接依赖的指令与数据范围](../tools/RECOVERY.md#windows-链接依赖的指令和数据)。

## 从还原的汇编目录建库

在便携包根目录试运行 `bin/lean-pack --check examples/Library`，再用 `bin/lean-pack examples/Library NewLibrary` 生成带索引的 `NewLibrary/libLeanAsm.a`。使用新目录名。这个静态程序不用外部汇编器和归档工具。`make -C linux test-linux-pack` 在源码树中测试。全库构建需另行解压该平台的 `PortableRecovery`，见[建库说明](../tools/PACK.md)与[全库结果](../tests/export/PACKED-LINUX.json)。

先运行 `bin/lean-pack --archive examples/Images new-images` 和 `cmp examples/ImageExpected.a new-images/libImages.a` 试验定长文本建库。然后用 `bin/lean-pack --images ../Linux-Runtime-Images Support` 从单独的运行时汇编包生成三份静态库、五个独立目标文件及配套元数据。见[完整步骤](../tools/PACK.md#从运行时汇编直接建库)。

用 `bin/lean-pack --check-elan examples/Elan` 检查归档样例。`--elan` 还能在 Linux 直接生成 [Windows Elan 的全部链接输入](../tools/PACK.md#重建-windows-elan-的链接输入)，生成的对象仍是 Windows COFF 格式。也可用同一个命令处理[连同 MinGW 的 785 份源码](../windows/ELAN-ASSEMBLY.md#一键重建与独立链接)。两个宿主系统已逐个核对 178 个链接输入。

## 从 Lean 标准库和 Mathlib 取出的函数

`make -C linux test-exported` 单独组装[十二个函数](lean-math.s)和[测试程序](../tests/export/leaf.s)，静态链接后核对 133,136 个结果。发布包可直接运行 `bin/lean-math-check`。`examples/LeanMath.s` 和 `examples/LeanMathTest.s` 分别为函数与调用者。需要完整模块的汇编时，按[批量工具说明](../tools/README.md)指定 `--platform linux`。

## 可选的跨模块缓存自测

`make -C linux package V5_FIXTURES=/path/to/parts` 可把[Lean 4.39 样例](../tests/v5/README.md)的 `PartExample.lean`、`PartExample.olean`、`PartExample.olean.server`、`PartExample.olean.private` 放入包中。`bin/mathlib-v5 --roots examples/PartExample.olean AssemblyV5.flipEquality` 显示类型和证明在文件中的位置。`check.sh` 分别核对公开和完整视图，并用 `--expr` 比较不同表达式节点的计数和对 `sorryAx` 的直接引用。

`V5_PROOFS` 指向[新版证明自测](../tests/v5/proofs.md)的生成目录。`make -C linux package V5_PROOFS=/path/to/proofs` 会带上三个模块的全部分片。运行 `LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/RelationForward.olean chained --lean-path` 可检查一个跨模块证明。

用官方 Lean 4.19.0 的副本生成[样例](../tests/core-check/native.py)。可在另一台电脑上生成并复制整个样例目录。打包时可选传入 `CACHE_FIXTURES`，将其中的五个自测模块和 Lean 源文件装入发布包。另可传入 `RELATION_FIXTURES`，加入两个[自反关系样例](../tests/core-check/relations.py)。包内自测离线运行。

`BRANCH_FIXTURES` 可指向[双分支测试](../tests/core-check/cache.md#两个构造器的分支)生成的目录，内含 `v2` 和 `v5` 两个子目录。运行 `make -C linux package BRANCH_FIXTURES="$PWD/build/branches"` 可将这两组样例和离线检查一起打包。

`WITNESS_FIXTURES` 使用同样的目录结构。用 [branches.py --witness](../tests/core-check/cache.md#见证与依赖字段) 生成两种版本，再传入 `WITNESS_FIXTURES="$PWD/build/witness"`。两组参数可以一起使用，也可以单独使用。解压后用 `sh check.sh` 检查两个版本的构造、依赖消去、跨模块调用及拒绝额外字段。

[可判定命题](../tests/core-check/cache.md#可判定命题)的样例用 `branches.py --decision` 生成。将 `v2` 和 `v5` 放在同一父目录中，再传入 `DECISION_FIXTURES="$PWD/build/decision"`。包内 `sh check.sh` 会检查正反两个分支、依赖字段、跨模块引用和拒绝公理的情况。

用 `branches.py --nullary` 准备两种格式的[空类型与单元素类型样例](../tests/core-check/cache.md#空类型与单元素类型)。传入 `NULLARY_FIXTURES="$PWD/build/nullary"` 打包后，可运行 `sh check.sh` 检查不同宇宙的实例、依赖消去和跨模块证明。

用 `branches.py --singleton` 生成[单个全称证明字段的测试](../tests/core-check/cache.md#单个全称证明字段)。传入 `SINGLETON_FIXTURES="$PWD/build/singleton"` 可在包内测试构造、跨模块投影、依赖消去及无效的外部关系。

用 `branches.py --product` 生成[乘积与提升类型的测试](../tests/core-check/cache.md#乘积与提升类型)。传入 `PRODUCT_FIXTURES="$PWD/build/product"` 可在包内检查多态投影、结构体等式和参数顺序错置。

[依赖对与子类型](../tests/core-check/cache.md#依赖对与子类型)用 `branches.py --dependent` 生成。打包时传入 `DEPENDENT_FIXTURES="$PWD/build/dependent"` 可随包测试依赖投影、子类型证明及错误的字段类型。

[零与后继](../tests/core-check/cache.md#零与后继)使用 `branches.py --peano`。打包时传入 `PEANO_FIXTURES="$PWD/build/peano"`，解压后可执行 `bin/lean-v5-check examples/v5/PeanoTests.olean PeanoTests.twice` 检查连续两次递归归约。

[可选值、链表与和类型](../tests/core-check/cache.md#可选值、链表与和类型)使用 `branches.py --variant`。打包时传入 `VARIANT_FIXTURES="$PWD/build/variant"`。解压后可用 `bin/lean-v5-check examples/v5/VariantTests.olean VariantTests.mapped` 验证链表的右折叠。

[单字段运算与谓词](../tests/core-check/cache.md#单字段运算与谓词)使用 `branches.py --operation`。按说明生成 `build/operation/v2` 和 `build/operation/v5` 后，打包时传入 `OPERATION_FIXTURES="$PWD/build/operation"`。解压后执行 `bin/lean-v5-check examples/v5/OperationTests.olean OperationTests.wrapNeutral` 验证容器字段的消去。

[双参数单字段结构](../tests/core-check/cache.md#双参数单字段结构)使用 `branches.py --dual`。生成两个版本的样例后，打包时传入 `DUAL_FIXTURES="$PWD/build/dual"`。解压后执行 `LEAN_PATH=examples/v5 bin/lean-v5-check examples/v5/DualForward.olean foreignRec --lean-path` 可复验跨模块的成员关系。

[三分支枚举与同类型字段](../tests/core-check/cache.md#三分支枚举与同类型字段)使用 `branches.py --alternatives`。打包时传入 `ALTERNATIVE_FIXTURES="$PWD/build/alternatives"`。解压后执行 `bin/lean-v5-check examples/v5/AlternativeTests.olean AlternativeTests.useBoth` 可复验两类分支的嵌套消去。

[自然数索引上的证明](../tests/core-check/cache.md#自然数索引上的证明)使用 `branches.py --order`。打包时传入 `ORDER_FIXTURES="$PWD/build/order"`。解压后执行 `bin/lean-cache-check examples/OrderTests.olean OrderTests.trans` 检查传递性。换成 `OrderTests.aliasCtor` 时应拒绝。

```sh
python3 tests/core-check/native.py build/lean4/lean-cache-check --lean /path/to/lean --save build/cache-samples
python3 tests/core-check/relations.py build/lean4/lean-cache-check --lean /path/to/lean --save build/relation-samples
make -C linux package CACHE_FIXTURES="$PWD/build/cache-samples" RELATION_FIXTURES="$PWD/build/relation-samples"
LEAN_PATH=build/relation-samples build/lean4/lean-cache-check build/relation-samples/RelationForward.olean chained --lean-path
LEAN_PATH=build/cache-samples build/lean4/lean-cache-check build/cache-samples/RecordForward.olean throughRecord --lean-path
```

带有 `V5_PROOFS` 的包还会在 `check.sh` 中逐行比较 `--all`、`--library` 和 `--closure` 的输出。前两种只报告选定模块，最后一种另外报告所有依赖。详见[模块清单和全库对照](../tests/v5/proofs.md#带导入的全库检查)。例子中的 `RelationForward` 有四条定理通过，依赖 `RelationTests` 另有 40 条通过，两条预期暂不支持。

## 直接从 UInt64 定义写出可链接的目标文件

第 93 阶段支持[多进制整数](../lean4/UINT64-COMPILER.md#多进制整数)。可在便携目录运行 `examples/JoinBytes 18 52`，检查两个字节拼出的十进制值 4660。也可以从源码根目录用 `build/lean4/lean --compile-u64-exe examples/JoinBytes.lean ./join-bytes` 生成程序。

```sh
build/lean4/lean examples/Proof.lean
build/lean4/lean --compile-u64 examples/Mix.lean > build/mix.s
build/lean4/lean --compile-u64-o examples/Mix.lean build/mix.o
build/lean4/lean --disassemble-u64-o build/mix.o > build/recovered.s
build/lean4/lean --link-u64-o build/mix.o build/linked
build/lean4/lean --compile-u64-exe examples/Mix.lean build/direct
cmp build/direct build/linked
build/linked 7 2
cmp build/mix.s build/recovered.s
build/lean4/lean --assemble-u64 build/recovered.s build/rebuilt.o
cmp build/mix.o build/rebuilt.o
as --64 -o build/recovered.o build/recovered.s
readelf -SWs build/mix.o
objdump -dr -Mintel build/mix.o
```

`build/linked 7 2` 输出 `22`。本项目的 `--assemble-u64` 还原与直接生成的目标文件逐字节相同的 ELF64。[编辑示例](../lean4/UINT64-COMPILER.md#把汇编写回目标文件)演示了如何修改乘数并重建程序。两条命令生成相同的[独立 ELF64](uint64-image.inc)，无动态加载器和外部运行库。[命令行](../lean4/UINT64-COMPILER.md#直接生成可执行程序)接受 0 到 6 个十进制 UInt64 参数。Linux 链接器只接受同平台的 UInt64 小编译器输出。用 `--link-u64-o - -` 可把目标文件从标准输入转换为程序的二进制流。需要直接运行时建议给出新路径，链接器会按当前 umask 设置执行位。便携包的 `sh check.sh` 会重新生成两个程序并比较文件与运行结果。

`--compile-u64-o` 在完整检查输入后用排他创建写入新文件。指定 `-` 表示标准输入或已重定向的标准输出。生成目标文件不用调用 C 编译器、汇编器或官方 Lean。`.o` 需要经链接才能调用。`--disassemble-u64-o` 能将本项目直接生成的 ELF64 还原成可重新组装的 GNU 汇编。`objdump -dr` 可用于阅读其他目标文件中的机器指令。见[格式限制](../lean4/UINT64-COMPILER.md)。

[共用编码器](../lean4/uint64-x64.inc)处理已验证的片段和跳转位移。函数在同一代码段中相对调用。Linux 版将 `lean_u64_eval` 绑定到最后一个函数，使用 System V AMD64 ABI，参数顺序是 RDI、RSI、RDX、RCX、R8、R9，返回值在 RAX 中。文件带有符号表和空的 `.note.GNU-stack`。Windows 版使用独立的 [Win64 包装函数和 COFF 布局](../windows/uint64-format.inc)。两种文件不能跨系统直接互换。

[回归测试](../tests/uint64/check.sh)用同一汇编调用器分别链接 GNU as 的目标文件和本项目直接写出的 ELF 文件，对照 42 个函数各 64 个输入的全部原始结果和固定 Lean 4.19.0 参考摘要。还测试标准输入输出、保留已有文件、拒绝无效程序和输出设备错误。

[支持语法](../lean4/UINT64-COMPILER.md) · [独立内核](../lean4/STANDALONE.md) · [缓存验证](../tests/core-check/cache.md) · [移植进度](../CONTINUE_HERE.md)
