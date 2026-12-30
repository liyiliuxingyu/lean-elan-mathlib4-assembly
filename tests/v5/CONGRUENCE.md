# 第 125 阶段 · 汇编内核如何检查 Nat.succ_mul

同一个乘法表达式有时会从两条路径生成，分配在不同地址。比较两边的类型时，旧版可能把它们都展开到访问预算用完。新版从根节点往下对照两棵表达式树。只要能确定两边相同，就可以省下这次展开。旧版的[归约缓存](REDUCTIONS.md)仍在使用。

## 从一条证明开始

完整解压本阶段的 `LeanAsm-Kernel.zip`。在 `LeanAsm-Kernel` 里执行 `Win7-Test.cmd` 或 `sh Test-Kernel.sh`。包里已放入两版检查器和样例模块，无需安装 Lean。Windows 7 x64 仍需实机验证。

在 Windows 命令提示符中对照同一份证明。

```bat
set "LEAN_PATH=examples"
Windows\previous.exe --explain examples\Init\Data\Nat\Basic.olean Nat.succ_mul --lean-path
Windows\lean-v5-check.exe --explain examples\Init\Data\Nat\Basic.olean Nat.succ_mul --lean-path
echo %errorlevel%
```

第一条检查返回 1，诊断为 `kernel-limit`。第二条检查成功时没有额外输出，最后显示 0。也可尝试 `Nat.mul_comm`。`Nat.sub_le_sub_iff_right` 仍会遇到限制。用[按名查询](../export/LOOKUP.md)可以找出所在模块和已保存的结果。

| 模块 | 记录 | 第 124 阶段通过 | 第 125 阶段通过 |
| --- | ---: | ---: | ---: |
| Init.Prelude | 164 | 109 | 111 |
| Init.Data.Nat.Basic | 356 | 180 | 185 |
| History | 15 | 15 | 15 |
| Collisions | 201 | 201 | 201 |

## 为什么不能只比哈希值

[汇编内核](../../lean4/core-check.s)在编号模式下先检查对象和深度。哈希不同就跳过结构比较，直接走原有的弱头归约路径。哈希相同还要检查节点。

* 同一个不可变对象可直接复用。两处不同的常量即使拼写相同也不能据此认作相等。
* 变量按 de Bruijn 编号比较，排序按内部层级值比较。应用需要同时比较函数与参数。两个同类的绑定节点要比较定义域和体，局部变量改名不影响结果。
* 子项比较消耗访问额度。无法判定时仍可走原有路径。保持每次编号检查 100,000 次访问的限制。没有为任何新增名称设置特例。
* [单元测试](../../lean4/core-key-test.s)包含强制相同哈希、错误变量、不同常量、缓存和引用计数检查。用 [order_compare.py](order_compare.py) 在临时副本中替换上表新增的七个证明体，都应拒绝。

## 深度保护

在 `Init.Data.UInt.BasicAux` 中，`UInt8`、`UInt16` 和 `UInt32` 的 `toUInt64._proof_1` 会触发中间表达式深度保护。若编号检查因为访问、栈或中间深度限制而无法得出结论，报告为 `unsupported` 和 `kernel-limit`。这些记录不计入通过，也不能据此断言证明错误。[回归测试](depth.py)分别核对单条诊断、整个模块的 29 条记录和打包后的同一组依赖。损坏的输入仍按格式检查处理。

## 从源码复验

使用[固定的 Lean 4.39 副本](../../verification/inventory/README.md)。`LIB` 指向包含对应模块的合并库目录，`TMP` 是其外部的可写目录。`OLD` 和 `NEW` 分别为第 124、125 阶段检查器的路径。

```sh
make -C linux test-core-keys test-core-static test-core-levels
python3 -B tests/v5/order_compare.py "$NEW" --previous "$OLD" --lib "$LIB" --scratch "$TMP" --congruence
python3 -B tests/v5/depth.py "$NEW" --lib "$LIB" --scratch "$TMP"
python3 -B tests/v5/inferred.py "$NEW" --previous "$OLD" --lib "$LIB" --scratch "$TMP" --congruence
```

[新增记录](CONGRUENCE.tsv)按模块和名称定位。1,081 条在旧版的独立进程中均遇到内核限制，新版逐条通过。用放宽到 1,600,000 次访问的旧版实验程序复查可通过 1,080 条。`Char.ofNat._proof_1` 在旧路径放宽到 16,000,000 次时仍受限。这两种上限都没有用于正式程序。

## 验证范围

[完整导入图](LIBRARY_RESULTS.tsv)共有 12,120 个模块、585,804 条定理记录。直接读取和打包读取产生相同的逐行报告。原有 13,996 条全部保留，新版通过 15,077 条，暂不支持 570,727 条，拒绝 0 条。Mathlib 通过 8,942 / 478,189 条。

增量来自 316 个模块，其中 Lean SDK 增加 301 条，Mathlib 增加 739 条，Batteries 增加 41 条。旧版在检查类型时停下 39 条，在检查证明时停下 1,042 条。同一拼写可出现在多个模块，所以这里按记录计数。

[仅当前模块](PROOF_RESULTS.tsv)通过 136 条，六个 Init 模块带依赖时通过 357 / 662 条。两组都有重叠，不能加到完整导入图的计数中。手写内核只覆盖部分 Lean 规则，官方 Lean 的重放另行统计。
