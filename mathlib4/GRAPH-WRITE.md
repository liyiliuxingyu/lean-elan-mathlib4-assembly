# 证明图输出缓冲与实测

`mathlib_olean_dump_term` 将完成的 TSV 行合并写入 64 KiB 输出缓冲。缓冲放不下下一行时先写出已有内容，当前证明图结束时写出余量。单行超过 64 KiB 时，先写出缓冲，再直接写出该行现有的格式化区。每次调用新增的工作空间固定为 64 KiB 和 16 字节记账信息。

格式化区、输出缓冲和图遍历队列使用各自的范围。发现后续对象格式错误时，先写出已经完成的行，再返回原有格式错误。输出发生失败时返回 `-2`，已经部分写出的缓冲不从头重试。写入继续处理短写和 `EINTR`。所有新增空间随该次图导出使用的工作映射一起释放。

新增回归构造了 6,000 个节点及一个包含 70,000 个字符的名称，独立组装完整预期输出。测试覆盖多次缓冲写出、大行直写、末尾对象和字符串损坏时的完整前缀、管道输出及 `/dev/full`。图读取、字段解释和元数据现有测试也已通过。

```sh
make -C mathlib4 -f Makefile -f graph-write.mk \
    BUILD_DIR="$PWD/build/mathlib4" test-graph-write
```

真实缓存逐字节对照覆盖固定自然数模块清单中的全部 3,134 个定理图。80 个模块中 79 个包含定理，共输出 712,314 行、21,793,856 字节。按清单顺序连接的完整输出与第十一阶段相同，SHA-256 为 `ace3bae87a348304d2003f35c1ec94b2f195d8c49dd8f6efaa5b3ae7e78db6e1`。输出包括每个定理的分组行。

本页计时已更新为 Bash 5 内建的 `EPOCHREALTIME` 墙钟计时器。脚本在同一个 Bash 进程内读取起止时间，原始单位为整数微秒，表中除以 1,000 显示毫秒。中位数取十二个样本排序后的第六、第七个值的平均。全部数值由随附 shell 脚本重新实测。

2026 年 12 月 2 日在 Linux x86-64、AMD EPYC 7763 共享环境计时。基线为提交 `32d2e08` 的第十一阶段发布可执行文件。每个场景先比较两版完整输出，再分别预热一次，然后交替先后顺序做十二对计时，各版分别先运行六次。`taskset` 将脚本固定在同一个允许使用的 CPU，读入程序继承该亲和性，标准输出重定向至 `/dev/null`。计时包含进程启动、等待程序退出、缓存读取、查询、图遍历和输出，下载、构建、解包与索引准备在计时前完成。这些命令执行图导出及名称查询路径。

| 场景 | 查询数 | 基线中位数 | 新版中位数 | 基线 / 新版 |
| --- | --- | --- | --- | --- |
| pairing-direct | 140 | 9.5115 ms | 7.1225 ms | 1.34 |
| pairing-archive | 140 | 9.8060 ms | 7.6770 ms | 1.28 |
| init-direct | 398 | 44.4875 ms | 32.6130 ms | 1.36 |
| basic-lookup | 736 | 1.7235 ms | 1.7260 ms | 1.00 |

pairing-direct 与 pairing-archive 依次读取 Pairing 模块全部 35 个定理并重复四次，分别通过直接缓存和压缩归档入口读取。init-direct 依次读取 Init 模块全部 398 个定理。basic-lookup 名称查询对照使用 Basic 模块的 23 个定理名并重复 32 次。共享环境的负载影响绝对时间，原始微秒样本换算后的数值如下。

