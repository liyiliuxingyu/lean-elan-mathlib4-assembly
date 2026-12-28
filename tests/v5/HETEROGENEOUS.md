# 第 97 阶段 · 三个类型参数的二元运算

同一个二元运算可以接收两种类型，再返回第三种类型。例如 `HAdd A B C` 的字段类型是 `A → B → C`。汇编检查器现在能检查这类结构的投影、构造、递归器和 η 规则。

以 [Heterogeneous.lean](Heterogeneous.lean) 中的 `Binary` 为例，实参可以取同一类型，也可以位于不同的宇宙层级。结构声明中的三个层级形参必须互异。`Action` 演示了标记为 `outParam` 的结果参数。程序验证标记的实际类型和恒等定义。

[声明检查](../../lean4/cache-heterogeneous.inc)要核对每个参数的位置、构造器、投影和递归器。投影的类型替换保留三个层级，递归器还要有一个独立的动机层级。用 `Binary.mk f` 构造记录，计算其字段作用到 `a`、`b` 上，结果应与 `f a b` 相同。具体例子可看 `Heterogeneous.apply` 和 `Heterogeneous.beta`。

字段顺序相反、结果类型不匹配或带额外字段的结构还不支持。负例也会把递归器动机层级和形参层级合并，或把声明的层级列表改成循环引用。

## 在 Windows 上复现

在仓库根目录运行。测试环境使用 Python 3.12、已编译的汇编检查器和 Lean 4.39 工具链副本，提交为 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。把示例路径改成工具链副本的位置。请为输出选择尚不存在的目录，临时目录放在工具链副本之外。

```bat
set "LEAN_COPY=D:\LeanCopy"
if not exist build\scratch mkdir build\scratch
python -B tests/v5/heterogeneous.py build/windows/bin/lean-v5-check.exe --toolchain "%LEAN_COPY%" --scratch build/scratch --out build/Heterogeneous
```

脚本在临时目录编译样例，清空子进程的 `PATH` 后调用汇编检查器。所有破坏性测试都在临时文件上进行。输出目录只保留原始分片、所需依赖、许可和测试结果。之后可以在仓库根目录单独验证一条证明。

```bat
build\windows\bin\lean-v5-check.exe --explain build\Heterogeneous\Heterogeneous.olean Heterogeneous.add Init.Prelude=build\Heterogeneous\Init\Prelude.olean
echo %ERRORLEVEL%
```

预期退出码为 0。把定理名换成 `--all` 可看所有判断。样例保留了用于测试边界的声明，所以检查整个模块会返回 1。在 Linux 上可以用相同分片执行以下命令。

```sh
build/lean4/lean-v5-check --explain build/Heterogeneous/Heterogeneous.olean Heterogeneous.add Init.Prelude=build/Heterogeneous/Init/Prelude.olean
```

## 单元测试与全库结果

[测试脚本](heterogeneous.py)和[共享测试代码](record_tests.py)覆盖 13 条通过、3 条暂不支持的定理。对照实验包含 11 个错误证明、2 个等价替换和 25 次声明改动。错误证明必须被拒绝，等价替换仍须通过，损坏的声明不能放行相关证明。还会把临时文件恢复原样，再比较完整报告。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,541 条**，其中 Mathlib 6,554 条。比上一阶段新增 996 条，保留了之前通过的 9,545 条。暂不支持 575,263 条，拒绝 0 条。其中新增项包括 Lean SDK 107 条、Mathlib 880 条、batteries 9 条。之前的首次停止位置包含 `HAdd` 307 条、`HMul` 293 条、`HSMul` 141 条。找到对应声明后，仍要逐一核对实际证明。

[汇总表](LIBRARY_RESULTS.tsv)记录各库通过数和判定摘要。[单模块与指定导入](PROOF_RESULTS.tsv)使用的环境更小，同一条定理在不同环境中的结果不能相加。`unsupported` 表示检查器能力或资源范围不足，不能据此判断定理为假。

本次使用 [顺序输入](PACKED_LIBRARY.md)复查这 12,120 个模块。输入流的 SHA-256 为 `900bcf48437ea91d4797f9d68cbaff82cff7e31ee27774019b91a80c8db3122d`。带诊断的逐条结果 SHA-256 为 `2a296c3b61240164d4f64fa9d212ed78a423212235a0bdcd4931e05056b670ed`。
