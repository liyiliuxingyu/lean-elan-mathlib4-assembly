# 自然数的二进制置位索引

`mathlib-pairing bitindices N` 计算 Mathlib4 v4.19.0 的 `Nat.bitIndices N`。从最低位开始按 0 编号，输出所有值为 1 的位号，从小到大排列。列表使用方括号，相邻位号之间有一个逗号和一个空格，行末有换行符。输入是非空的无符号十进制数字串，允许前导零。[固定提交中的定义](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/Mathlib/Data/Nat/BitIndices.lean#L32-L46)

| 命令 | 输出 |
| --- | --- |
| `bitindices 0` | `[]` |
| `bitindices 00037` | `[0, 2, 5]` |
| `bitindices 18446744073709551617` | `[0, 64]` |

汇编沿用配对命令的变长整数格式。每个存储单元保存八位十进制数字。每轮对整个整数除以 2³²，余数给出下一组 32 个二进制位。程序逐一访问余数中最低的置位，把组内位号加上此前处理过的位数，再处理商。输入范围受 Linux 命令行参数长度与可用内存约束。

SysV 函数 `mathlib_nat_bit_indices` 的三个参数依次是输入、除法工作区和结果数组，三者互不重叠。设输入的有效十进制组数为 `k`，工作区需要 `k+1` 个 64 位字，结果数组至多需要 `27k` 个字，因为 10⁸ 小于 2²⁷。函数在 `rax` 中返回实际结果项数。每一项是一个 64 位无符号位号。

## 复验

在仓库根目录运行以下命令。官方对照需要将发布版本的 Mathlib 及依赖的缓存目录加入 `LEAN_PATH`。

```sh
make -C mathlib4 test-bit-indices
make -C mathlib4 test-bit-indices-mathlib LEAN=/path/to/lean-4.19.0-linux/bin/lean
make -C mathlib4 test-bit-indices-published LEAN=/path/to/lean-4.19.0-linux/bin/lean \
    BIT_INDICES_ARCHIVE=/path/to/be5cf4ecaba54e1a.ltar
```

普通测试逐字节检查 22 个输出，包括全零、前导零、十进制分组边界、超过 64 位的稀疏整数和 128 个连续置位。另检查 12 种非法调用及输出到 `/dev/full` 时的错误状态。

官方对照脚本检查 Lean 的提交和 `Mathlib.Data.Nat.BitIndices.olean` 的 SHA-256，再导入该模块，直接调用 `Nat.bitIndices` 生成预期结果。653 个用例覆盖从 0 到 511 的所有整数、直到 2²⁰⁴⁸ 的幂及相关的稠密和稀疏输入、固定生成的混合位样例和前导零。发布归档为 `be5cf4ecaba54e1a.ltar`，模块 SHA-256 为 `c5f17a6ae0246dc0c34ce1080dd3750137300a453cb4b5275f2314222a2eb67c`。[发布归档清单](catalog-full-corpus.tsv)

只有发布归档和官方 Lean 时，可运行 `test-bit-indices-published`。它校验归档及其中 `BitIndices.c` 的 SHA-256，链接 Lean 运行库，用相同的 653 个输入核对原生函数 `l_Nat_bitIndices`。开发时还直接对照了该函数的 1,328 个输出，包括从 0 到 1,023 的所有整数、256 个混合位输入，以及最高到 2⁴⁰⁹⁶ 的 16 组幂及其邻居。

另用 Python 大整数的独立位运算逐字节核对了 386 个输出。其中，131,071 个十进制数字 9 组成的输入有 283,193 个置位，输出为 2,154,435 字节。2⁴³⁵⁴⁰⁰ 的输出为 `[435400]`。