| 场景 | 轮次 | 基线 / ms | 新版 / ms |
| --- | --- | --- | --- |
| pairing-direct | 1 | 12.416 | 6.670 |
| pairing-direct | 2 | 9.349 | 9.599 |
| pairing-direct | 3 | 10.386 | 6.360 |
| pairing-direct | 4 | 8.768 | 6.215 |
| pairing-direct | 5 | 9.281 | 7.615 |
| pairing-direct | 6 | 9.646 | 6.279 |
| pairing-direct | 7 | 9.158 | 6.536 |
| pairing-direct | 8 | 8.670 | 11.623 |
| pairing-direct | 9 | 12.855 | 7.091 |
| pairing-direct | 10 | 9.853 | 7.154 |
| pairing-direct | 11 | 11.109 | 7.324 |
| pairing-direct | 12 | 9.377 | 9.505 |
| pairing-archive | 1 | 9.068 | 7.681 |
| pairing-archive | 2 | 9.832 | 7.335 |
| pairing-archive | 3 | 13.128 | 10.449 |
| pairing-archive | 4 | 10.527 | 10.741 |
| pairing-archive | 5 | 10.300 | 7.981 |
| pairing-archive | 6 | 10.478 | 7.673 |
| pairing-archive | 7 | 11.012 | 7.373 |
| pairing-archive | 8 | 9.722 | 7.623 |
| pairing-archive | 9 | 9.665 | 7.819 |
| pairing-archive | 10 | 9.780 | 7.840 |
| pairing-archive | 11 | 9.378 | 6.803 |
| pairing-archive | 12 | 9.315 | 6.634 |
| init-direct | 1 | 139.744 | 46.567 |
| init-direct | 2 | 46.426 | 38.581 |
| init-direct | 3 | 47.355 | 35.241 |
| init-direct | 4 | 49.432 | 37.151 |
| init-direct | 5 | 50.652 | 35.234 |
| init-direct | 6 | 42.870 | 28.132 |
| init-direct | 7 | 41.488 | 39.890 |
| init-direct | 8 | 41.905 | 27.960 |
| init-direct | 9 | 35.086 | 26.368 |
| init-direct | 10 | 44.697 | 28.331 |
| init-direct | 11 | 36.959 | 29.992 |
| init-direct | 12 | 44.278 | 29.976 |
| basic-lookup | 1 | 1.947 | 1.875 |
| basic-lookup | 2 | 1.776 | 1.443 |
| basic-lookup | 3 | 1.706 | 1.594 |
| basic-lookup | 4 | 1.863 | 1.340 |
| basic-lookup | 5 | 1.873 | 1.879 |
| basic-lookup | 6 | 1.309 | 1.444 |
| basic-lookup | 7 | 1.442 | 1.938 |
| basic-lookup | 8 | 1.532 | 1.688 |
| basic-lookup | 9 | 1.741 | 2.025 |
| basic-lookup | 10 | 1.257 | 1.764 |
| basic-lookup | 11 | 1.191 | 2.109 |
| basic-lookup | 12 | 1.833 | 1.457 |

| 场景 | 输出字节 | SHA-256 |
| --- | --- | --- |
| pairing-direct | 824508 | `a8bba4a371502bbb63de24ec83127e3f66d6abd2c76d8dc206ad6c2b54dba172` |
| pairing-archive | 824508 | `a8bba4a371502bbb63de24ec83127e3f66d6abd2c76d8dc206ad6c2b54dba172` |
| init-direct | 3063571 | `b0e909a28559bcede4cea0136644a7b9b23012f06a83264a897758a49d0edb2d` |
| basic-lookup | 23904 | `57f7a4901c4ed136f8b2695fa4ded3ab9af45f33d52d7279badc7b52eb0a1b4f` |

本次两个图读取入口的基线 SHA-256 分别为 `7a354ea214574c8b33f96a2f3730c3f2c348be39abaeb0749aa8729e6f7b085e` 和 `efa4ad1def041fd59baeae5bd713b0d64a2978dde6bd321ca2a820e58f63ae55`。测量时新增版分别为 `8c2c14fa3ebd188612d495e4e293fd8f1f88a518b7604e67c52ea32e81538006` 和 `99b7773d7db27bf26c7bcfe6d000fb1ca1f6ef565b4faf31862f89abd6a918f6`。这些哈希记录本次计时的构建，脚本结束时再次校验全部可执行文件。

以下命令从项目根目录复现。脚本校验三个归档的 SHA-256，从声明索引取得实际模块内的定理顺序并比较输出。原始微秒样本保存在 `samples.tsv`，毫秒中位数、输出字节数和哈希保存在 `summary.tsv`，计时器与 CPU 信息保存在 `benchmark.info`，可执行文件和输入归档的校验清单分别为 `binaries.sha256`、`inputs.sha256`。所需依赖为 Git、GNU Make、GNU Binutils、curl、Bash 5、GNU coreutils、awk 和 taskset。

```sh
bench_root=$(mktemp -d)
git worktree add --detach "$bench_root/stage11" 32d2e08
make -C "$bench_root/stage11/mathlib4" BUILD_DIR="$bench_root/stage11-bin" all
make -C mathlib4 BUILD_DIR="$PWD/build/mathlib4" all
mkdir "$bench_root/cache"
for archive in 836f4072582cbc3e a08e7228abb08c7d 9bd03678b95dd983; do
    curl -fLsS "https://lakecache.blob.core.windows.net/mathlib4/f/$archive.ltar" \
        -o "$bench_root/cache/$archive.ltar"
done
bash mathlib4/graph-write-bench.sh "$bench_root/stage11-bin" \
    "$PWD/build/mathlib4" "$bench_root/cache" "$bench_root/results"
```
