# 按导入关系选择 Mathlib v4.19.0 缓存

`Mathlib.Tactic.DeclarationNames` 只需恢复三个缓存模块。其他直接导入来自官方工具链。测试在仅提供这三个压缩归档的目录中运行，官方 Lean 从还原的 1,857,640 字节 `.olean` 文件中导入该模块，检查 `Mathlib.Linter.getNamesFrom` 并编译了一个新定理。

| 从指定根模块可达的依赖 | 缓存模块数（含根） | 由官方工具链提供的不同直接导入数 |
| --- | ---: | ---: |
| `Mathlib.Tactic.DeclarationNames` | 3 | 5 |
| `Batteries.Data.List.Basic` | 6 | 11 |
| `Mathlib` | 6,641 | 163 |

最后一列统计所有选中缓存模块直接引用的工具链模块，按文件名去重。工具链自身的内部传递依赖由 Lean 加载。用顶层 `Mathlib` 实测得到的 6,641 个模块、归档名和 SHA-256 与仓库中的两份清单逐项相同。Batteries 的六个模块保持原包中的相对路径，使用包内的 `.lake/build/lib/lean` 作搜索目录后，官方 Lean 成功编译了导入该包的源码。

## 在内存中重放所选模块及依赖

指定一个或多个根模块即可直接从本机压缩缓存检查证明。下例在项目根目录运行，`cache` 指向平铺存放 `.ltar` 的目录，`toolchain` 指向对应 Lean 发行版。重放命令只读取归档和所需的工具链模块，不调用 Lean、leantar 或 Lake。

```bash
make
cache=/absolute/path/to/archives
toolchain=/absolute/path/to/lean-4.19.0-linux
rc=0
build/mathlib4/mathlib-ltar --replay-module "$cache" "$toolchain/lib/lean" \
  Batteries.Data.Nat.Basic Mathlib.Tactic.DeclarationNames > replay.tsv || rc=$?
case "$rc" in
  0) echo "所选记录全部通过，或没有定理" ;;
  1) echo "遍历完成，仍有未验证的记录" ;;
  *) echo "输入或输出错误，不能使用不完整的结果" >&2; exit "$rc" ;;
esac
```

每行三个字段用制表符分隔，依次是模块名、[证明检查状态](REPLAY.md)、该模块声明数组中从零开始的序号。非定理声明也占序号，只有定理产生输出。每个模块只处理一次。根模块按首次出现顺序入队，随后按模块的导入顺序广度优先遍历。没有定理的模块仍会检查归档并继续追踪依赖。工具链模块只检查兼容性，不在输出中逐条重放。

每份归档在内存中核验 SHA-256，随后从同一份模块数据解析导入和定理，处理完释放。不会写出 `.olean` 目录。输入包含未知根模块时，在写出首行前失败。若遍历期间出现归档缺失、校验失败、工具链不兼容或写出错误，命令返回 2，先前的行可能已经输出。重放过程中，其他模块的证明通过与否不改变当前声明的检查前提。

以 `Mathlib` 为根时，6,306 个 Mathlib 模块产生 319,670 条记录，另有 335 个依赖模块产生 4,231 条。第二十一阶段，后者中 63 条连同声明类型通过，52 条基于声明类型通过，4,116 条未验证。依赖记录单列，不计入 Mathlib 的通过总数。[官方解包、序号对照及内核复核](replay-kernel-oracle.md)

## 用汇编命令恢复

从仓库根目录在 Bash 中运行。需要本地的哈希文件名归档和对应工具链的官方 `lib/lean` 目录。若需要证明编译，再使用最后一行调用官方 Lean。

```bash
make
cache=/absolute/path/to/archives
toolchain=/absolute/path/to/lean-4.19.0-linux
build/mathlib4/mathlib-ltar --restore-module selected "$cache" "$toolchain/lib/lean" Mathlib.Tactic.DeclarationNames
LEAN_PATH="$PWD/selected/.lake/build/lib/lean" "$toolchain/bin/lean" MyProof.lean
```

