# 第 100 阶段 · 根据构造器判断命题的索引

`Int.NonNeg` 把一个整数作为索引。汇编程序现在能核对这类命题的引入规则，并在证明其他命题时使用它。

[Indexed.lean](Indexed.lean) 用事件记录举例。`Event.enter n` 和 `Event.leave n` 都带有一个自然数。`Entered.mk n` 只能证明 `Entered (.enter n)`，不能用来证明 `Entered (.leave n)`。相反方向的 `Left` 用来测试另一个构造器。

[汇编检查](../../lean4/cache-image.inc)要求 `T` 是已经验证的二分数据类型，两个构造器都接收同一种 `D`。命题形如 `R : T → Prop`，唯一的构造器形如 `intro (n : D) : R (tag n)`。`tag` 必须精确引用 `T` 的一个构造器，并且类型层级、参数、索引和分支都要吻合。消去目标限于命题。这里只检查证明，不增加从证明提取数据的计算规则。

测试涵盖两种标记、直接引用证明、使用递归器、破坏返回索引和破坏递归器。带多个引入规则的命题、用函数别名代替构造器、改写载荷及递归证据等情形暂不支持。

## 在 Windows 上复现

在仓库根目录运行。测试环境使用 Python 3.12、已编译的汇编检查器和 Lean 4.39 工具链副本，提交为 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。把示例路径改成工具链副本的位置。请为输出选择尚不存在的目录，临时目录放在工具链副本之外。

```bat
set "LEAN_COPY=D:\LeanCopy"
if not exist build\scratch mkdir build\scratch
python -B tests/v5/indexed.py build/windows/bin/lean-v5-check.exe --toolchain "%LEAN_COPY%" --scratch build/scratch --out build/Indexed
```

脚本在临时目录编译样例，清空子进程的 `PATH` 后调用汇编检查器。所有破坏性测试都在临时文件上进行。输出目录只保留原始分片、所需依赖、许可和测试结果。之后可以在仓库根目录单独验证一条证明。

```bat
build\windows\bin\lean-v5-check.exe --explain build\Indexed\Indexed.olean Indexed.enter Init.Prelude=build\Indexed\Init\Prelude.olean
echo %ERRORLEVEL%
```

预期退出码为 0。把定理名换成 `--all` 可看所有判断。样例保留了用于测试边界的声明，所以检查整个模块会返回 1。在 Linux 上可以用相同分片执行以下命令。

```sh
build/lean4/lean-v5-check --explain build/Indexed/Indexed.olean Indexed.enter Init.Prelude=build/Indexed/Init/Prelude.olean
```

## 单元测试与全库结果

[测试脚本](indexed.py)和[共享测试代码](record_tests.py)覆盖 11 条通过、5 条暂不支持的定理。对照实验包含 9 个错误证明、2 个等价替换和 48 次声明改动。错误证明必须被拒绝，等价替换仍须通过，损坏的声明不能放行相关证明。还会把临时文件恢复原样，再比较完整报告。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,882 条**，其中 Mathlib 6,724 条。比上一阶段新增 6 条，保留了之前通过的 10,876 条。暂不支持 574,922 条，拒绝 0 条。新增通过的 6 条都来自 Lean SDK，此前首次停在 `Int.NonNeg`。

[汇总表](LIBRARY_RESULTS.tsv)记录各库通过数和判定摘要。[单模块与指定导入](PROOF_RESULTS.tsv)使用的环境更小，同一条定理在不同环境中的结果不能相加。`unsupported` 表示检查器能力或资源范围不足，不能据此判断定理为假。

本次使用 [顺序输入](PACKED_LIBRARY.md)复查这 12,120 个模块。输入流的 SHA-256 为 `900bcf48437ea91d4797f9d68cbaff82cff7e31ee27774019b91a80c8db3122d`。带诊断的逐条结果 SHA-256 为 `2608f9a7cdb38b3dc9c7171ac44c8379d731d4dca81af9368ee2ef8c225ea71f`。
