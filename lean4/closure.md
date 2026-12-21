# 闭包调用和惰性求值

[closure.s](closure.s) 按固定版 Lean 4.19.0 的[对象布局](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/include/lean/lean.h)、[应用规则](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/apply.cpp)和 [Thunk 实现](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/object.cpp)编写。汇编实现链接独立分配器。Linux 静态库为 `liblean-asm-standalone.a`。Windows 版的共享内核内部也用 System V AMD64 约定，Windows 系统调用和对外生成的 COFF 入口才采用 Win64 约定。不能将官方 Windows DLL 分配的对象或 Win64 回调直接传入该内核。

## 接口与所有权

| 入口 | 约定 |
| --- | --- |
| `lean_alloc_closure(fn, arity, fixed)` | 新建闭包。`arity` 在 1 到 65,535 之间。`fixed < arity`，由调用者填好捕获的对象槽。 |
| `lean_apply_1` 到 `lean_apply_16` | 参数为函数对象和相应个数的装箱参数，消费全部引用，返回一个自有引用。 |
| `lean_apply_n(f, n, args)` | `n > 0`。消费函数和数组中每个元素的引用，借用数组存储。 |
| `lean_apply_m(f, n, args)` | 批量入口，要求 `n > 16`。回调的传参方式由闭包总元数决定。 |
| `lean_thunk_get(t)`、`lean_thunk_get_core(t)` | 借用已初始化的 Thunk，返回惰性值持有的结果。调用者须保证 Thunk 仍然存活。 |
| `lean_thunk_get_own(t)` | 借用 Thunk，额外增加结果的引用。调用者可以在释放 Thunk 后继续使用结果。 |

参数不足时建立新的部分应用。独占闭包可以转移捕获的引用。其他闭包会保留自己的引用。参数凑齐后，元数不超过 16 的回调按常规寄存器和栈传参。更大的回调接收一个完整的对象指针数组，临时数组由分配器管理。多传的参数继续作用在返回值上，使用循环，栈深不随剩余参数数量增加。擦除证明对应的立即数会释放其余实参并返回原值。

`lean_mk_thunk` 保存一个接受 Unit 的函数。通过原子交换选出唯一的执行者，计算结果标记为可共享后才发布。其他读取者以 `pause` 等待。已求值的 `lean_thunk_pure` 直接提供保存的值。要求传入有效的独立运行时对象，且跨线程发布前先用 `lean_mark_mt` 标记。并发读者都退出后才能释放最后一个引用。自身递归等待、回调不返回、取消与任务调度均不在本次实现范围内。Windows 单进程心跳计数仍未做完整的线程局部移植。

## 验证

- [汇编自测](closure-test.s)运行全部 16 个固定入口、总元数 1 到 40 的 820 个切分、65,535 元的向量回调、65,535 次连续应用、独占与共享引用、释放未求值的 Thunk、重复读取已求值对象。每组结束核对活跃对象计数。构建测试另有五个预期失败的调用。
- [C 对照驱动](closure-oracle.c)只用于测试。按相同输入分别链接官方实现和汇编实现。3,600 行中，3,280 行对照参数顺序、引用计数和结果，64 行覆盖多余参数、擦除与纯值，256 行检查六个并发读者。每轮每个读者取得一次借用引用和 16 次自有引用。线程同步后断言只求值一次并且剩一个共享引用。

```sh
make -C linux test-closure
make -C linux test-closure-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

```powershell
python -B windows/build.py --tests
python -B windows/check.py
python -B windows/closure_check.py --lean419 C:\work\v419 --runs 3
```

Windows 对照需要含头文件的官方工具链副本和带 POSIX 线程的 MinGW GCC。Linux 对照需要 C 编译器和 pthread。两个便携包可单独执行 `bin/lean-runtime-check`（Windows 加 `.exe`），正常结束无输出且退出码为 0，无需这些开发工具。
