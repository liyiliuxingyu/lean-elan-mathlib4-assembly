# 从缓存生成可复验的经典命题证明

在 Linux x86-64 上，以下三种输入都可交给汇编程序。选取一个名称时，成功输出一份只导入 `Init` 的 Lean 源文件，定理名固定为 `cacheCertificate`。例如，皮尔士律的类型是 `∀ P Q : Prop, ((P → Q) → P) → P`。

```sh
build/mathlib4/mathlib-catalog certify-prop mathlib.idx peirce > Peirce.lean
lean -o Peirce.olean Peirce.lean
```

同一模块的原始文件用 `mathlib-olean --certify-prop Basic.olean peirce`；压缩归档用 `mathlib-ltar --certify-prop Basic.ltar peirce`。这里的模块是 `Mathlib.Logic.Basic`，实际缓存文件名可通过索引查询。三个入口给出相同字节。未命中、公式不恒真、语法或生成预算超限时，退出码为 1，标准输出为空。名称非法、输入不是定理、I/O 或分配失败时返回 2。

## 生成方法

程序读取声明类型，复用有界命题判定器的语法树，按作用域给每个命题变量分配唯一名称。命题为真时生成该命题的证明，为假时生成其否定的证明。例如，证明合取时生成 `And.intro` 及两项子证明；反驳合取时取出为假的分量。对一个为真的全称命题，引入变量后用 `Classical.byCases` 分别生成两个分支。如果变量在量词体中没有自由出现，程序直接引入一个未使用的参数并只构造一次子证明。反驳全称命题时，程序从真值表中选择反例，把全称假设应用于 `True` 或 `False`，再用该分支的否定证明推出矛盾。

输出包含显式证明项，构造过程由汇编完成。复验依赖官方 Lean 的 `Init` 和其中的经典逻辑。生成的证明可以与归档中保存的原证明不同。声明的绑定变量名、隐式参数标志也可能以等价的显式形式呈现，因此对照工具会读取编译后的证明值，直接使用缓存定理的原始类型和宇宙参数，再向官方内核提交一个新定理。

判定和证明生成各有独立预算。生成阶段允许额外 4,000,000 次求值节点访问，完整源码最多 1 MiB。在有界缓冲区内完成构造后才写标准输出；写入设备故障可能只传出一部分。量词较多时，真值判定可以成功，而展开各个分支的证明超出大小限制。[判定语法及资源限制](PROP-DECIDE.md)

## 实测与复现

固定全库中的 59 条 `classical-tautology` 均从三个输入入口生成了相同的 Lean 文件。在只导入 `Init` 的官方 Lean 4.19.0 环境中，以原声明类型逐条重新检查，59 份新证明全部通过。第二十阶段与存储证明重放有 [3 条重合](REPLAY.md)。额外测试覆盖全称命题的真、假反例，命题变量的嵌套作用域，证明文件大小上限，以及把正确证明交给另一个命题时内核的拒绝行为。

```sh
make -C mathlib4 test-certify-kernel LEAN=/path/to/lean-4.19.0-linux/bin/lean
make -C mathlib4 test-certify-corpus LEAN=/path/to/lean-4.19.0-linux/bin/lean \
    MATHLIB_OLEAN_ROOT=/path/to/raw-modules FULL_CORPUS=/path/to/ltar \
    MATHLIB_INDEX=/path/to/mathlib.idx
```

[证明生成汇编](prop_certificate.inc) · [独立内核复核](certify-kernel-test.sh)
