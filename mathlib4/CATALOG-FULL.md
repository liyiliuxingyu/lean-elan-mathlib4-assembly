# Mathlib v4.19.0 全库缓存对照

本次核对覆盖固定提交中的根模块 `Mathlib.lean` 及 `Mathlib/` 下的 6,305 个模块。Git 源码树的模块清单与该版本缓存工具所得的清单逐项相等。缓存清单通过 `Cache.Hashing.getHashMemo` 生成。归档标识取自缓存工具的 `hashMap`，每个模块对应一个不同的公开归档。[上游源码树](https://github.com/leanprover-community/mathlib4/tree/c44e0c8ee63ca166450922a373c7409c5d26b00b) · [模块、归档标识和 SHA-256](catalog-full-corpus.tsv)

| 核对对象 | 结果 |
| --- | ---: |
| 已取得的压缩归档 | 6,306 个，共 258,183,579 字节 |
| 从归档还原的 `.olean` | 6,306 个，共 4,219,377,520 字节 |
| 声明记录 | 790,502 条 |
| 跨归档索引中超出查询语法的记录 | 0 条 |
| 有定理的模块 | 6,049 个 |
| 定理记录 | 319,670 条 |

对每个模块，官方 `leantar 0.1.15` 解包得到的 `.olean` 和汇编 `mathlib-ltar --cat` 从归档指定成员导出的字节完全相同。对每个官方解包文件记录模块名、字节数、SHA-256，按模块名排序的 TSV 的 SHA-256 为 `6ff9109e02317c0d60940731653926176769062a0cc84be3251abc50832c4e7c`。

声明对照程序链接官方 Lean 4.19.0 动态库，使用 `lean_read_module_data` 枚举每个模块的声明名称和种类。名称按分量转义，能区分名称分隔点和分量本身的点。在本版本中，有 63 条定义用默认显示拼写查询时未命中。按名称分量转义后，790,502 次查询返回的名称、种类、来源均与预期一致。其中有 790,366 个不同名称；102 个定理名在不同模块重复出现，合计 136 条额外记录。查询按清单顺序建索引，同名声明返回首次出现的来源。规范化查询结果每行依次记录种类、查询名称、命中归档文件名，使用制表符分隔并以换行结束，SHA-256 为 `e5fe524a5946b8c1174b10b2672a0e34f5d499440f0c9b06cd2df918a627faef`。

`FULL_TERMS=1` 对每个含定理的模块分批执行 `mathlib-olean --terms` 和 `mathlib-ltar --terms`，输入分别为官方解包的原始文件和对应的压缩归档。并对在全库索引中优先命中该模块的定理，逐批核对 `mathlib-catalog terms` 的输出。逐归档共导出 319,670 条记录；跨归档索引覆盖全部 319,534 个不同的定理名。按规范查询名分组，跨归档输出与原始文件的导出逐字节一致，共 132,756,546 行、4,228,147,533 字节，行数包含定理名称分组行。这些入口共用本项目的表达式图导出器。这项对照检查读取路径和输出一致性。Lean 内核中的证明类型检查属于另一项验证。

## 单个已解包模块的流式查询

对清单中的每个模块，用 `mathlib-olean --stdin0 --lookup FILE.olean` 逐条查询官方 Lean 枚举的规范名称。6,306 个模块的 790,502 条声明全部匹配，49 个无声明模块的空输入均成功返回。按清单顺序连接各模块输出的种类和名称，共 50,279,222 字节，SHA-256 为 `fbb4b4970e59721c0b07d895259e2808d73b6cdb3487db7eb1efae989b1fc894`。下列全库测试会重新执行这项逐模块对照。

取 `Mathlib.CategoryTheory.Sums.Products` 的全部 5,260 个名称，按声明顺序将整组重复八次，得到 42,080 个请求、4,711,416 字节的 NUL 输入。基线提交 `81535d6` 通过 `xargs -0 -r -n 256` 启动 165 次查询。流式命令启动一次。两条命令的输出均与官方 Lean 枚举的种类和名称相同，共 5,106,880 字节，SHA-256 为 `77fe0aaa193545b797598968e268df190c3200b45f8462fa18d32843de5c06e0`。在 AMD EPYC 7763 的同一逻辑 CPU 上预热后计时，交替执行顺序，各运行六次，输出写入 `/dev/null`。墙钟中位数分别为 3.773 秒和 3.015 秒，耗时比为 1.25。

## 复现

在 Linux x86-64 上，从项目根目录执行。需要 GNU Make、Binutils、Bash、GNU Coreutils、GNU xargs、awk、C 链接驱动、curl、官方 Lean 4.19.0 和 leantar 0.1.15。

```sh
cache=$(mktemp -d)
awk -F '\t' '{print "url = \"https://lakecache.blob.core.windows.net/mathlib4/f/" $2 "\""; print "output = \"" $2 "\""}' \
    mathlib4/catalog-full-corpus.tsv > "$cache/download.conf"
(cd "$cache" && curl --parallel --parallel-max 16 --fail --silent --show-error --retry 2 --config download.conf)
make -C mathlib4 test-catalog-full-corpus FULL_CORPUS="$cache" FULL_JOBS=4 FULL_TERMS=1 \
    LEAN=/path/to/lean-4.19.0-linux/bin/lean LEANTAR=/path/to/leantar
```

`FULL_TERMS=0` 仍会逐个核对解包内容、索引和声明查询。测试在临时目录构建索引并按模块回收解包文件。可用以下两条命令独立核对模块清单。

```sh
git -C /path/to/mathlib4 ls-tree -r --name-only c44e0c8ee63ca166450922a373c7409c5d26b00b -- Mathlib.lean Mathlib \
    | sed -n 's!\.lean$!!p' | tr / . | LC_ALL=C sort > "$cache/source-modules"
cut -f1 mathlib4/catalog-full-corpus.tsv | cmp - "$cache/source-modules"
```
