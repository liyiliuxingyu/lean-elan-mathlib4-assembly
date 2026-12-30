# 用汇编检查 Nat.le_trans 和 Nat.succ_lt_succ

假设有 `n ≤ m` 和 `m ≤ k`，怎样得到 `n ≤ k`？Lean 的 `Nat.le_trans` 给出传递性证明。检查编译后的定理时，除了原始的 `Nat.LE`，还会遇到 Lean 为递归证明生成的辅助命题 `Nat.LE.below`。第 116 阶段读到这里便停止。第 117 阶段的[汇编实现](../../lean4/cache-below.inc)能检查这组声明和使用它们的证明。

## 先运行一个离线实验

解压可信的 `LeanAsm-Kernel.zip` 到可写目录。Windows x64 双击 `Win7-Test.cmd`，Linux x86-64 运行 `sh Test-Kernel.sh`。每次都生成独立的报告目录。内含新旧检查器、证明分片和预期报告，运行时不需要 Lean 或网络。Windows 7 x64 的实际运行仍需在该系统验证。

| 输入 | 定理数 | 旧版通过 | 新版通过 |
| --- | ---: | ---: | ---: |
| Init.Prelude | 164 | 72 | 97 |
| Init.Data.Nat.Basic | 356 | 89 | 159 |
| [History](History.lean) | 15 | 3 | 15 |
| Collisions | 201 | 201 | 201 |

在包内打开 Windows 命令提示符。两次检查使用同一份输入。

```bat
set "LEAN_PATH=examples"
Windows\previous.exe --explain examples\Init\Prelude.olean Nat.le_trans --lean-path
Windows\lean-v5-check.exe --explain examples\Init\Prelude.olean Nat.le_trans --lean-path
echo %errorlevel%
```

第一条检查命令报告 `proof inductive Nat.LE.below`。第二条通过时没有输出，最后一行显示 0。将文件改成 `examples\Init\Data\Nat\Basic.olean`，将名称改成 `Nat.succ_lt_succ`，可以再查一例。`Nat.add_left_comm` 仍会达到内核访问上限。`unsupported` 表示无法判定。离线[按名查询](../export/LOOKUP.md)只读取已保存的结果。

## 检查的条件

设 `R n m` 为经过检查的序关系，具有自反与后继两个构造器。给定命题族 `p m h`，历史命题 `B n p m h` 在自反分支成立。沿着后继分支继续时，需要前一步的历史命题和前一步的 `p m h`。检查器会比对参数、索引、绑定变量、两个构造器和递归器的完整类型，要求递归器的目标落在 `Prop`。只处理这里的证明消去形式，不为它增加通用计算规则。沿用既有推导预算。

[History.lean](History.lean) 定义新的计数类型和几组名称不同的关系，包含同一类型上的两种关系。检查器按声明间的依赖和类型结构识别，需区分这两种关系。[样例测试](history.py)替换 12 个错误证明，交换两组类型正确的证明，并检查 66 个结构变更。另用[真实模块测试](order_compare.py)分别替换前两行新增的 95 个证明，均须拒绝，再恢复并比对全部原始字节。所有替换只发生在临时副本中。

## 从固定副本复验

使用 Lean 4.39.0-nightly-2026-12-19 的完整副本。将下面的 `KIT` 指向含 `bin` 与 `lib/lean` 的副本，`TMP` 指向已存在、位于工具链之外的可写目录。`NEW` 和 `OLD` 是两版检查器，`OLD` 对应第 116 阶段。运行全库按名检查时，库目录要含 Mathlib 和依赖库。

```sh
python3 -B tests/v5/history.py "$NEW" --previous "$OLD" --toolchain "$KIT" --scratch "$TMP" --export "$TMP/history"
python3 -B tests/v5/order_compare.py "$NEW" --previous "$OLD" --lib "$KIT/lib/lean" --scratch "$TMP"
python3 -B tests/v5/inferred.py "$NEW" --previous "$OLD" --lib "$KIT/lib/lean" --scratch "$TMP" --history
```

可以改用 `--sample` 读取导出的样本，省去编译步骤。Windows 开发机可运行 [kernel_package.py](kernel_package.py)，传入 `--win`、`--previous-win`、`--elf`、`--previous-elf` 四个程序，`--lib` 指向上面的库目录，`--cases` 和 `--history` 分别指向 [Collisions](collisions.py) 和 History 导出目录，`--notices` 指向提供 LICENSE 和 LICENSES 的 Lean 目录，另指定 `--scratch` 与新的 `--out` 文件名。

## 全库统计

[完整导入图](LIBRARY_RESULTS.tsv)在 12,120 个模块的 585,804 条记录中通过 13,739 条，其余 572,065 条暂不支持，0 条拒绝。原先通过的 13,437 条都保留。[新增的 302 条](HISTORY.tsv)分布在 71 个模块，Lean SDK 194 条，Mathlib 98 条，Batteries 10 条。旧版在类型处停下的有 118 条，在证明处停下的有 184 条。Mathlib 共通过 8,113 / 478,189 条。

[单模块结果](PROOF_RESULTS.tsv)不加载完整依赖时通过 122 条。六个 Init 模块带依赖时通过 342 / 662 条。各统计口径有重叠。官方 Lean 内核重放单独记录。
