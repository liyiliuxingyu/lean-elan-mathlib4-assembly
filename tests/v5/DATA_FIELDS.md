# 第 98 阶段 · 带固定输入类型的转换和运算

`NatCast A` 的字段可以把自然数送入类型 `A`。这次扩展还覆盖左右两个位置上带固定类型的运算，例如自然数幂和自然数倍数。

设 `A` 是结构的类型参数，`D` 是一个已经检查过的封闭数据类型。[单字段记录的匹配器](../../lean4/cache-operation.inc)分别处理以下三种函数。

| 字段类型 | 示例 | 给定函数如何应用 |
| --- | --- | --- |
| `D → A` | `NatCast` | `f n` |
| `A → D → A` | `NPow` | `f a n` |
| `D → A → A` | `NSMul` | `f n a` |

[DataFields.lean](DataFields.lean) 用 `Nat` 和两个构造器的 `Switch` 测试固定输入。构造器、投影和递归器分支必须引用同一个 `D`，次序也必须一致。程序会检查 `D` 的声明，不能仅凭字段名推断其含义。

测试会把递归器分支的类型替换成另一个合法的封闭类型，核对检查器能发现不一致。结果类型改变、字段类型依赖输入值以及多字段布局暂不支持。

## 在 Windows 上复现

在仓库根目录运行。测试环境使用 Python 3.12、已编译的汇编检查器和 Lean 4.39 工具链副本，提交为 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。把示例路径改成工具链副本的位置。请为输出选择尚不存在的目录，临时目录放在工具链副本之外。

```bat
set "LEAN_COPY=D:\LeanCopy"
if not exist build\scratch mkdir build\scratch
python -B tests/v5/data_fields.py build/windows/bin/lean-v5-check.exe --toolchain "%LEAN_COPY%" --scratch build/scratch --out build/DataFields
```

脚本在临时目录编译样例，清空子进程的 `PATH` 后调用汇编检查器。所有破坏性测试都在临时文件上进行。输出目录只保留原始分片、所需依赖、许可和测试结果。之后可以在仓库根目录单独验证一条证明。

```bat
build\windows\bin\lean-v5-check.exe --explain build\DataFields\DataFields.olean DataFields.cast Init.Prelude=build\DataFields\Init\Prelude.olean
echo %ERRORLEVEL%
```

预期退出码为 0。把定理名换成 `--all` 可看所有判断。样例保留了用于测试边界的声明，所以检查整个模块会返回 1。在 Linux 上可以用相同分片执行以下命令。

```sh
build/lean4/lean-v5-check --explain build/DataFields/DataFields.olean DataFields.cast Init.Prelude=build/DataFields/Init/Prelude.olean
```

## 单元测试与全库结果

[测试脚本](data_fields.py)和[共享测试代码](record_tests.py)覆盖 14 条通过、3 条暂不支持的定理。对照实验包含 12 个错误证明、2 个等价替换和 20 次声明改动。错误证明必须被拒绝，等价替换仍须通过，损坏的声明不能放行相关证明。还会把临时文件恢复原样，再比较完整报告。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,696 条**，其中 Mathlib 6,639 条。比上一阶段新增 155 条，保留了之前通过的 10,541 条。暂不支持 575,108 条，拒绝 0 条。其中新增项包括 Lean SDK 70 条、Mathlib 85 条。此前有 126 条首先停在 `NatCast`，另有 29 条停在 `NatPow`、`NSMul`、`NPow`、`IntCast`、`ZPow` 和 `ZSMul`。

[汇总表](LIBRARY_RESULTS.tsv)记录各库通过数和判定摘要。[单模块与指定导入](PROOF_RESULTS.tsv)使用的环境更小，同一条定理在不同环境中的结果不能相加。`unsupported` 表示检查器能力或资源范围不足，不能据此判断定理为假。

本次使用 [顺序输入](PACKED_LIBRARY.md)复查这 12,120 个模块。输入流的 SHA-256 为 `900bcf48437ea91d4797f9d68cbaff82cff7e31ee27774019b91a80c8db3122d`。带诊断的逐条结果 SHA-256 为 `b29f8e450d8fe4f07ce7ea640362523737acbd9e89af1f473f94883ab9de147d`。