命令依次接收新目录、归档目录、Lean 核心库目录及一个或多个点分模块名。汇编程序在进程内解析导入关系，核验所用归档私有副本的 SHA-256，并检查所引用核心模块的布局和工具链提交。每份选中的归档只解码一次模块，遍历导入和写出文件使用同一份模块字节。全部检查通过后一次性发布新目录。恢复七个外部包中的模块时，归档中的 Lake 包目录保持原样。例如，Batteries 的模块搜索目录为 `selected/.lake/packages/batteries/.lake/build/lib/lean`。多包源码需将各选中包的目录加入 `LEAN_PATH`。[完整缓存的搜索路径示例](CACHE-RESTORE.md)

顶层 `Mathlib` 已用上述命令从零恢复。所得 6,641 个模块文件经官方 leantar 逐一对照，全部字节相同。官方 Lean 4.19.0 从该树编译了 `decide`、`ring` 和 `norm_num` 的三个新证明，并拒绝了错误的算术证明。[目录摘要与测试源码](CACHE-RESTORE.md)

在有真实缓存和官方工具链的机器上，可以运行独立的闭包对照和失败回归测试。测试覆盖依赖归档被截断、归档摘要不符、核心库版本错误和两次恢复竞争同一输出目录。

```bash
make -C mathlib4 test-native-closure-oracle FULL_CORPUS="$cache" LEAN="$toolchain/bin/lean"
```

## 独立参考实现与复验

`cache-closure.py` 是用于交叉检查闭包选择的 Python 3.9+ 参考程序。汇编 `mathlib-ltar --imports` 负责从压缩文件解码直接导入记录，`--restore-olean` 负责还原模块文件。参考程序校验所选归档的 SHA-256，使用校验过的临时副本读取导入记录并恢复。每个归档在当前操作中只复制一次，因此临时空间取决于选中归档的压缩体积。库中发布的清单对应 Mathlib v4.19.0 和官方 Linux Lean v4.19.0 工具链。

从仓库根目录在 Bash 中运行。压缩归档目录使用原始哈希文件名。

```bash
cache=/absolute/path/to/archives
lean=/absolute/path/to/lean-4.19.0-linux/bin/lean
ref=(python3 mathlib4/cache-closure.py --archives "$cache" --lean "$lean")
"${ref[@]}" list Mathlib.Tactic.DeclarationNames
"${ref[@]}" restore selected Mathlib.Tactic.DeclarationNames
LEAN_PATH="$PWD/selected/.lake/build/lib/lean" "$lean" MyProof.lean
```

`list` 输出三列 TSV，分别为模块名、归档文件名、SHA-256，依赖排在使用者前。两个子命令均可接受多个根模块，公共依赖只保留一次。参考程序沿 `import` 和 `runtime-only` 两种边查找。清单之外的导入必须对应固定提交的原版 Lean 工具链 `--print-libdir` 下的实际文件。如果找不到导入、发现循环或压缩文件校验失败，参考程序会在发布目录之前退出。新目录的原子发布沿用汇编恢复器。

以下命令分别检查查找接口、闭包选择和真实导入。真实导入检查还涵盖带空格的目录、重复根、包内搜索路径和篡改归档时的失败处理。

```bash
python3 -B mathlib4/cache-manifest-test.py
python3 -B mathlib4/cache-closure-test.py
bash mathlib4/cache-closure-oracle.sh build/mathlib4/mathlib-ltar "$cache" "$lean"
"${ref[@]}" list Mathlib | LC_ALL=C sort > selected.tsv
cat mathlib4/{catalog-full-corpus,cache-dependencies}.tsv | LC_ALL=C sort | cmp - selected.tsv
```

汇编接口 `mathlib_cache_manifest_lookup_utf8` 和 `mathlib_cache_manifest_lookup_path` 都接受地址、长度，并返回原始清单内归档名和摘要的切片。前者逐字节匹配以点分隔的模块名，后者逐组件匹配以斜杠分隔的相对文件名并要求 `.olean` 后缀。两份内置清单共 6,641 行，分别按模块名排序。程序从每行起始偏移建立索引后，在每份清单中二分查找。全行测试逐项比较两个入口的归档名、摘要和行序号，共 13,282 次命中。
