# Lean 4.39 · 公开与完整模块

`mathlib-v5` 是独立的 x86-64 [汇编命令](../../mathlib4/module_v5.s)。Windows 的程序名加 `.exe`。以下示例可在带分片样本的便携包根目录运行。

```sh
bin/mathlib-v5 examples/PartExample.olean
bin/mathlib-v5 --public examples/PartExample.olean AssemblyV5.flipEquality
bin/mathlib-v5 --roots examples/PartExample.olean AssemblyV5.flipEquality
bin/mathlib-v5 --list examples/PartExample.olean
```

第二条输出 `stored-axiom`。第三条输出 `stored-theorem`，随后列出类型和证明的根节点在各分片内的十进制字节偏移，起点为文件开头。没有定理证明字段则显示 `-`。`--roots` 不带名字时列出全部条目。完整视图直接读取最后一段的声明表，不将各段的条目累加。用库名、模块名、声明名关联两种视图，同一条声明在两张表中的次序可能不同。

## 表达式图和直接的 sorryAx 引用

```sh
bin/mathlib-v5 --expr examples/PartExample.olean AssemblyV5.flipEquality
bin/mathlib-v5 --public --expr examples/PartExample.olean AssemblyV5.flipEquality
```

`--expr` 在类别和名字之后增加四列。第一条命令输出 `16 0 18 0`，表示类型有 16 个不同的表达式对象，证明有 18 个，两者均未直接引用 `sorryAx`。第二条的公开记录是公理，输出 `16 0 - -`。只遍历声明类型和定理的证明。其他类别没有证明列的值。`--batch-expr` 接收和 `--batch-list` 相同的路径流，汇总行保持不变。

[遍历器](../../mathlib4/v5_expr.inc)为每一个根单独记录访问过的指针。进入函数应用、绑定、let、元数据和投影的表达式字段，按返回次序重算松散绑定变量的范围，根处必须为零。拒绝回边、跨越分片的无效引用、自由变量与表达式元变量。最大嵌套深度为 65,536 层，缓存区域连同对齐间隔的总跨度上限为 256 MiB。这里只检查表达式边，不解释所有层级、字面值和元数据内容。共享的子表达式只计一次，跨两个根时分别计数。

[DirectSorry.lean](DirectSorry.lean) 有一条直接使用 `sorryAx` 的定理，另一条只引用该定理。其证明标志依次为 1 和 0。这个标志与当前表达式上的 `Expr.hasSorry` 一致，不检查引用链。测试样例不计入语料。

## 支持范围

- 输入是带 [v5 版本头](../../mathlib4/v5_versions.inc)的 64 位小端缓存，标志字节须为 0。固定为 `4.39.0-nightly-2026-12-19` 的 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a` 和同一工具链中部分标准库使用的 `4.39.0-pre` 的 `fed0884904026e1ec30c1dc41ea8f0be88d9ad12`。
- `isModule` 为真时，默认依次只读映射 `X.olean`、`X.olean.server` 与 `X.olean.private`。缺少任一部分均失败。普通单文件按一段处理。加 `--public` 时始终只读第一段。
- [区域读取器](../../mathlib4/v5_regions.inc)依据文件内保存的基址换算引用，不在原址加载或执行代码。检查地址对齐、分片间距、文件边界、版本一致、模块根布局、共享导入向量和数组长度。[声明读取器](../../mathlib4/v5_records.inc)核对名字表、声明记录及类型和定理证明的表达式根。它不解释全部扩展数据，不对文件做来源认证。请使用同一构建生成且读取期间不会被改写的输入。
- `stored-*` 表示文件内的记录类别。读取到定理记录只说明找到了保存的声明。检查 Lean 4.19.0 证明子集使用单独的 [lean-cache-check](../core-check/cache.md)，它拒绝 v5 输入。 检查 4.39 的证明子集使用 [lean-v5-check](proofs.md)。
- 名称按 UTF-8 输出，用点分隔组件。数字节点写作 `#7`，空字符串组件为 `%_`。字面量点、井号、百分号写作 `%2E`、`%23`、`%25`，控制字节和 DEL 以大写十六进制 `%HH` 表示。查询使用相同拼法，区分大小写。每个名字最多 4,096 个组件，转义后最多 1 MiB。输入路径限 32 KiB 以内，另受宿主文件系统限制。
- `--batch` 从标准输入读取连续的非空 UTF-8 路径，每条以 NUL 结束。每个模块一行 TSV，字段依次为 `module`、分片数、直接导入记录数、声明总数、八类声明数。类别顺序见 [RESULTS.tsv](RESULTS.tsv)。`--batch-list` 在每个模块的汇总行之前列出声明。两者都可在前面加 `--public`。先检查退出码，再使用批量输出，后续错误可能留下先前的结果。
- 成功退出 0。有未找到的声明返回 1，缺失项打印 `missing`。参数、读取、格式或输出错误返回 2。

## 两平台测试

