# 自然数对数

`mathlib-pairing log B N` 和 `mathlib-pairing clog B N` 分别计算 Mathlib v4.19.0 的 `Nat.log B N` 和 `Nat.clog B N`。两个参数都接受任意长度的十进制自然数和前导零，长度受 Linux 命令行参数与可用内存限制。[固定版本定义](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/Mathlib/Data/Nat/Log.lean)

| 输入 | `log` | `clog` |
| --- | --- | --- |
| `B ≤ 1` 或 `N ≤ 1` | 0 | 0 |
| `N = B^k`，其中 `B ≥ 2` | `k` | `k` |
| `B^k < N < B^(k+1)`，其中 `B ≥ 2` | `k` | `k+1` |

```sh
build/mathlib4/mathlib-pairing log  3 59049  # 10
build/mathlib4/mathlib-pairing clog 3 59050  # 11
build/mathlib4/mathlib-pairing log 18446744073709551616 340282366920938463463374607431768211456  # 2
```

实现用整数乘法计算并保存不超过 `N` 的 `B, B², B⁴, …`。从最大的幂开始，依次尝试乘入较小的幂。乘积不超过 `N` 时，保留乘积并置上相应的指数位。最终乘积是满足 `B^k ≤ N` 的最大整次幂，可以直接判断是否需要向上取整。

SysV 函数 `mathlib_nat_log_bounds` 通过 `rdi`、`rsi` 接收现有基数为 10⁸ 的两个自然数，通过 `rdx` 接收独立的工作区。若第二个参数有 `L` 个有效数位组，分配 `8L+258` 个 64 位字即可。`rax`、`rdx` 依次返回向下和向上取整的指数。两个乘积缓冲区各占 `2L+1` 个字。设第 `i` 个幂占 `dᵢ` 组，取基数 $R=10^8$，则 $d_i=\lfloor 2^i\log_R B\rfloor+1$。逐次平方最多使用 64 层，因为可寻址的输入在基数 2 下的指数也可装入一个 64 位字。所有已保存幂及至多一次未通过比较的平方，连同长度和回溯指针，都能容纳在剩余的 `4L+256` 个字中。

## 对照测试

默认测试用 Python 的任意精度整数除法核对 743 组参数的两个结果，包括底数 0 与 1、超过 64 位的底数、完全幂的两个相邻整数及前导零。发布缓存测试从 `973853bd1af5e2a3.ltar` 提取固定版本 Mathlib 生成的 `Log.c`，验证归档和成员的 SHA-256，链接 Lean v4.19.0 运行库并调用 `l_Nat_log` 和 `l_Nat_clog`。1,486 个结果与两种对照计算均相同。另以 `B = 10^65535`、`N = B²−1, B², B²+1` 检验了六个命令输出，其中最大参数有 131,071 位十进制数字。

```sh
make -C mathlib4 test-nat-log
curl -fLsS 'https://lakecache.blob.core.windows.net/mathlib4/f/973853bd1af5e2a3.ltar' \
    -o /tmp/973853bd1af5e2a3.ltar
make -C mathlib4 test-nat-log-published \
    LEAN=/path/to/lean-4.19.0-linux/bin/lean \
    NAT_LOG_ARCHIVE=/tmp/973853bd1af5e2a3.ltar
```
