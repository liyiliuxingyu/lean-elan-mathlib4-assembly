# 独立 Nat 算术

[nat-arith.s](nat-arith.s) 与 [standalone-memory.s](standalone-memory.s) 一起构建，产品只用 Linux x86-64 汇编。数值语义和对象布局以 Lean 4.19.0 的 [lean.h](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/include/lean/lean.h) 与 [object.cpp](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/object.cpp) 为准。比较操作见 [Nat 比较](NAT-COMPARE.md)。

## 入口与所有权

共提供 44 个可调用符号。通过固定版 `libleanshared.so` 的动态符号表核对了其中 31 个发行版导出，其余 13 个是固定版头文件内联函数的可调用汇编形式。表中的花括号表示逐项展开。

| 类别 | 入口 |
| --- | --- |
| 运行时导出 17 个 | `lean_big_{usize,uint64}_to_nat`、`lean_nat_big_{succ,add,sub,mul,div,mod,land,lor,xor}`、`lean_nat_{overflow_mul,shiftl,shiftr,pow,gcd,log2}` |
| 装箱导出 14 个 | `l_Nat_{add,sub,mul,div,mod,pred,land,lor,xor,shiftLeft,shiftRight,pow,gcd,log2}___boxed` |
| 头文件内联入口 13 个 | `lean_{unsigned,usize,uint64}_to_nat`、`lean_nat_{succ,pred,add,sub,mul,div,mod,land,lor,lxor}` |

普通算术借用规范化的非负 Nat。输入为立即数或带正有效长度的堆对象。大整数二元入口要求至少一个堆输入，`lean_nat_big_succ` 要求堆输入。转换和 `lean_nat_overflow_mul` 接收未装箱的机器整数。装箱入口消费引用，二元函数先释放右操作数。堆 Nat 对零取余时，结果与被除数共享对象并取得自己的引用。

立即数范围为 0 到 2⁶³−1。堆结果使用 24 字节的 LeanMPZ 对象，偏移 8 和 12 分别保存 32 位容量和有效字数，偏移 16 指向按低位在前排列的 64 位字数组。头部和字数组都由独立分配器管理，必须由配套的析构路径释放。禁止在独立分配器和官方 GMP 分配器之间混用拥有的对象。结果的预留容量可以与 GMP 不同。

## 算法

- 加减法逐字传递进位和借位。差小于零时返回零。乘法使用 64 位字的逐行乘积和 128 位中间结果。
- 除数为一个字时直接用硬件除法。更长的除数使用恢复余数法，逐位计算商。除零返回零，对零取余返回原数。
- 左右移分成整字移位与字内移位。左移零先返回零。其他左移和幂运算若指数大于 2³²−1，则进入对应的运行时错误路径。超过该范围的右移在结果必为零时直接返回零。
- 幂运算按指数位从高至低做平方和乘法，最大公约数使用欧几里得算法。内部临时大数不计 Lean 心跳，只有新建的堆结果增加一次心跳。位运算、除法和减法在结果缩小时去掉高位零并按需转换回立即数。

## 复验

```sh
make test-nat-arith
make test-nat-arith-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

离线测试由 [Python 生成器](nat-arith-test.py) 用整数运算给出期望值，汇编驱动与产品对象静态链接，不装载 libc、GMP 或官方 Lean。每个向量检查数值、规范化长度、对象头、输入引用计数和心跳增量。每次释放结果后检查独立分配器的活动块数回到零。另测两个拥有引用指向同一对象时的最后释放，以及左移、幂各两种超大指数的拒绝路径。

官方对照使用同一组向量和汇编驱动，单独链接固定版动态库。仅 [nat-arith-reference.c](nat-arith-reference.c) 负责把官方头文件的内联函数暴露给此测试。两边都通过了 37,149 个向量和最后引用释放测试。向量包含 13,812 次运行时导出、14,171 次装箱导出和 9,166 次内联入口调用。样本涵盖立即数与堆边界、同对象双参数、除零、跨多个字的进位与借位、固定种子的混合长度输入和超过 4 KiB 的字数组。四个拒绝样本单独在独立版执行。

测试不覆盖损坏或负数对象、真实内存耗尽、全部多线程调度或可能需要数百 MiB 的极限移位。此组还未实现字符串解析、一般有符号整数、GMP 外部互操作，未测与 GMP 的性能差距。
