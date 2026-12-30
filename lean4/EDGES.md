# 直接从 Lean 模块读取声明引用

在完整的官方工具链已经生成模块之后，手写 x86-64 汇编程序 [lean-edges](lean-edges.s) 只读模块文件就能重建依赖图。[lean-axioms](AXIOMS.md) 接着计算可达公理和最短路径。执行这两步时不需要 Lean、Python、libLean 或 C 编译器。重新生成模块、建立官方对照和打包仍然需要相应的开发工具。

## 便携包

完整解压 LeanAsm-Edges.zip。Windows x64 运行 Win7-Test.cmd，Linux x86-64 运行 `sh Test-Edges.sh`。两个脚本都新建 Check- 开头的目录，保留重新生成的 Init.bin 和输出表。Windows 自动重组五个 COFF 目标文件并重链两个 PE。Linux 重组四个 ELF 目标文件，有 GNU ld 时也重链两个程序。六个 Windows 程序通过了 Windows 7 x64 静态检查，仍需在目标系统运行脚本验证。网页另需现代浏览器。

解压目录中的 Index.html 可以查看预先计算的例子。查找 `funext`，它的类型只引用 Eq，证明正文还引用 Quot、Quot.liftOn、congrArg、Quot.mk 和 Quot.sound。选择“谁引用它”可以反过来追踪使用者。点击 Nat.add_zero 可对照定理记录号 609 和声明编号 4374，两种编号都从 0 开始。

在 Windows 的命令提示符中运行以下命令。请使用新输出文件名，重定向会截断同名文件。Windows PowerShell 5 处理文本管道时会改变二进制数据。

```bat
Windows\lean-edges.exe --modules Modules Init.Core
Windows\lean-edges.exe --refs Modules\Init\Prelude.olean funext
Windows\lean-edges.exe --graph Modules Init.Core > New-Init.bin
Windows\lean-axioms.exe --find funext New-Init.bin
Windows\lean-axioms.exe --path 7 Quot.sound New-Init.bin
```

Linux 对应的命令如下。

```sh
./Linux/lean-edges --modules Modules Init.Core
./Linux/lean-edges --refs Modules/Init/Prelude.olean funext
./Linux/lean-edges --graph Modules Init.Core > New-Init.bin
./Linux/lean-axioms --find funext New-Init.bin
./Linux/lean-axioms --path 7 Quot.sound New-Init.bin
```

小包只带 6 个模块的 18 份文件。另有本次完整工具链时，可运行 `Check-Library.cmd "完整的 lib\lean 路径"` 或 `sh Check-Library.sh "/完整的/lib/lean/路径"`，两边都会在新建目录中保存七张图、模块顺序、分组摘要和从 Nat.exists_infinite_primes 到 Classical.choice 的最短路径。预计输出约 360 MB。自定义模块用单独的命令生成图，先用 --find 查询当前环境的编号。

## 两端构建

从源码仓库根目录运行。Windows 的构建脚本使用 Python 和 MinGW-w64 工具。若有三个自举工具，可给两个脚本都追加 `--tools 目录`，将 GNU 目标导出为汇编映像，使用 lean-assemble、lean-object、lean-link 重组并逐字节比较。

```bat
python -B windows/build_edges.py --out out-edges
python -B windows/build_axioms.py --out out-axioms
python -B tests/edges/check.py --edges out-edges/lean-edges.exe --axioms out-axioms/lean-axioms.exe --lib "完整的 lib\lean 路径" --all
```

```sh
make -C linux edges axioms scalar-images
python3 -B tests/edges/check.py --edges build/lean4/lean-edges --axioms build/lean4/lean-axioms --lib "$LIB" --all
```

测试时也可以把 --lib 指向独立包中的 Modules 并省略 --all。用同版本 Lean 运行 [Refs.lean](../tests/edges/Refs.lean)，把标准输出保存为 Rows.tsv。给 [核对脚本](../tests/edges/check.py) 增加 `--typed Rows.tsv`，它会逐条调用 --refs 核对 4,504 个声明。增加 `--graphs 目录` 可逐字节比对 [Lean 导出](../tests/v5/AxiomEdges.lean)经 [Python 打包](../tools/axiom_graph.py)得到的七张参考图。文件名和组名用 [Expected.json](../tests/edges/Expected.json) 的键。

