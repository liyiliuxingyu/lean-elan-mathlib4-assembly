# 用汇编追踪 Lean 定理依赖的公理

`lean-axioms` 从直接引用计算所有可达公理、最短引用路径和可复查的图中编号。Windows 与 Linux 共用[汇编入口](lean-axioms.s)、[图遍历](axioms-graph.inc)、[查询](axioms-query.inc)和[批量路径](axioms-routes.inc)。[宿主接口](axioms-io.inc)在编译时选择。程序本身以普通用户权限运行，不需要安装 Lean 或 Python。

## 先看一条定理

在 LeanAsm-Axioms 的解压目录中打开 Index.html，或在 Windows 命令提示符执行

```console
Windows\lean-axioms.exe --find Nat.exists_infinite_primes Graphs\Mathlib.bin
Windows\lean-axioms.exe --path 213440 Classical.choice Graphs\Mathlib.bin
Windows\lean-axioms.exe --show 965 Graphs\Mathlib.bin
```

在 Linux 上使用

```sh
./Linux/lean-axioms --path 213440 Classical.choice Graphs/Mathlib.bin
./Linux/lean-axioms --table Graphs/Init.bin
./Linux/lean-axioms --path 7 Quot.sound Graphs/Init.bin
```

第一条路径从 `Nat.exists_infinite_primes` 出发，经过 `Nat.minFac_prime` 等声明，用七次直接引用到达 `Classical.choice`。记录 965 是 `Nat.add_comm`，其公理列为空。小样本第 7 条是 `funext`，可以追到 `Quot.sound`。编号从 0 开始，只在当前图中有效。网页离线读取汇编程序的输出，命令行每次都会重新计算。

- `--show ID FILE` 输出单条定理记录。`--find TEXT FILE` 区分大小写，搜索模块名或定理名。`--table FILE` 输出整张表。公理按图中公理顶点的先后顺序列出。
- `--path ID AXIOM FILE` 逐步列出一条最短路径。第一步 s 代表当前模块中的实际定理记录。a、t、d、o、c、i、r、q 分别表示公理、定理、定义、不透明声明、构造子、归纳类型、递归器和商类型。
- `--masks FILE` 按图中编号输出小端 128 位集合。`--digest FILE` 输出这段二进制流的 SHA-256。`--routes AXIOM FILE` 对每个顶点和定理记录输出一个小端 UInt32，指向通往指定公理的第一跳。终点指向自身，无法到达时输出 0xffffffff。两种二进制输出请重定向到新文件。
- 退出码 0 表示成功，1 表示没有匹配或没有路径，2 表示用法错误，3 表示文件或输出错误，4 表示图格式异常，5 表示资源限制。使用可信的普通文件。自测在新目录中写结果，保留原始文件。

## 合并六个导入环境

固定版本为 Lean 4.39.0-nightly-2026-12-19，提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。[导出器](../tests/v5/AxiomEdges.lean)在载入私有数据后，读取每个声明类型、定义值、证明或构造子列表里的直接引用。标签 q 与 Lean 的收集器一致，不继续展开。每个公理自身占一位，公理类型的依赖也会计入。参考列由 Lean 的 CollectAxioms 生成。实际定理行按该模块中的类型和证明取直接引用，再合并这些引用的官方结果。未解析数必须为零。[转换器](../tools/axiom_graph.py)只打包标签、名称和直接边。测试会改动参考列并核对图文件逐字节不变。

| 导入组 | 名称顶点 | 定理记录 | 保存的引用数 | 公理顶点 |
| --- | ---: | ---: | ---: | ---: |
| Mathlib | 840,111 | 581,541 | 32,197,239 | 16 |
| Lake.All 与 LakeMain | 248,456 | 99,878 | 5,761,794 | 97 |
| Leanc | 69,409 | 49,313 | 1,908,906 | 16 |
| LeanChecker | 114,032 | 75,916 | 3,015,078 | 16 |
| LeanExport | 236,436 | 98,108 | 5,569,590 | 16 |
| LeanIR | 129,893 | 60,936 | 3,086,550 | 16 |
| 含重叠的合计 | 1,638,337 | 965,692 | 51,539,157 | 各组独立编号 |

