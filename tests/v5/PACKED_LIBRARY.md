# 用一个二进制流复查 Lean 4.39 模块

在机械硬盘上反复打开数万个分片需要很多次随机读取。可以先用汇编程序收集依赖，再把模块原始字节顺序送给另一份检查器。生成端需要本地缓存，接收端只需要 `lean-v5-check` 和这个流。每次接收都会重建导入图并重新检查证明。流内没有预先算好的定理结论。

## Windows x64

在含有 `examples\v5` 的便携版根目录打开 **cmd**，执行以下命令。先创建新目录，以免改写过去的结果。若 `mkdir` 失败，请选用一个未占用的目录名。下面的输入和输出都需要保持原始字节。

```bat
mkdir TestStream
set "LEAN_PATH=examples\v5"
bin\lean-v5-check.exe --library --lean-path < examples\v5\modules.nul > TestStream\direct.tsv
bin\lean-v5-check.exe --pack-library --lean-path < examples\v5\modules.nul > TestStream\modules.bin
set "LEAN_PATH="
bin\lean-v5-check.exe --packed-library < TestStream\modules.bin > TestStream\again.tsv
fc /b TestStream\direct.tsv TestStream\again.tsv
fc /b examples\v5\library.tsv TestStream\again.tsv
```

这份样例的两个检查进程应返回 0。两次 `fc /b` 均应报告文件相同。便携版的 `Win7-Test.cmd` 还会把模块名清单误作二进制流输入，验证程序拒绝后没有留下证明报告。

## Linux x86-64

在带有同一套样例的包内执行。例子只请求 `RelationForward`，写入端也会收集它导入的模块。给两种检查选项都加上 `--explain` 后，诊断列应逐字节相同。

```sh
dir=$(mktemp -d) || exit 1
printf 'RelationForward\000' > "$dir/names"
LEAN_PATH=examples/v5 bin/lean-v5-check --pack-library --lean-path \
    < "$dir/names" > "$dir/modules.bin" || exit 1
LEAN_PATH=examples/v5 bin/lean-v5-check --explain --library --lean-path \
    < "$dir/names" > "$dir/direct.tsv"
direct=$?
LEAN_PATH= bin/lean-v5-check --explain --packed-library \
    < "$dir/modules.bin" > "$dir/again.tsv"
again=$?
test "$again" = "$direct" && test "$again" -le 1 &&
    cmp "$dir/direct.tsv" "$dir/again.tsv"
```

`--pack-library` 成功只表示模块和依赖已读入并封装，输出是二进制，不能与诊断文字混在一起。生成端返回非零时应弃用该次输出。接收端和 `--library` 使用相同的定理报告和汇总语义，完整输入仍可能返回 1。非法流、用法错误或 I/O 失败返回 2。若使用管道，应同时检查两端的退出状态。

## 文件格式

[汇编读写实现](../../lean4/cache-library-io.inc)与常规路径共用[区域解析](../../mathlib4/v5_regions.inc)、[导入图验证](../../lean4/cache-dag.inc)及定理检查逻辑。所有长度和计数均为小端无符号 64 位数。字节序列后没有额外终止符或对齐填充。

| 顺序 | 写入内容 | 约束 |
| --- | --- | --- |
| 1 | 八个 ASCII 字节 `L4LIBV01` | 格式标识 |
| 2 | 请求模块数、模块总数 | 1 ≤ 请求数 ≤ 总数 ≤ 16,384 |
| 3 | 名字字节数、分片数、名字字节 | 1 至 248 字节的 UTF-8 点分模块名。分片数为 1 或 3 |
| 4 | 各分片的字节数和原始内容 | `.olean`，若为三片则依次追加 `.olean.server` 和 `.olean.private` |
| 5 | 重复第 3、4 步直至总数满足 | 末尾必须是 EOF |

前面的请求模块按输入清单排序，只有这些模块出现在输出中。其余模块必须是从这些根可达的依赖。读入时不把流中的名字当成本机文件名，也不会用 `LEAN_PATH` 补洞。重复名、缺少依赖、导入环、无关模块、截断和额外字节都不能通过。分片长度至少 112 字节，按 8 字节对齐，每片上限 256 MiB，分片内容之和上限 8 GiB。读取完整图还需要索引和运行时内存。

使用已核实来源的分片，保留授权文件。格式中的区域检查和闭包检查无法确认文件来源。分发时另存整个流的 SHA-256。两个平台应使用同一快照和一致的模块顺序。

## 验证

[回归脚本](packed.py)覆盖单片和三片、共享依赖、跨位图边界的传递依赖、错误编码、错误片长、额外模块、缺片、短读、输出失败和导入隔离。在源码仓库运行以下命令。

```sh
python3 -B tests/v5/packed.py build/lean4/lean-v5-check
```

在 Windows 上用 `python -B tests\v5\packed.py build\windows\bin\lean-v5-check.exe`。可用 `--limited` 传入另一个把 `PACK_MAX_BYTES` 改为单片样例大小的测试构建，核对恰好达到限制和超限的区别。完整快照的对照方法见[定理检查说明](proofs.md)。
