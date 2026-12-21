# 独立运行时的 UTF-8 字符串

[string-core.s](string-core.s) 以 [Lean 4.19.0 的对象接口](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/include/lean/lean.h)和[字符串实现](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/runtime/object.cpp#L1819-L2289)为参照，提供 26 个汇编入口。它复用本项目的 [UTF-8 校验和编解码](utf8.s)、[字节散列](hash.s)、[独立内存管理](standalone-memory.md)和 [Nat 运算](nat-arith.md)。Linux 静态库和 Windows 产品的内部调用采用 System V AMD64 寄存器约定。不要混用宿主 DLL 的对象、分配器和本库的释放函数。

字符串头后依次保存已用字节数、容量和 Unicode 标量个数。前两者包含结尾的一个零字节。数据从偏移 32 开始，可以含内部零字节。例如 `A`、U+0000、`中`、`😀` 组成的字符串有 4 个标量、9 个内容字节，大小字段为 10。各字符的起始位置是 0、1、2、5，末尾位置是 9。位置参数使用 Lean Nat 包装的字节偏移。

| 操作 | 约定 |
| --- | --- |
| `lean_mk_string`、`lean_mk_string_from_bytes` | 前者以零结尾，后者带字节数。遇到坏字节及其连续的后续字节时生成一个 U+FFFD。`unchecked` 变体要求有效输入和正确的长度。 |
| `lean_string_push`、`lean_string_append`、`lean_string_utf8_set` | 消耗第一个参数，追加的第二个字符串为借用。只有引用计数为 1 才会原地写入。共享、跨线程及常驻对象均保留原值。传入的 Char 要求是有效标量。 |
| `lean_string_utf8_get`、`get_opt`、`get_bang` | 对越界及字符内部位置分别返回默认字符 A、none 或触发独立运行时错误。快速入口要求有效的字符边界。 |
| `lean_string_is_valid_pos`、`utf8_next`、`utf8_prev`、`utf8_extract` | 末尾是有效位置。截取区间左闭右开。起点位于字符内部则返回空串，终点位于字符内部则延伸到串尾。 |
| `lean_string_to_utf8`、`validate_utf8`、`from_utf8_unchecked` | 借用输入。按 ByteArray 的大小处理，排除字符串额外的终止字节。 |
| `lean_string_data`、`lean_string_mk` | 消耗输入，在字符串和字符链表之间迭代转换。 |
| `lean_string_eq_cold`、`lean_string_lt`、`lean_string_hash`、`lean_string_of_usize` | 比较完整内容字节，按无符号字节序排序。使用种子 11 计算散列。无符号 64 位整数可直接格式化为十进制。 |

两个边界有意单独处理。独立运行时在 `String.get!` 失败时向标准错误写入诊断并退出 1，不提供官方宿主可选择的 panic 处理方式。截取的参数若为堆上的大 Nat，4.19 的实现直接返回输入，独立版本返回同一对象并增加一个引用，保证调用方可独立释放结果。这个引用计数差异没有计入下述等价记录。

## 复测

随包的 `bin/lean-runtime-check` 默认测试闭包、惰性值和字符串。传 `strings` 仅测字符串。Windows 文件带 `.exe` 后缀。[自测](string-selftest.inc)不使用 C 运行时、外部文件或网络。构建测试还校验两个预期失败的调用。

```sh
make -C linux test-strings
make -C linux test-strings-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

```bat
python -B windows/build.py --tests
python -B windows/closure_check.py --lean419 C:\work\v419 --suite string --runs 3
```

[对照驱动](string-oracle.c)只参与测试。先对每组输入检查内容、标量个数、字节边界、共享对象和回收状态，再输出结果及其摘要供逐行比较。空输入、256 个单字节输入、65,536 个双字节输入和 4,096 组伪随机输入共 69,889 行。另有 512 组 Unicode 编辑及一组大数位置和长链表测试，总计 70,402 行。Windows 使用官方 4.19.0 运行库作为对照，Linux 虚拟机在自己的汇编库上运行同一驱动，与这份参考输出比较。LF 记录的 SHA-256 为 `62b92a5119ec5067fbc8120684347b749df743969eff0b1738d1453e1e586407`。
