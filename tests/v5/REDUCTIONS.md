# 第 124 阶段 · 重用同一次检查中的归约结果

用 [Lean 4.39 的固定副本](../../verification/inventory/README.md)生成模块，手写汇编检查器从分片读取定理。这里比较第 117 阶段和第 124 阶段的检查器。第 123 阶段的 Windows 整合包保留了第 117 阶段的程序和索引，适合作为旧版对照。

## 先检查一条定理

打开新版本 `LeanAsm-Kernel.zip` 中的 `LeanAsm-Kernel`。Windows x64 运行 `Win7-Test.cmd`，Linux x86-64 运行 `sh Test-Kernel.sh`。两者复验相同的分片、逐行报告和压缩前的字节流。Windows 7 x64 仅作静态检查，仍待目标机运行。样本不需要安装 Lean。

在 Windows 命令提示符执行

```bat
set "LEAN_PATH=examples"
Windows\previous.exe --explain examples\Init\Data\Nat\Basic.olean Nat.add_left_comm --lean-path
Windows\lean-v5-check.exe --explain examples\Init\Data\Nat\Basic.olean Nat.add_left_comm --lean-path
echo %errorlevel%
```

第一条检查命令返回 1 并报告 `kernel-limit`。新检查器通过时没有输出，最后一行显示 0。再用 `Nat.succ_mul` 试一次，本阶段仍会报告访问上限。要查全库已经存下来的记录，见[按名查询](../export/LOOKUP.md)。

| 输入 | 总数 | 第 117 阶段通过 | 第 124 阶段通过 |
| --- | ---: | ---: | ---: |
| Init.Prelude | 164 | 97 | 109 |
| Init.Data.Nat.Basic | 356 | 159 | 180 |
| History | 15 | 15 | 15 |
| Collisions | 201 | 201 | 201 |

## 什么情况下可以重用

[汇编内核](../../lean4/core-check.s)在验证应用项时，经常要把函数的类型化简到可以看出最外层构造器的形式。例如，要确定 `f a` 是否有类型，检查器要先看到 `f` 的函数类型，再比较输入与定义域。这样的弱头归约只需要展开最外层的可计算部分。

- [归约表](../../lean4/core-whnf.inc)只保存编号模式中闭合应用项的成功结果。输入、输出都要通过自由变量范围检查。每次查询之前已经扣除一次访问，失败或额度耗尽的结果不会写入。
- [类型推导表](../../lean4/core-cache.inc)和归约表彼此独立。低位哈希只选位置，命中时要求是同一个对象，或者两个节点都是 `Expr.app` 且函数和参数的指针分别相同。这个条件依赖于当前检查里不可变的表达式图。开放项的类型继续用[上下文前缀](../../lean4/core-open.inc)检查。
- 两张闭合表各有 128 组，每组最多 8 项。先完成的嵌套调用可以占用空位，写入时会重新查找空位。组满时重新计算。表随当前检查退出而释放，项中持有输入和结果的引用。Windows 按小于一页的间隔触碰栈。
- 源程序没有额外公理。每次编号检查沿用 100,000 次访问预算。改变输入的证明体后仍要检查它的类型。手写内核只实现了部分 Lean 规则，这份证据覆盖了下面的样本和回归范围。

## 如何复验

使用独立工作目录。令 `OLD` 和 `NEW` 分别指向两版检查器，`LIB` 指向固定版本的 `lib/lean`，`TMP` 位于工具链外。前两个模块的依赖也可使用实验包的 `examples`。运行所有新增名称时需要完整库。

```sh
make -C linux test-core-keys test-core-static test-core-levels
python3 -B tests/v5/order_compare.py "$NEW" --previous "$OLD" --lib "$LIB" --scratch "$TMP" --reductions
python3 -B tests/v5/inferred.py "$NEW" --previous "$OLD" --lib "$LIB" --scratch "$TMP" --reductions
```

[汇编单元测试](../../lean4/core-key-test.s)将所有项强制放入同一组。它依次改变函数指针、参数指针和开放项，测试一次访问后的失败、重复构造的命中、组满时的第九项、销毁后重入以及存活对象计数。[模块测试](order_compare.py)在临时副本中逐个替换前两个模块新增的 33 个证明体，要求全部拒绝，恢复后重新比对原始文件和报告。

[新增表](REDUCTIONS.tsv)共 257 条，分布在 91 个模块。逐条独立进程查询时旧版均停在访问上限，新版均通过。另用仅供实验的第 117 阶段程序关闭缓存，在 800,000 次访问内复现了 243 条，剩下 14 条用 16,000,000 次的实验上限复现。这两个实验程序不随包分发。

## 全库统计

- [完整导入图](LIBRARY_RESULTS.tsv)的 12,120 个模块有 585,804 条定理记录。通过 13,996 条，暂不支持 571,808 条，拒绝 0 条。原先通过的 13,739 条全部保留。Mathlib 通过 8,203 / 478,189 条。
- 新增项中 Lean SDK 有 157 条，Mathlib 有 90 条，Batteries 有 8 条，Plausible 有 2 条。旧版在检查类型时停下的有 82 条，在检查证明时停下的有 175 条。
- [只读当前模块](PROOF_RESULTS.tsv)通过 134 条。六个 Init 模块带依赖时通过 355 / 662 条。三种方式包含相同的定理，计数不能相加。官方 Lean 的内核重放单独统计。
