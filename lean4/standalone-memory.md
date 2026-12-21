# 独立分配器与 Lean 对象生命周期

[standalone-memory.s](standalone-memory.s) 面向 Linux x86-64，按 Lean 4.19.0 的 [对象布局](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/include/lean/lean.h)、[引用计数](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/object.cpp) 和 [心跳接口](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/alloc.cpp) 编写。产品对象只调用本模块内的汇编及 Linux 系统调用。

**所有权边界**　使用 `liblean-asm-standalone.a` 时，所有参与回收和标记的堆对象及大整数的独立 limb 区都必须由同一分配器创建。禁止把官方运行时或其他分配器分配的对象交给它回收。立即数和引用计数为 0 的只读常量可直接引用。与官方运行时混合链接时使用另一份 `liblean-asm-runtime.a`，其中没有此分配器。

## 分配与回收

| 入口或操作 | 语义 |
| --- | --- |
| `mi_malloc_small`、`lean_alloc_object` | 返回 16 字节对齐的存储。前者在失败时返回空指针，后者把对象头中的大小字段清零，分配失败时输出诊断并退出。两者均不增加心跳。 |
| `lean_alloc_small_object`、`lean_alloc_ctor` | 按 8 字节对齐并记录对象大小，每次增加一次心跳。构造器含不足一个字的标量尾部时清零最后一个字。 |
| `lean_alloc_closure`、`lean_alloc_external`、`lean_mk_thunk`、`lean_thunk_pure` | 分配小对象并写入类型、闭包参数数目或指针字段。调用者需填入各已捕获参数。 |
| `lean_alloc_sarray`、`lean_alloc_string` | 检查容量计算是否溢出，分配未填充的数据区，记录元素数与容量。字符串还记录字符数。 |
| `lean_object_byte_size`、`lean_object_data_byte_size` | 数组及字符串分别按容量和已用长度计字节数。小对象取头部记录的大小。 |
| `lean_inc`、`lean_inc_n`、`lean_dec` 和对应的 `ref`、`cold` 入口 | 跳过立即数和常驻对象。正计数表示单线程所有权，负计数使用原子加减。最后一次释放触发迭代销毁。 |
| `lean_mark_mt`、`lean_mark_persistent` | 在发布对象图之前，把可达对象的正计数置负，或把非零计数置零。先标记再入队，重复引用和环不会重复入队。 |
| `lean_free_object`、`asm_free_object` | 前者只销毁本对象的存储及自有大整数 limb，后者只释放一个原始块。释放拥有子对象的常规引用应调用 `lean_dec`。 |
| `asm_live_objects` | 返回当前尚未归还的原始块数，包含独立 limb 存储。用于检查所有权平衡。 |

分配器用 `mmap` 和 `munmap` 管理内存。16 至 4,096 字节共 9 档，每档按 2 的幂分配，使用 64 KiB 的分块，最多留一个完全空闲的分块以供复用。大请求单独映射。分块链表由自旋锁保护。每块对象前另有 16 字节私有信息，分别存放所属分块或映射长度、空闲链表或待处理链表指针。对象头的 Lean 字段偏移保持不变。该实现只提供项目所需的 `mi_malloc_small` 调用约定，未移植 mimalloc 的其他接口或分配策略。

标记和销毁共用一个迭代遍历器。它处理普通构造器、闭包、对象数组、标量数组、字符串、大整数、Thunk、Ref 和外部对象。外部对象通过注册的遍历与析构回调处理。数组只访问已初始化槽。栈空间不随构造器链的深度增加。标记必须在调用者拥有安全访问权时执行。引用计数无法自动回收环。任务、Promise、保留标记和结构数组的最终释放或遍历会报告未支持的对象类型。[闭包调用和 Thunk 求值](closure.md)使用相同的分配和引用规则。任务调度和循环垃圾回收仍待实现。

## 心跳和错误处理

`lean_inc_heartbeat`、`lean_get_heartbeat` 及 `lean::get_num_heartbeats`、`lean::set_heartbeats`、`lean::add_heartbeats` 共用 64 位计数器。启动时第一次访问用 `arch_prctl` 查询 FS 基址。带常规 ELF TLS 的可执行文件使用线程局部计数。直接用 `ld` 链接且没有 TLS 初始化的单线程程序使用独立计数。尚不支持自行创建线程且未建立 ELF TLS 的并发程序，也不允许运行中切换这两种启动方式。

`lean_internal_panic` 及内存耗尽、不可达分支、引用计数溢出入口把错误写入标准错误，调用 `exit_group(1)`。未接入上游的可选中止和回溯策略。模块假定对象本身满足 ABI 前提，不充当不可信归档的校验器。

## 复验

```sh
make test-standalone-memory
make test-standalone-memory-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

[静态汇编测试](standalone-memory-test.s) 检查最终 ELF 没有未定义符号。将栈限制为 256 KiB 后，构造、发布并销毁 200,000 个节点，验证心跳与存活块数。还检查分配档位、共享子图、常驻循环图、闭包、外部对象回调、MPZ 释放，以及分配长度、标量数组容量、字符串容量、闭包参数、构造器布局和未支持对象标记这六类错误。

[C 对照程序](standalone-memory-oracle.c) 仅用于测试。使用同一版本的 Lean 头文件，分别链接官方共享库和本模块。后者使用 C 测试驱动和系统线程库，无需链接 Lean 共享库。1,024 组对象图比较布局、字段、容量、引用计数和心跳。6 个线程各创建并释放 12,000 个同时持有三个共享引用的构造器，检查线程心跳互不影响、共同持有的外部对象只析构一次、最后没有遗留存活块。两次输出共同比较 1,030 行，SHA-256 为 `0415519a9f4fe9b1476dc414f1c94d7c0256f6ee74c8a5df9982a2b239c0eb32`。

官方对照中单个小对象的请求限制在 1,024 字节以内。独立测试另行覆盖超过该范围的构造器和普通内存分配。以上测试没有验证全部上游运行时及所有并发交错。