每组分别逐项对照。按[官方重放](../windows/COMPLETE.md)清单中模块的首次覆盖组，合并出 12,120 个模块、585,804 条定理记录。其余 379,888 条为重复覆盖。84 个公理实际可达，合计 1,360,011 个定理与公理的配对。按清单选择的导入组中没有定理可达 `sorryAx`。图中的公理顶点包括辅助声明，不能直接与重放时接受的安全公理数量相加。

| 清单选中的记录 | 条数 |
| --- | ---: |
| 无可达公理 | 64,864 |
| 只用 propext | 63,346 |
| 可达 Classical.choice | 394,630 |
| 可达 Quot.sound | 453,943 |
| 可达 propext | 510,954 |
| 至少一个 Lake 公理 | 333 |

上表的可达项可以重叠。计算依赖不会验证证明类型。[第 138 阶段](../tests/v5/PROPEXT.md)的严格检查通过 15,077 条，显式允许 propext 后另有 12,591 条带条件通过。对应的依赖集合分别为空和仅含 propext。另有 49,787 条无可达公理的记录仍未得到该汇编检查器支持。

### 为什么要保留导入组和每份证明

Mathlib 组中有 3 条记录的依赖集合与按定理名找到的声明不同，均名为 `List.zipWith.eq_def`。它们分别来自 Init.Data.List.Basic、Init.Data.List.Monadic 和 Init.Data.List.Zip。另有 Mathlib.Data.List.Forall2 下的同名声明。合并时按模块和定理名区分并保留每份证明。

重复覆盖中有 155 条定理出现 762 次跨环境差异，已保留在 Contexts.tsv 中。例如 `Init.Data.List.Basic` 的 `List.zipWith.eq_2` 在 Mathlib 组为 1438，在 Lake 组为 1730。前者可以经过 `List.zipWith.eq_def` 到达 Classical.choice，后者的公理列为空。两组结果分别与各自的 Lean 参考值一致。查询依赖时应记录所用的导入环境。

```sh
./Linux/lean-axioms --path 1438 Classical.choice Graphs/Mathlib.bin
./Linux/lean-axioms --show 1730 Graphs/Lake.bin
```

## 输入格式与算法

文件头是 8 字节 `L4AX01\r\n`，后接四个小端 UInt32，分别为名称顶点数、附加定理记录数、引用数和标签区字节数。再依次是 16 字节定长记录、UInt32 直接引用数组和 UTF-8 标签区。每条记录的四个 UInt32 分别指定半开引用区间的起点和终点、标签字节偏移、声明标签或定理所对应的名称顶点号。名称顶点保存声明名，附加定理记录保存模块名。标签以 NUL 结束。附加记录可以重复使用对应顶点的完整引用区间，也可以另存自己的直接边。所有引用只能指向名称顶点。

程序在计算前检查整体大小、标签编码、区间连续性和每个引用。上限为 2,097,152 条记录、67,108,864 个引用、128 MiB 标签、每个名称 4,095 字节和每张图 128 个公理。使用显式栈执行 Tarjan 强连通分量遍历，完成分量时将已累积的集合赋给全部成员。单次查询用正向广度优先搜索。批量路径从公理沿反向边计算距离，再按原引用顺序选择第一条最短路径。独立检查会跟随每个下一跳，检查终点、可达域、长度和同长选择。

## 从源码复验

Windows 下用 Python 3.10 以上版本和 MinGW-w64 GNU as、ld。在仓库根目录的 PowerShell 中执行

```powershell
$w = (New-Item -ItemType Directory -Path .\out139).FullName
python -B windows/build.py --with-linker --out "$w/build" --jobs 2
$tools = "$w/build/bin"
python -B windows/build_axioms.py --out "$w/Win" --tools $tools
$exe = "$w/Win/lean-axioms.exe"
python -X utf8 -B tests/axioms/check.py $exe --scratch $w --rounds 64 --depth 200000
```

Linux 运行