```sh
python -B tests/v5/check.py build/windows/bin/mathlib-v5.exe
python3 -B tests/v5/check.py build/mathlib4/mathlib-v5
```

[测试](check.py)构造共享分片、中文文件名、带转义字符的名字、跨读取缓冲区的输入以及 52 份损坏或截断的文件。损坏输入只交给汇编程序。可用 `--fixtures DIR` 加载 [PartExample.lean](PartExample.lean) 的三份缓存及 `public.tsv`、`full.tsv`。在样例目录中用指定的编译器副本运行 `lean -j1 -o PartExample.olean PartExample.lean`，再将 `PartExample.olean` 这一行送给下述对照程序，加 `--public` 和不加选项各运行一次，分别保存两份 UTF-8 输出。Windows 完整打包可直接传 `--nightly`，Linux 打包可传 `V5_FIXTURES`。

## 全量复验

[ReadParts.lean](ReadParts.lean) 调用官方 `Lean.readModuleDataParts`。它只接收可信的本地构建结果。以下为 Windows PowerShell 示例，在仓库根目录启动，输入路径应指向已独立复制的工具链与已构建的 Mathlib。所有编译和写入均在新工作目录。对照使用与副本匹配的 MinGW 版 Clang 和 LLD。

```powershell
$tc = (Resolve-Path ../dev/tc).Path
$ml = (Resolve-Path ../dev/ml).Path
$clang = (Resolve-Path ../dev/clang64/bin/clang.exe).Path
$env:LEAN_SYSROOT = $tc
$env:LEAN_PATH = "$tc/lib/lean"
$env:PATH = "$tc/bin;" + (Split-Path $clang) + ";" + $env:PATH
New-Item -ItemType Directory -Path build/parts | Out-Null
Copy-Item tests/v5/ReadParts.lean,tests/v5/PartExample.lean build/parts/
Push-Location build/parts
try {
    & "$tc/bin/lean.exe" -j1 -o PartExample.olean PartExample.lean
    & "$tc/bin/lean.exe" -j1 -c ReadParts.c ReadParts.lean
    $libs = (Get-ChildItem "$tc/lib/lean/lib*shared*.dll.a").FullName
    & $clang -O1 -I "$tc/include" -fuse-ld=lld ReadParts.c @libs -o ReadParts.exe
} finally {
    Pop-Location
}
python -B tests/v5/check.py build/windows/bin/mathlib-v5.exe
python -B tests/v5/corpus.py --reader build/windows/bin/mathlib-v5.exe --oracle build/parts/ReadParts.exe --toolchain $tc --mathlib $ml --out build/parts/index
python -B tests/v5/browse.py build/parts/index
```

[corpus.py](corpus.py) 需要 Python 3.10 及以上版本。按库名和文件相对路径排序，以至多 192 个模块为一组，逐字节比对 UTF-8 名称、记录类别、次序和汇总行。仅将官方 Windows 文本流中的 CRLF 规范为 LF。每个库、每种视图的 SHA-256 覆盖重复拼接的模块名、一个零字节和该模块的完整输出。摘要并非上游二进制文件摘要。请使用新的输出目录。完成后打开 `index.html` 可离线查找声明。`MODULES.tsv` 和 `DECLARATIONS.tsv` 可直接交给文本工具。

| 范围 | 模块数 | 公开声明 | 完整声明 | 完整视图中的定理 |
| --- | ---: | ---: | ---: | ---: |
| Mathlib | 8,803 | 504,464 | 612,500 | 478,189 |
| 七个依赖包 | 427 | 15,028 | 21,926 | 7,735 |
| Lean 工具链 | 2,890 | 172,541 | 250,339 | 99,880 |
| 合计 | 12,120 | 692,033 | 884,765 | 585,804 |

全量对照在 Windows x64 完成，其中 12,117 个模块具有三个分片。七个依赖包的范围按已生成 C 的模块确定。Linux x86-64 在离线虚拟机中运行构造测试、三分片真实样例和包内复验。

在上面的 `corpus.py` 命令中加 `--expressions`，另选新输出目录，可逐条核对官方 `Expr.numObjs`、`Expr.hasSorry` 和闭合性，并生成 `EXPRESSIONS.tsv` 和 [EXPR_RESULTS.tsv](EXPR_RESULTS.tsv)。后者的摘要按模块名排序，每个模块拼接 UTF-8 模块名、零字节和该模块输出的 32 字节 SHA-256 值，再对整个序列计算 SHA-256。

完整视图的 884,765 个类型合计 88,579,348 个节点，585,804 条定理证明合计 197,784,967 个节点。公开视图对应 73,563,798 和 1,559,884 个节点。在两种视图中，上述类型和证明均未检测到直接的 `sorryAx` 引用。这里没有对所有证明执行内核检查。Linux 另行对照了 `Init.Prelude`、`Init.Core`、`Mathlib.Data.Set.Defs` 和两个样例的两种视图。
