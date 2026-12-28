# 用汇编检查 2、64 和 65 的证明

[SmallNat.lean](SmallNat.lean) 只导入 `Init.Prelude`。下面这条定理要求检查器判断自然数 2 与两次取后继的结果是否相等。官方 Lean 4.39 生成分片后，离线检查只需汇编程序和这两个模块的分片。

```lean
theorem t : Eq (2 : Nat) (Nat.succ (Nat.succ Nat.zero)) := rfl
```

## 在 Windows 便携版中试用

在含 `examples\Nat` 的便携包根目录打开 cmd。第一条命令只检查 `SmallNat.t`。成功时没有输出，第二条命令显示退出码 0。第三条检查整个模块，最后一条显示退出码 1。

```bat
bin\lean-v5-check.exe --explain examples\Nat\SmallNat.olean SmallNat.t Init.Prelude=examples\Nat\Init\Prelude.olean
echo %ERRORLEVEL%
bin\lean-v5-check.exe --explain examples\Nat\SmallNat.olean --all Init.Prelude=examples\Nat\Init\Prelude.olean
echo %ERRORLEVEL%
```

## 在 Linux 便携版中试用

```sh
mod=examples/Nat/SmallNat.olean
dep=Init.Prelude=examples/Nat/Init/Prelude.olean
bin/lean-v5-check --explain "$mod" SmallNat.t "$dep"
rc=0
bin/lean-v5-check --explain "$mod" --all "$dep" || rc=$?
echo "$rc"
```

两个平台都应得到 12 条 `checked` 和一条 `unsupported`，末行是 `module 13 12 1 0`，各字段之间用制表符分隔。可与 `examples/Nat/report.tsv` 逐行比较。

| 定理 | 检查内容 | 预期结果 |
| --- | --- | --- |
| `z`、`o`、`t` | 0、1、2 与相应的构造器形式相等 | 通过 |
| `bound` | 自然数 64 的自反性 | 通过 |
| `over` | 自然数 65 的自反性 | `type literal -`，超出展开上限 |
| `applyCount`、`countRec`、`countBeta` | 单字段 `A → Nat` 的投影和消去 | 通过 |
| `applyCell`、`cellRec`、`cellBeta` | 两个参数 `A`、`k`，字段类型为 `A` | 通过 |
| `neutral`、`neutralPoly` | 零字段单构造器结构的消去 | 通过 |

`SmallNat.over` 已由官方 Lean 接受。退出码 1 在这里表示当前汇编实现有一条无法独立完成的检查。只有通过了类型重建却被内核拒绝的证明，才会在相应的证明检查中显示 `rejected`。完整的状态定义见[诊断说明](DIAGNOSTICS.md)。

## 规则与边界

* [字面量](../../lean4/cache-literal.inc)只接受以紧凑标量保存的 0 到 64。先检查已验证的构造器及当前模块可见的 `Nat`、`Nat.zero`、`Nat.succ` 是否唯一，再重建后继链。每一层都扣除表达式预算。即使数值较小，也可能因为缺少类型、重名或预算不足而停止。
* [布尔元数据](../../lean4/cache-metadata.inc)只放行由单一名称和布尔值组成的非空标注。检查节点形状、键名、列表结束标志、值和填充字节后，按空元数据重建表达式，保留被标注的实际项。
* [函数字段](../../lean4/cache-operation.inc)和[带数据参数的字段](../../lean4/cache-tagged.inc)按声明形状识别。前者能覆盖 `SizeOf` 一类结构，后者能覆盖 `OfNat` 一类结构。名称相同不能代替字段、参数和消去规则的核对。
* [零字段结构](../../lean4/core-indexed.inc)有一个构造器。消去中性项时先推断主参数的类型，只有它与已验证的目标结构和宇宙层级一致才计算。空类型没有构造器，不能使用这条规则。

## 用自己的工作副本复验

在仓库根目录运行。将示例工具链位置换成自己复制的 Lean 4.39 根目录。测试使用临时目录，生成样本时核对官方 Lean 提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。导出目录必须是新路径。

```bat
python -B windows/build.py --tests
python -B tests/v5/literal.py build\windows\bin\lean-v5-check.exe --scratch build
python -B tests/v5/small_nat.py build\windows\bin\lean-v5-check.exe --toolchain D:\copy\lean4 --scratch build --out build\Nat
python -B windows/package.py --nat-fixtures build\Nat --dest build\LeanAsm-Windows-x64
```

```sh
make -C linux -j4
python3 -B tests/v5/literal.py build/lean4/lean-v5-check --scratch build
python3 -B tests/v5/small_nat.py build/lean4/lean-v5-check --toolchain /copy/lean4 --scratch build --out build/Nat
NAT_FIXTURES="$PWD/build/Nat" make -C linux package
```

[真实分片测试](small_nat.py)生成正确样本后，依次交换 8 个证明、破坏 9 处声明并恢复原字节。仅汇编程序读取改动过的分片。脚本要求 8 个错误证明均被拒绝、9 次损坏均无法通过，最后复验原始结果。可选导出包含源文件、两组原始分片、授权文件和参考报告。还可运行[合成字面量测试](literal.py)和[元数据与诊断测试](explain.py)覆盖重复名、不可见依赖、截断、错误标签和非法标量。

全库统计见[逐库结果](LIBRARY_RESULTS.tsv)和[检查方法](proofs.md)。单模块、指定依赖和完整导入图是不同的运行条件，各行有重叠。