```sh
make -C linux axioms scalar-images
python3 -B tests/axioms/check.py build/lean4/lean-axioms --scratch /tmp --rounds 64 --depth 200000
```

[两端测试](../tests/axioms/check.py)涵盖 64 批固定种子的随机图、20 万个节点的环、全部 128 位、同名定理、等长路径、UTF-8 和异常图。各端 465 次成功命令、66 次预期非零退出，包含 50 份异常或超限图。另在离线 Linux 客机和 Windows 11 主机上核对了七份图的位集、文本表、三条单独路径和 102 份批量路径。独立包中的 [Windows 自测](../windows/Axioms-Test.cmd) 和 [Linux 自测](../linux/Axioms-Test.sh) 重新组装两份目标文件。Windows 使用包内链接器，Linux 安装 GNU ld 时重链。Windows 7 x64 仅做 5 个 PE 的静态检查并提供自测。

### 生成完整数据

沿用[上阶段全量复验](../tests/v5/PROPEXT.md)的 Full 目录（变量 `$full`）、`$sdk` 和 `$lib`。将 `$coverage` 指向官方重放生成的 COVERAGE.tsv，使用新的输出目录。先单独生成小样本再打包各组。所有原始输入来自同一快照。

```powershell
$root = (Get-Location).Path
$env:LEAN_SYSROOT = $sdk
$env:LEAN_PATH = $lib
$env:LEAN_NUM_THREADS = '1'
New-Item -ItemType Directory -Path "$w/Init", "$w/Graphs"
Push-Location "$w/Init"
try { & "$sdk/bin/lean.exe" -j1 --run "$root/tests/v5/AxiomEdges.lean" Init.Core } finally { Pop-Location }
python -B tools/axiom_graph.py "$w/Init" "$w/Graphs/Init.bin"
$groups = 'Mathlib','Lake','Leanc','LeanChecker','LeanExport','LeanIR'
$dirs = 'Mathlib','Lake.All','Leanc','LeanChecker','LeanExport','LeanIR' | ForEach-Object { "$full/$_" }
for ($i=0; $i -lt 6; $i++) {
    python -B tools/axiom_graph.py $dirs[$i] "$w/Graphs/$($groups[$i]).bin"
}
python -B tools/check_axioms.py --exe $exe --reference "$w/Init" --graph "$w/Graphs/Init.bin" --out "$w/Small"
python -B tools/axiom_inventory.py --exe $exe --graphs "$w/Graphs" --coverage $coverage --checked "$full/Direct.tsv" --reference $dirs --out "$w/Inventory"
python -B tools/axiom_routes.py --exe $exe --graphs "$w/Graphs" --inventory "$w/Inventory" --out "$w/Routes"
python -B tools/axiom_data.py --inventory "$w/Inventory" --graphs "$w/Graphs" --routes "$w/Routes" --out "$w/Data"
```

用 [Linux 构建入口](../linux/build.mk)生成 `lean-axioms` 和两个带 SCALAR_ELF 的工具。普通模块读取器不接受这两份 GNU ELF 目标。在 Linux 仓库根目录执行

```sh
mkdir -p out139
cp build/lean4/lean-axioms out139/
cp build/lean4/lean-object-scalar out139/lean-object
cp build/lean4/lean-assemble-scalar out139/lean-assemble
for obj in axioms pack-sha256
do
    out139/lean-object --image "build/lean4/$obj.o" "out139/$obj.s"
    out139/lean-assemble "out139/$obj.s" "out139/$obj.o"
    cmp "build/lean4/$obj.o" "out139/$obj.o"
done
```

将该输出目录复制至 Windows 并记作 `$linux`。在 PowerShell 中继续

```powershell
python -B windows/verify_build.py --out "$w/VerifyAssembly.exe"
python -B tools/axiom_package.py --windows "$w/Win" --linux $linux --tools $tools --verifier "$w/VerifyAssembly.exe" --notices "$sdk/LICENSES/modules" --graphs "$w/Graphs" --inventory "$w/Inventory" --routes "$w/Routes" --sample "$w/Init" --scratch $w --out "$w/LeanAsm-Axioms.zip"
```
