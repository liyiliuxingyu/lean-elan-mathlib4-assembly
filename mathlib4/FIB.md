# Fibonacci 的汇编计算与对照

`mathlib-pairing fib N` 输出 `Nat.fastFib N`。`fibpair N` 输出 `Nat.fastFibAux N` 的两个分量，以一个空格分隔，即 `F(N) F(N+1)`。两种结果均以换行结束。基准定义来自 Mathlib4 v4.19.0 的固定提交 `c44e0c8ee63ca166450922a373c7409c5d26b00b`。[上游实现](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/Mathlib/Data/Nat/Fib/Basic.lean#L172-L183)

```sh
build/mathlib4/mathlib-pairing fib 100
build/mathlib4/mathlib-pairing fibpair 100
```

以上命令分别输出 `354224848179261915075` 和 `354224848179261915075 573147844013817084101`。

结果以任意精度自然数保存，已验证的值包含超过 UInt64 范围的 F(94) 和具有 209 位十进制数字的 F(1000)。索引使用 UInt64。输入须为非空的无符号十进制数字串，允许前导零。索引解析溢出、工作区大小算术溢出、内存映射失败和输出失败均以状态 `2` 结束并输出诊断。计算所用内存与索引增长，六个工作槽各占 `8 × (floor(N/24) + 5)` 字节。能解析成 UInt64 的索引仍可能在工作区计算或映射阶段被拒绝。

从根目录运行普通测试，或在 Mathlib4 缓存已进入 `LEAN_PATH` 的环境中运行官方对照。

```sh
make -C mathlib4 test-fib
make -C mathlib4 test-fib-mathlib LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

`fib-test.mk` 包含 40 组通过线性递推独立生成的固定结果，每组检查两个命令的完整输出。样本覆盖零与一、UInt64 结果边界、十进制多字分组进位和 F(1000)。另检查 20,000 个前导零、无效字符与参数个数、UInt64 索引溢出、工作区大小溢出及 `/dev/full`。在支持 `ulimit -v` 的 shell 上，测试把虚拟内存上限设为 16 MiB，再给出需要约 24 MB 工作区的合法索引 12,000,000，验证映射失败会立即返回。

`fib-oracle.sh` 临时生成只导入 `Mathlib.Data.Nat.Fib.Basic` 的 Lean 程序，直接调用缓存中的 `Nat.fastFib` 与 `Nat.fastFibAux`。脚本检查 Lean 提交及解析到的原始缓存 SHA-256。缓存来源为固定完整清单中的 `2e6226ce9c42c2e5.ltar`，压缩包 SHA-256 为 `7f96222c5da25f0390db68c12de17822fa24e2c971afabb2582deaa5961fd8ae`，对应原始模块 SHA-256 为 `f0a6e063f828e3ee79232d1222b5da650f252cf01c5f94a6891c0c4afeb2d083`。

676 条官方对照全部通过，样本包含 0 到 256 的连续索引、二进制幂相邻值、固定种子分布的索引、前导零和最大索引 20,000。这项测试核对实际 Mathlib 定义的计算值，覆盖的最大结果为数千位十进制整数。更大的可解析索引未进行耗时计算测试。
