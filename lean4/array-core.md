# Lean 对象数组和列表转换

[汇编实现](array-core.s) 按 Lean 4.19.0 Linux x86-64 的 [运行时](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/object.cpp#L2441-L2505)、[头文件](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/include/lean/lean.h#L747-L900)、[List.toArrayImpl](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Data/List/ToArrayImpl.lean) 和 [Array.toListImpl](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Init/Data/Array/Basic.lean#L1431-L1434) 编写。

| 范围 | 入口 |
| --- | --- |
| 8 个固定版导出 | `lean_mk_array`、`lean_copy_expand_array`、`lean_array_push`、`lean_array_mk`、`lean_array_to_list`、`lean_list_to_array`、`lean_array_to_list_impl`、`l_List_toArrayAux___rarg` |
| 9 个底层内联操作的可调用版 | `lean_alloc_array` 和 `lean_array_` 前缀下的 `size`、`capacity`、`byte_size`、`data_byte_size`、`cptr`、`set_size`、`get_core`、`set_core` |
| 14 个高层内联操作的可调用版 | `lean_mk_empty_array`、`lean_mk_empty_array_with_capacity`、`lean_copy_array`、`lean_ensure_exclusive_array` 和 `lean_array_` 前缀下的 `get_size`、`sz`、`uget`、`fget`、`uset`、`fset`、`pop`、`uswap`、`fswap`、`swap` |

数组头占 24 字节，每个槽占 8 字节。独占数组有剩余空间时，`push` 原地追加。空间用尽时，容量增长到原容量加一的两倍。共享数组在写入前复制，原容量小于长度的两倍加一时同时扩容。独占数组搬迁时清空旧容器长度后再释放，避免重复释放槽内对象。转换列表时只为数组分配列表长度所需的容量，反向转换时每个 `List.cons` 计一次心跳。

调用方须遵守固定版头文件的类型、所有权及有效索引前提。`get_core` 借用结果，`uget` 与 `fget` 返回拥有的引用。`swap` 遇到越界或堆自然数索引时原样返回。这里未实现依赖通用异常处理的 `lean_array_get`、`lean_array_set` 和对应的 panic 入口，也未覆盖标量数组。对无法表示字节长度的容量，本实现会先报内存不足并终止，避免 64 位乘加回绕。该保护单独验证，未对官方运行时执行超大分配。

## 复验

在仓库根目录执行以下命令。

```sh
make test-array-core
make test-array-core-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

[静态测试](array-core-test.s) 直接链接汇编内存模块，检查 65,536 个元素逐次追加、共享列表往返、对象身份、引用计数、心跳、写时复制、持久对象及各组结束后的存活分配数。另用两个独立进程检查容量溢出与堆自然数长度的拒绝路径。

[差分驱动](array-core-oracle.c) 只用于测试。将 31 个汇编入口重命名后和官方共享库一起链接，分别运行官方函数及头文件内联实现、汇编实现。测试采用 30 种输入长度和 5 种所有权状态，检查容量、顺序、引用计数、别名、保留的原数组和心跳。实测 4,950 条记录逐字节一致，输出 3,647,957 字节，SHA-256 为 `10a0ead93570ab50356f8e35d8a6ec83327dbcbbef0a88c70a76bd0e697b8622`。多线程模式的用例检查负引用计数，未模拟线程竞争。
