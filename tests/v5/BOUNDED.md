# 第 99 阶段 · 带上界证明的记录

`Fin n` 含一个自然数 `val` 和一个 `val < n` 的证明。现在可以检查这一类两个字段相互依赖的记录，包括读出证明、重建记录和使用递归器。

[Bounded.lean](Bounded.lean) 把例子分成两类。`Same n` 记录 `val = n`，`Less n` 记录 `val < n`。两者都有一项参数和两个字段。第二个字段必须为命题，参数顺序是记录中的值在前、界在后。

[汇编读取器](../../lean4/cache-bound.inc)从声明中核对封闭数据类型、谓词、构造器和递归器。谓词可以带已核对的固定参数，如特化到 `Nat` 及其实例的比较。检查到的类型是 `R (n : D) : Type`，字段依次为 `x : D` 与 `h : F x n`。程序不会根据 `Fin` 这个名字直接接受记录。

[投影与 η 规则](../../lean4/core-product.inc)允许把值及其证明重新组合成原记录。若上界还含变量，同样要确认两边的参数一致。测试在构造器和分支中分别破坏谓词，并检查失败原因。交换参数、忽略上界或添加第三个字段暂不支持。

## 在 Windows 上复现

在仓库根目录运行。测试环境使用 Python 3.12、已编译的汇编检查器和 Lean 4.39 工具链副本，提交为 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。把示例路径改成工具链副本的位置。请为输出选择尚不存在的目录，临时目录放在工具链副本之外。

```bat
set "LEAN_COPY=D:\LeanCopy"
if not exist build\scratch mkdir build\scratch
python -B tests/v5/bounded.py build/windows/bin/lean-v5-check.exe --toolchain "%LEAN_COPY%" --scratch build/scratch --out build/Bounded
```

脚本在临时目录编译样例，清空子进程的 `PATH` 后调用汇编检查器。所有破坏性测试都在临时文件上进行。输出目录只保留原始分片、所需依赖、许可和测试结果。之后可以在仓库根目录单独验证一条证明。

```bat
build\windows\bin\lean-v5-check.exe --explain build\Bounded\Bounded.olean Bounded.value Init.Prelude=build\Bounded\Init\Prelude.olean
echo %ERRORLEVEL%
```

预期退出码为 0。把定理名换成 `--all` 可看所有判断。样例保留了用于测试边界的声明，所以检查整个模块会返回 1。在 Linux 上可以用相同分片执行以下命令。

```sh
build/lean4/lean-v5-check --explain build/Bounded/Bounded.olean Bounded.value Init.Prelude=build/Bounded/Init/Prelude.olean
```

## 单元测试与全库结果

[测试脚本](bounded.py)和[共享测试代码](record_tests.py)覆盖 22 条通过、6 条暂不支持的定理。对照实验包含 12 个错误证明、4 个等价替换和 22 次声明改动。错误证明必须被拒绝，等价替换仍须通过，损坏的声明不能放行相关证明。还会把临时文件恢复原样，再比较完整报告。

完整导入图中的 585,804 条定理，手写汇编检查器通过了 **10,876 条**，其中 Mathlib 6,724 条。比上一阶段新增 180 条，保留了之前通过的 10,696 条。暂不支持 574,928 条，拒绝 0 条。其中新增项包括 Lean SDK 57 条、Mathlib 85 条、batteries 38 条。新增通过的 180 条定理此前都首先停在 `Fin` 的声明。

[汇总表](LIBRARY_RESULTS.tsv)记录各库通过数和判定摘要。[单模块与指定导入](PROOF_RESULTS.tsv)使用的环境更小，同一条定理在不同环境中的结果不能相加。`unsupported` 表示检查器能力或资源范围不足，不能据此判断定理为假。

本次使用 [顺序输入](PACKED_LIBRARY.md)复查这 12,120 个模块。输入流的 SHA-256 为 `900bcf48437ea91d4797f9d68cbaff82cff7e31ee27774019b91a80c8db3122d`。带诊断的逐条结果 SHA-256 为 `447ecaaf38004ecc62cad91b0364783679440d4593af822432e5e47fb0b6db34`。
