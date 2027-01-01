# 当 Lean 表达式的深度字段达到 255

[汇编实现](../lean4/core-depth.inc) · [汇编边界测试](../tests/v5/DepthCheck.s) · [Lean 样例生成器](../tests/v5/depth_fixture.py) · [固定结果](../tests/v5/saturated/results.json) · [离线页](../tests/v5/saturated/Index.html)

## 从一条定理看检查过程

`Depth.bind77` 的展开类型深度为 254，`Depth.bind78` 为 255。后者与更深的类型占用同一个八位字段值。只看这个字段，无法区分刚好达到上限与远超上限的表达式。

`lean-v5-depth` 在汇编检查器自行重建的表达式上工作。只在带编号的检查入口遇到 255 才继续沿饱和子节点检查。它按构造器选择子表达式，跳过名称等字段，核对字段数量，并要求每个饱和节点至少有一个深度达到 254 的表达式子节点。字段小于 255 时沿用已有精确值。每层占 32 字节栈空间，单次遍历最多展开 130 层、4,096 个饱和节点。重复到达同一子树也消耗额度。

`Depth.bind207` 的深度为 384，检查通过。`Depth.bind208` 的深度为 385，在类型检查时得到 `kernel-limit`。遍历和步数超限均属未判定。通过深度检查的项还要完成原来的类型和证明检查。普通判断的默认步数为 100,000。若带编号判断的顶层操作数饱和且已经通过有界检查，默认步数可增至 200,000。显式设置的缩小预算继续生效。

本版延续[阶段 159 的信任边界](DEFAULTS.md)，没有放宽对公理的要求。严格模式和显式允许 `propext` 的模式仍分开统计。未增加新的外部入口来接受未经验证的图。

## 实际回归

官方 Lean 在两个 Mathlib 模块中确认以下三条定理都没有公理依赖。旧版常规构建在两种策略下均报证明内核拒绝。本版常规构建和单桶冲突构建在两种策略下都通过这三条。

| 模块 | 定理 | 展开深度 |
| --- | --- | ---: |
| Mathlib.GroupTheory.GroupAction.Hom | MulActionHom.mk.inj | 273 |
| Mathlib.GroupTheory.GroupAction.Hom | AddActionHom.mk.inj | 273 |
| Mathlib.Topology.ShrinkingLemma | ShrinkingLemma.PartialRefinement.mk.inj | 296 |

强制只用一个缓存槽时，两版在最后一条都遇到 `inductive Set`。本版单槽构建通过前两条。以上 36 次点查覆盖两个版本、三个缓存配置、两种策略和三条定理。固定回归与全库扫描分别记录。

## 复验命令

从仓库根目录执行。需要 Python、GNU 汇编和链接工具，Windows 使用 MinGW-w64。提前创建可写的 `scratch`，把 `SDK` 换成 Lean 4.39.0-nightly-2026-12-19 的工具链根目录。构建使用新的输出目录。单独运行 `python -B tests/v5/depth_fixture.py` 可查看完整 Lean 输入。测试脚本会自行按原始字节写入临时文件。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_records.py --base win-base --out win-defaults --defaults
python -B windows/build_records.py --base win-base --out win-depth --view win-view/lean-fieldview.exe --depth --stress
python -B tests/v5/saturated.py win-depth/lean-v5-depth.exe win-defaults/lean-v5-defaults.exe --toolchain SDK --scratch scratch --stress win-depth/lean-v5-depth-small.exe win-depth/lean-v5-depth-collide.exe
```

### Linux x86-64

```sh
make -C linux -j2 depth-fields depth-stress
python3 -B tests/v5/saturated.py build/lean4/lean-v5-depth build/lean4/lean-v5-defaults --toolchain SDK --scratch scratch --stress build/lean4/lean-v5-depth-small build/lean4/lean-v5-depth-collide
```

也可以把最后一条命令的 `--toolchain SDK` 换为 `--sample Examples`，指向[离线包](../tests/v5/saturated/README.txt)解出的 Examples 目录。此方式重用固定输入和官方记录。包内刻意改动的文件仅供汇编检查器做负例测试。

## 怎样读结果

| 36 条固定样例 | 通过 | 未判定 | 拒绝 |
| --- | ---: | ---: | ---: |
| 阶段 159 | 4 | 10 | 22 |
| 阶段 164 | 28 | 8 | 0 |

官方 Lean 对这 36 条样例均报告无公理依赖。新版拒绝两种策略下各 24 份刻意改错的样例。名称查询、映射输入和打包输入有单独的结果断言。另有 67 个底层边界测试，包含深度 384 与 385、共享节点、多次访问、循环及错误布局。Windows 的 35 个 COFF 对象与 Linux 的 34 个 ELF 对象可各自重组。两套平台测试还覆盖默认参数、结构体规则和类型身份。

Windows 自测脚本会创建新的 Check 目录并输出 10 项结果。兼容检查覆盖 7 个 PE 程序、3 个系统 DLL 和 55 个静态导入项。Windows 7 SP1 x64 实机运行尚未验证。
