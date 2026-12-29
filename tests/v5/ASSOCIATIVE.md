# 第 114 阶段 · 从 Nat.add_comm 复核一次真实推导

解压 `LeanAsm-Kernel.zip`，Windows x64 双击 `Win7-Test.cmd`，Linux x86-64 运行 `sh Test-Kernel.sh`。输入是同一组 Lean 4.39 模块。用[五份对照报告的摘要](kernel_package.py)固定旧版和新版的预期行为。样例目录可独立使用。Windows 7 x64 已做静态检查，仍需实机自测。

在解压目录中打开 Windows 命令提示符。

```bat
set "LEAN_PATH=examples"
Windows\previous.exe --explain examples\Init\Data\Nat\Basic.olean Nat.add_comm --lean-path
Windows\lean-v5-check.exe --explain examples\Init\Data\Nat\Basic.olean Nat.add_comm --lean-path
echo %errorlevel%
```

旧版在 `Nat.succ_add` 达到访问上限。新版安静退出，退出码 0。改查 `Nat.add_left_comm` 仍会遇到 `kernel-limit`。在 Linux 上设置 `export LEAN_PATH=examples`，使用 `./Linux/previous` 和 `./Linux/lean-v5-check`，把路径分隔符改为正斜杠。另有[定理索引](../export/LOOKUP.md)可用于查询已保存的结果，定位两平台的模块 `m000300`。

## 同一哈希位置为什么需要四个槽位

手写汇编在单次检查中重用已推导出的类型。旧方案的一个位置只能保存一个对象。两个不同的表达式落在同一个位置时，后者在下次出现时还要重新推导。多层共享会放大这一开销。新方案在原位置和另外三路的相同位置查找，遇到空位时尝试保存结果，四路都满就继续常规推导。

- [闭项](../../lean4/core-cache.inc)只有表达式对象相同才能命中，推导结果本身也必须封闭。
- [含绑定变量的项](../../lean4/core-open.inc)还要核对沿依赖追溯的全部局部定义域，最多四层。局部定义域不同，即使表达式对象相同也不能重用结果。更深的情况照常推导。
- 递归返回时重新检查空位，只能顺着同一组的后续路查找。已保存的键、类型和定义域都持有引用。成功、失败和超限退出均释放全部引用。
- 每路默认有 128 个闭项位置和 32 个开放项位置。[函数入口](../../lean4/core-check.s)每次扩展 3,952 字节并触及栈内存。相对调用者的栈下界保持不变。发布版仍限制每次检查 100,000 次访问。

[压力测试](collisions.py)生成 201 条带共享项的证明，在同一工具链编译一次后交给三个程序。单路通过 161 条，两路通过 185 条，四路通过 201 条。另以 20 次类型相符的证明替换作对照，20 次类型不符的替换全部被拒绝。[真实模块测试](nat_compare.py)验证 `Init.Data.Nat.Basic` 的 356 条记录，检查通过数由 80 增至 89。对新增 9 条逐条换入错误证明，9 次均被拒绝。所有替换只发生在临时副本。

## 用完整依赖复核增量

| 统计范围 | 旧版通过 | 新版通过 | 增加 |
| --- | ---: | ---: | ---: |
| Lean SDK | 4,782 | 4,899 | 117 |
| Mathlib | 7,928 | 8,015 | 87 |
| Batteries | 474 | 489 | 15 |
| 其余六个库 | 34 | 34 | 0 |
| 合计 | 13,218 | 13,437 | 219 |

[9 个库](LIBRARY_RESULTS.tsv)共 12,120 个模块、585,804 条存储定理。此前通过的记录全部保留。572,367 条仍超出手写实现的能力或资源范围，显式拒绝 0 条。单模块检查仍通过 97 条，单独给 6 个 Init 根模块加载导入时仍通过 317 条，见[独立结果](PROOF_RESULTS.tsv)。这些结果仅说明手写检查器可处理的范围。官方内核重放另行统计。

[新增定理表](ASSOCIATIVE.tsv)来自 103 个模块，列出旧版在类型阶段超限的 26 条和证明阶段超限的 193 条。每条都以独立进程重新按名调用两个版本。额外的无缓存对照程序在 800,000 次访问预算下通过 218 条，剩下的 `Std.Do.SPred.not_nil` 用 8,000,000 次预算复核通过。这两个提高预算的实验程序仅作对照。

## 复现

在仓库根目录执行。下面用 `new`、`old` 指代本机的第 114 和 113 阶段检查器。准备可信的工具链副本 `sdk`，其中 `lib/lean` 也要包含 Mathlib 和其他依赖。先在工具链外建立可写目录 `scratch`。原始分片清单见 [NAT_INPUTS.txt](NAT_INPUTS.txt)。

```sh
python3 -B tests/v5/collisions.py ./new --previous ./old --toolchain sdk --scratch scratch --export scratch/samples
python3 -B tests/v5/nat_compare.py ./new --previous ./old --lib sdk/lib/lean --scratch scratch
python3 -B tests/v5/inferred.py ./new --previous ./old --associative --lib sdk/lib/lean --scratch scratch
```

若另有 `KC_WAYS=2` 的构建，可在第一条命令加 `--pair ./two`。默认汇编用四路。用 `--defsym KC_WAYS=1` 汇编核心可做单路实验。完整报告沿用[诊断流程](DIAGNOSTICS.md)，也可对照[打包字节流](PACKED_LIBRARY.md)。

两套可信的宿主程序和另一平台的程序准备好后，以下命令读取上一步的样例目录。`--notices` 指向包含原版 `LICENSE` 和 `LICENSES` 的 Lean 许可目录。程序重新运行本平台的两个版本，核对每份报告与 PE 导入，创建新 ZIP 并逐项回读。

```sh
python3 -B tests/v5/kernel_package.py --lib sdk/lib/lean --cases scratch/samples --notices sdk/LICENSES/Lean --win new.exe --previous-win old.exe --elf new --previous-elf old --scratch scratch --out LeanAsm-Kernel.zip
```