[打包脚本](../tools/edges_package.py)在 Windows 上使用上述两个带 Native 子目录的构建结果、Linux 的四个可执行文件和四个目标映像汇编、校验器、上游许可证和这份 Rows.tsv。输入参数可用 --help 查看。压缩包只放样本的原始模块、对照输出和网页索引，测试时现场生成图。

## 数据范围和验收

固定版本为 Lean 4.39.0-nightly-2026-12-19，构建号 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。Windows 11 x64 本机与隔离的 Linux 6.12 x86-64 客体均从同一批模块重建。Windows 逐字节比较，Linux 按整个文件的 SHA-256 与相同参考比较。每组都比较了导入顺序、二进制图与公理位集摘要。

| 导入入口 | 模块 | 声明顶点 | 定理记录 | 保存的引用 | 图字节数 |
| --- | ---: | ---: | ---: | ---: | ---: |
| `Init.Core` | 6 | 4,504 | 662 | 48,227 | 385,887 |
| `Mathlib` | 11,542 | 840,111 | 581,541 | 32,197,239 | 213,083,888 |
| `Lake.All LakeMain` | 2,886 | 248,456 | 99,878 | 5,761,794 | 43,954,249 |
| `Leanc` | 689 | 69,409 | 49,313 | 1,908,906 | 13,513,913 |
| `LeanChecker` | 942 | 114,032 | 75,916 | 3,015,078 | 22,015,437 |
| `LeanExport` | 2,707 | 236,436 | 98,108 | 5,569,590 | 42,439,212 |
| `LeanIR` | 1,253 | 129,893 | 60,936 | 3,086,550 | 22,720,245 |

六个大组的模块有重叠，合并后是 12,120 个不同模块，涉及 36,354 份文件。按组分别验证，共 51,539,157 条存储引用。样本另计，12,712 条类型引用、35,277 条定义值与证明正文引用、238 条构造函数引用。两平台另通过 72 项预期失败用例，覆盖缺失文件、错误模块名、相互导入、未解析引用、截断、错误布局、表达式环和构造函数表异常。原有 mathlib-v5 的两个平台目标文件与改动前分别相同。

## 读取规则和边界

- [模块导入](edges-imports.inc)按每个模块的导入数组顺序作深度优先后序遍历。--modules 只需公共部分，--graph 另读需要的 .olean.server、.olean.private，--refs 只读取一个模块。路径从给定目录查找，支持 ASCII 字母、下划线和后续数字组成的点分名称。不要混合多个版本或不同构建。
- [表达式遍历](../mathlib4/v5_expr.inc)处理常量、投影类型名及其子表达式。类型和正文各自去重。定义、定理和不透明定义包括正文，归纳类型还列出构造函数，商原语依官方公理收集规则不展开。[直接引用](edges-direct.inc)保存内部可逆键。--refs 使用这个键查询，数字分量加 #，空字符串分量写为 %_，字符串内的点、井号和百分号分别写为 %2E、%23、%25。
- [声明合并](edges-collect.inc)先按首次出现顺序分配声明编号，再解析前向引用。对本次固定数据，跨模块同名定理的命名顶点采用最后一条声明，同时每条证明单独保留。该规则只在本次基线上逐组验证。记录的直接引用与命名顶点完全相同时才共享边区间。
- [序列化](edges-write.inc)沿用第 139 阶段的 L4AX01 文件，正常通过解析后才向标准输出写入。输出标签沿用历史可读形式，任意新输入的标签未必可逆。来源识别应结合模块、组名与记录编号。
- 一个闭包最多 16,384 个模块、1,048,576 个导入项、1,048,576 个常量名、128 个公理、2,097,152 行、67,108,864 条引用。临时引用同样有上限，标签区最多 128 MiB。单个模块的映射跨度最多 256 MiB。只处理可信、读取期间静止的本地文件。程序不执行 `.olean` 中的代码。格式检查与引用遍历不能替代内核检查。
- 退出码 0 表示命令完成，--refs 查无匹配时返回 1，参数或数据错误通常返回 2。写入失败时可能留下不完整的重定向文件，只有成功退出的结果可供后续步骤使用。
