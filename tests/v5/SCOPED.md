# 第 110 阶段 · 绑定环境中的类型推导

[汇编实现](../../lean4/core-open.inc) · [跨环境反例](../../lean4/core-open-test.inc) · [定理表](SCOPED.tsv) · [样例](Scoped.lean)

## 用三种环境检查同一种证明

在第 110 阶段的[离线样例包](EXAMPLES.md)里，先运行下面的命令。

```bat
set "LEAN_PATH=examples"
bin\lean-v5-check.exe --explain examples\Scoped.olean Scoped.four --lean-path
echo %ERRORLEVEL%
bin\lean-v5-check.exe --explain examples\Scoped.olean --all --lean-path
```

Linux 解压目录中的等效操作如下。

```sh
export LEAN_PATH=examples
bin/lean-v5-check --explain examples/Scoped.olean Scoped.four --lean-path
echo $?
bin/lean-v5-check --explain examples/Scoped.olean --all --lean-path
```

单条检查返回 0，整组检查返回 1。报告末行为 `module 11 9 2 0`，列以制表符分隔。11 条都已由固定版本 Lean 编译通过。其中两条还会耗尽汇编检查器的预算。

令 `P : Prop`、`p : P`、`f : P → P → P`，先得到 `f p p`，再把上一步的结果同时传给 `f` 的两个参数。重复十四次后，表达式树可能很大，实际共享的子项却很少。依次在 `P` 和 `p` 之间增加与结论无关的类型参数。

| 定理 | 从最内层到 P 所需的绑定数 | 上一版 | 本版 |
| --- | ---: | --- | --- |
| `Scoped.chain` | 3 | 超出预算 | 通过 |
| `Scoped.four` | 4 | 超出预算 | 通过 |
| `Scoped.farDeep` | 5 | 超出预算 | 超出预算 |

## 怎样避免在错误的环境中复用

每次调用编号内核检查器都创建独立的表。只有成功推导的类型可以存入，命中时仍要扣除本次访问。内核的检查上限保持在 100,000 次，定义相等、引用深度和导入可达性仍单独检查。

1. 通过表达式携带的松散变量范围计算直接用到的绑定前缀。最近的变量编号为 0。若第 `i` 个绑定的类型又需要 `m` 个外层变量，前缀至少需要 `i + 1 + m` 项。逐个扩展到依赖闭合，若超过四项就照常推导。
2. 用哈希低位选槽，命中要求表达式和前缀中每个类型都是原来的对象。只用栈地址、变量编号、相同的哈希或一部分绑定都不足以做这个决定。若递归过程已占用该槽，保留先完成的结果。
3. 推导出的类型也必须在保存的前缀范围内。表内为输入、推导类型和每个绑定类型保留引用。正常返回、拒绝和遇到限制都会释放引用。闭合表达式继续使用[独立的表](INFERRED.md)，最大容量由 64 增至 128，分两个 64 位占用位图管理。
4. 在求弱头范式时，若没有可执行的归约，且应用的函数头对象未变，直接保留原应用。这样后续检查仍能识别共享的子项。若函数头改变，照常构造新应用。

[反例](../../lean4/core-open-test.inc)在两套环境里放入同一棵 `f x`。内层三个绑定的类型对象完全相同，最外层的 `A` 分别属于 `Prop` 和 `Type`。两个投影在前一种环境中可由证明无关性判等，后一种环境中的应用必须拒绝。测试还检查同槽不同对象和引用释放。

## 复验

准备 Python 3.12 和固定 Lean 4.39 的独立副本。将 `CHECKER` 设为本版程序，将 `PREVIOUS` 设为第 109 阶段的程序。所有脚本在仓库根目录运行。

```bat
if not exist build\scratch mkdir build\scratch
python -B tests\v5\scoped.py "%CHECKER%" --toolchain "%LEAN_COPY%" --scratch build\scratch --previous "%PREVIOUS%"
python -B tests\v5\inferred.py "%CHECKER%" --scoped --lib "%LEAN_COPY%\lib\lean" --scratch build\scratch --previous "%PREVIOUS%"
```

第一条 Python 命令重新编译样例，替换 18 次证明体，恢复原文件后核对顺序输入的报告。第二条命令对每个新增名称启动独立进程，需要含 Mathlib 和依赖的库副本。移除 `--scoped` 并改用第 107 阶段作对照，可以复验之前的 431 条。

汇编 `core-check.s` 时可用 `--defsym KO_SLOTS=0` 关闭开放表，或用 `--defsym KC_SLOTS=0` 同时关闭两个表。非零槽数必须是二次幂，开放表最多 32 槽，封闭表最多 128 槽。默认值下该入口一次预留 3,952 字节。递归检查使用同一份表。

## 完整导入图

在 Lean 4.39 快照的 12,120 个模块中逐条对照 585,804 个定理名。保留第 109 阶段全部 13,169 条通过项，另通过 49 条，合计 13,218 条。其中 Mathlib 7,928 条。其余 572,586 条暂不支持，拒绝 0 条。

| 依次加入的改动 | 通过总数 | 本步增加 |
| --- | ---: | ---: |
| 第 109 阶段 | 13,169 | — |
| 为开放表达式保留依赖前缀 | 13,180 | 11 |
| 保留未改变的应用 | 13,181 | 1 |
| 封闭表扩到 128 槽 | 13,218 | 37 |

这三步使用同一组输入，每一步都保留上一步的全部通过项。[49 条新增定理](SCOPED.tsv)分布在 34 个模块中，之前均报告 `kernel-limit`。其中 Lean SDK 20 条、Mathlib 26 条、Batteries 3 条。单独按名称对照时，正式程序按原预算检查。另对照不使用上述两种推导表、访问上限改为 800,000 次的独立实验程序。两者逐条通过全部 49 条。第 109 阶段按名称复验均报告 `kernel-limit`。

[逐库结果](LIBRARY_RESULTS.tsv)和[单文件结果](PROOF_RESULTS.tsv)分别计数。单文件仍通过 97 条。六个 Init 模块共 662 条，单独检查通过 87 条，带导入通过 317 条。样例中的定理不计入库的统计。
