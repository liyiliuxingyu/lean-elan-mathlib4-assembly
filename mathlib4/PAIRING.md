# Mathlib 的自然数配对与整数平方根

`mathlib-pairing` 用 x86-64 Linux 汇编实现 Mathlib4 v4.19.0 的 `Nat.pair`、`Nat.unpair` 和该版本使用的 Batteries `Nat.sqrt`。输入是无符号十进制整数，允许前导零。每个结果单独占一行。

| 命令 | 输出 |
| --- | --- |
| `pair A B` | 有序对的编码 |
| `unpair N` | 两个坐标，以空格分隔 |
| `sqrt N` | 整数平方根 `s = floor(√N)` |
| `sqrtrem N` | 以空格分隔的 `s r`，其中 `r = N − s²`。这个命令在求根的同时给出余数 |

```sh
make -C mathlib4
mathlib4/build/mathlib-pairing pair 42 13      # 1819
mathlib4/build/mathlib-pairing unpair 1819    # 42 13
mathlib4/build/mathlib-pairing sqrt 1819      # 42
mathlib4/build/mathlib-pairing sqrtrem 1819   # 42 55
mathlib4/build/mathlib-pairing pair 18446744073709551616 18446744073709551616
# 340282366920938463500268095579187314688
```

输入、中间结果和输出都用变长整数表示，每个存储单元保存八位十进制数。程序按输入长度分配空间，实际输入大小受 Linux 单个命令行参数长度和可用内存限制。各命令最坏情况下的计算时间均与输入位数的平方成正比，额外空间与输入位数成正比。可执行文件使用 Linux 系统调用分配内存和输出结果。

## 两个坐标怎样对应一个自然数

当 `a < b` 时，编码为 `b² + a`。当 `b ≤ a` 时，编码为 `a² + a + b`。因此从 `s²` 到 `(s+1)²−1` 的编码恰好对应较大坐标为 `s` 的所有有序对。解码时求出 `s = floor(√n)` 与 `r = n−s²`。若 `r < s`，返回 `(r,s)`，否则返回 `(s,r−s)`。[Mathlib v4.19.0 的函数定义](https://github.com/leanprover-community/mathlib4/blob/v4.19.0/Mathlib/Data/Nat/Pairing.lean#L33-L44)

汇编从高位到低位逐组开平方。对已读入的数值前缀 `P`，保持 `P = s² + r` 且 `0 ≤ r < 2s+1`。设 `B = 10000`，读入下一组八位十进制数字 `g` 后，取 `R = B²r + g`。求出满足 `(2Bs+x)x ≤ R` 的最大数字 `0 ≤ x < B`。由 `(Bs+x)²` 的展开式，新的整数平方根和余数分别为 `Bs+x` 和 `R−(2Bs+x)x`。开头几组使用二分搜索。根达到两个存储单元后，程序读取根与余数的高位，估计下一位数字的上界，再用完整整数乘积校正。上游依赖 Batteries 使用牛顿迭代计算 `Nat.sqrt`。[锁定版本的 Batteries 源码](https://github.com/leanprover-community/batteries/blob/f5d04a9c4973d401c8c92500711518f7c656f034/Batteries/Data/Nat/Basic.lean)

三个单参数命令共用 SysV 汇编函数 `mathlib_nat_sqrtrem`。四个参数依次为输入、根缓冲区、余数缓冲区和临时缓冲区，四块内存互不重叠。整数的第一个 64 位字为有效位组数 `k`，其后是按低位在前排列的 `k` 个 64 位字，基数为 100,000,000。零的位组数为零，非零输入的最高位组必须非零。三个缓冲区各分配一个头部和至少 `k+2` 个数据字即可。函数分别在 `rax` 和 `rdx` 返回根和余数的地址。总有 `s² ≤ N < (s+1)²`，因此余数在 `0` 到 `2s` 之间。余数为零表示输入是完全平方数。[Mathlib 的平方根界](https://github.com/leanprover-community/mathlib4/blob/v4.19.0/Mathlib/Data/Nat/Sqrt.lean)

## 核对汇编输出

基础测试覆盖 26 组配对三元组和 40 组平方根三元组，以及前导零、参数数量和非法数字。平方根样例包含完全平方数的前后邻居、八位十进制分组边界和超过 64 位的输入。

同一批 1,808 条命令分别与两种 Lean 参考程序逐字节对照。第一种用官方 Lean 4.19.0 执行从上游提取的定义，第二种直接导入 Mathlib v4.19.0 发布的 `Mathlib.Data.Nat.Pairing` 模块。其中 924 条为配对和解码，884 条为 `sqrt` 和 `sqrtrem`。参考程序使用 `Nat.sqrt N` 求根，再单独计算 `N − s*s`。另用 Python 的 `math.isqrt` 独立对照了 2,866 个不同输入的平方根和余数，其中最长输入由 131,071 个数字 9 组成。

```sh
make -C mathlib4 test-pairing
make -C mathlib4 test-pairing-lean LEAN=/path/to/lean-4.19.0/bin/lean
```

发布缓存提供了与自带参考定义相独立的检验。下列命令取出 Mathlib 编译器生成的 `Pairing.c` 和 Batteries 的 `Basic.c`，验证归档与源码的 SHA-256，原样编译这两个文件并链接官方 Lean 4.19.0 运行库。对汇编输出构成的 924 组 `(a,b,n)`，分别调用发布版本的 `Nat.pair` 验证 `n`、调用 `Nat.unpair` 验证两个坐标，共完成 1,848 次对照。

```sh
cache=$(mktemp -d)
for key in 836f4072582cbc3e 7e7ccbecb541d1d5; do
    curl -fLsS "https://lakecache.blob.core.windows.net/mathlib4/f/$key.ltar" -o "$cache/$key.ltar" || exit 1
done
make -C mathlib4 test-pairing-published \
    PAIRING_ARCHIVES="$cache" LEAN=/path/to/lean-4.19.0/bin/lean
```

本机安装 Mathlib v4.19.0 后，可在该项目可用的 Lean 搜索路径下运行 `test-pairing-mathlib`，直接导入 `Mathlib.Data.Nat.Pairing` 后执行同一批样例。上游模块给出了通用逆函数定理 `Nat.unpair_pair` 和 `Nat.pair_unpair`。本项目的测试验证汇编可执行文件在所列样例上的计算结果。
