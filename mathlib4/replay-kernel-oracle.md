# 官方 Lean 内核对照

`replay-kernel-oracle.sh` 将一个临时的 Lean 对照程序编译成原生可执行文件。临时源码与生成的 C 文件在编译结束后清理。需要固定提交 `6caaee842e9495688c1567e78c0e68dbb96942aa` 的 Lean v4.19.0 Linux x86-64 发行版，以及发行版的 C 链接工具。[上游检查入口](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Environment.lean#L606-L618)

```sh
sh mathlib4/replay-kernel-oracle.sh /path/to/lean-4.19.0-linux/bin/lean /tmp/replay-kernel
/tmp/replay-kernel /path/to/lean-4.19.0-linux /path/to/Module.olean THEOREM_NAME
```

可以指定多个名称。省略名称时检查文件中全部定理。输出 `accepted` 或 `rejected`、定理名称和拒绝类别，字段用制表符分隔。退出状态 `0` 表示所有选中声明都接受，`1` 表示至少一个声明被拒绝或缺失，`2` 表示用法或对照控制失败。

对照程序从官方缓存读取原始 `TheoremVal.levelParams`、`type` 和 `value`。每一项均重新组成具有新名称和独立 `all` 列表的 `Declaration.thmDecl`，调用 `Environment.addDeclCore env 0 decl none true`。环境只导入官方 `Init`，信任级别为零，调用期间保持原始环境，每次检查的成功声明都不会供下一次使用。程序将搜索路径固定到发行版的 `lib/lean`，所以 Mathlib 和其他包的导入路径不会进入此环境。

每次运行均先检查三个正对照和十个负对照。正对照为 `True.intro`、`Iff.mp` 和 `Iff.mpr`。负对照包括用 `True.intro` 证明 `False`、非命题的定理类型、未绑定变量、未知证明常量，以及双条件消去规则的错误方向、错误双条件假设和交换的显式命题参数。双条件案例使用新构造的表达式和新声明名。

该工具会实际检查缓存中保存的类型与证明。它为独立内核对照提供复现入口。被检测声明需要环境中存在它的依赖。只依赖 Init 的声明可以在本环境接受，引用 Mathlib 常量的声明会得到 `unknown-constant`，可在完整 Mathlib 环境另行检查。

第十阶段全库重放文件的 SHA-256 为 `e40b138864e6d78337b073bc4bde3adad13d95ec3cf9bfeade8b553d209ea769`。选中缓存的原始 SHA-256 已与固定完整清单的官方解包记录核对。最终 757 个模块的 3,314 项检查结果如下。

| 汇编重放分类 | 选中数 | Init 环境接受 | 因未知非 Init 常量拒绝 |
| --- | ---: | ---: | ---: |
| verified-closed | 2 | 2 | 0 |
| verified-relative | 3,312 | 126 | 3,186 |

两项 `verified-closed` 均来自 `Mathlib.Logic.Equiv.Defs`，名称为 `Equiv.ofIff._proof_20` 和 `Equiv.ofIff._proof_22`。每个模块进程的三个正对照和十个负对照全部符合预期。另对新编译的三个案例模块检查了 475 个保存的定理类型与证明，分别为 ReplayExamples 的 11 项、Fixture 的 14 项和 Generated 的 450 项，全部接受。

## 第十一阶段

完整重放输出的 SHA-256 是 `82a60799884cbbc4cda3230ba2075759196d70ae354f5c26b4436846c07a3730`。在 1,236 个模块中，官方内核以新的定理名检查了 4,253 组原始宇宙参数、声明类型和证明。每个模块进程都运行上述正负对照。

| 汇编重放分类 | 选中数 | 只导入 Init 时通过 | 缺少常量 |
| --- | ---: | ---: | ---: |
| verified-closed | 821 | 821 | 0 |
| verified-relative | 3,432 | 129 | 3,303 |

## 第十二阶段

全库重放输出的 SHA-256 为 `a4efa3a961b5e6eef774b9420e8cfcc9b2f4befe93fbee258557dba720ac46fd`。对 1,690 个模块中的 5,972 组原始声明类型和存储证明逐一运行相同的新定理名对照。

| 汇编重放分类 | 选中数 | 只导入 Init 时通过 | 缺少常量 |
| --- | ---: | ---: | ---: |
| verified-closed | 2,054 | 2,054 | 0 |
| verified-relative | 3,918 | 614 | 3,304 |


## 分批检查及第十四阶段复现

直接运行脚本会在固定发行版的完整 Mathlib 环境中检查所请求的原始声明。可设置 `KERNEL_MODULE_BATCH` 为正整数，先只导入 Init，用官方内核检查原始声明类型和存储的证明项。每个在 Init 下被拒绝的请求都记录并再次检查，每批最多导入指定数量的源模块及其实际依赖。被拒绝两次或找不到原始定理时，脚本返回错误。每个请求使用新定理名，脚本核对唯一输入与两个阶段的通过总数。两种运行方式均使用官方 Lean 的共享库。

例如，下面的命令只选出第十三阶段以来新增通过汇编规则的条目。需要在仓库根目录运行，并提供固定版本的 Lean、Mathlib 工作树和缓存。

```sh
git show d615e9278fcf50684dd70d58926c5ec490ee84d4:mathlib4/proof-results.tsv > /tmp/proof-results-stage13.tsv
LC_ALL=C comm -13 /tmp/proof-results-stage13.tsv mathlib4/proof-results.tsv |
  awk -F '\t' '$2 == "verified-closed" || $2 == "verified-relative"' > /tmp/proof-results-delta.tsv
KERNEL_MODULE_BATCH=8192 LEAN=/path/to/lean MATHLIB_OLEAN_ROOT=/path/to/olean-root \
  sh mathlib4/replay-mathlib-kernel.sh /tmp/proof-results-delta.tsv /path/to/mathlib4
```

第十四阶段新增的 619 条请求来自 388 个模块。只导入 Init 时，官方内核接受了其中 569 条。其余 50 条来自 38 个模块，在导入这些模块及其依赖后全部通过。每条请求都重新检查了原有类型和原有证明。两阶段输入的计数以模块和完整定理名去重。

对当前全部通过汇编重放的 6,591 条请求也执行了同一检查，共涉及 1,797 个源模块。官方内核在只导入 Init 时接受 3,237 条，剩下的 3,354 条在导入 774 个源模块及其依赖后全部通过。在独立拒绝测试中，给出真实模块里不存在的定理全名会导致检查器失败。将上例的输入文件替换为 `mathlib4/proof-results.tsv` 即可复验这 6,591 条。

## 第十八阶段

从第十七阶段的 6,591 条已通过记录逐条对照，176 条首次通过存储证明重放，分布在 124 个模块。另有 370 条此前为 `verified-relative`，本次同时通过封闭声明类型检查，分布在 256 个模块。两组共涉及 347 个不同模块，每条均使用缓存中原有的宇宙参数、类型和证明，在仅导入官方 `Init` 的环境中以新名称重新检查。

| 请求范围 | 定理记录 | 模块数 | 只导入 Init 通过 | 补入源模块和依赖后通过 |
| --- | ---: | ---: | ---: | ---: |
| 首次通过汇编重放 | 176 | 124 | 176 | 0 |
| 从相对验证升为封闭验证 | 370 | 256 | 370 | 0 |
| 全部通过汇编重放 | 6,767 | 1,827 | 3,413 | 3,354 |

全量复核的后一步导入了 774 个不同的源模块及其依赖。6,767 条中有 2,791 条 `verified-closed` 和 3,976 条 `verified-relative`。这些分类记录汇编端检查声明类型和存储证明的范围。官方内核另以 `addDeclCore` 逐条检查，并在检查前排除原始声明直接引用自身的情形。其余未通过汇编重放的定理仍待处理。

在本仓库根目录准备全量和增量输入。所列提交是第十七阶段的基线。

```sh
project=$PWD
work=$(mktemp -d)
results=$project/mathlib4/proof-results.tsv
git show 0921c7af4efc57063552a421dcf31a2d69317d4d:mathlib4/proof-results.tsv > "$work/prior.tsv"
awk -F '\t' -v new="$work/new.tsv" -v promoted="$work/promoted.tsv" '
  NR == FNR { if ($2 ~ /^verified-(closed|relative)$/) before[$1 FS $3] = $2; next }
  $2 ~ /^verified-(closed|relative)$/ {
    key = $1 FS $3
    if (!(key in before)) print > new
    else if (before[key] == "verified-relative" && $2 == "verified-closed") print > promoted
  }
' "$work/prior.tsv" "$results"
export LEAN=/path/to/lean-4.19.0-linux/bin/lean
mathlib_src=/path/to/mathlib4
for input in "$work/new.tsv" "$work/promoted.tsv" "$results"; do
  KERNEL_MODULE_BATCH=8192 sh "$project/mathlib4/replay-mathlib-kernel.sh" "$input" "$mathlib_src" || exit 1
done
```

### 原始声明的传递公理依赖

[ReplayAxioms.lean](ReplayAxioms.lean) 按模块和完整声明名选出两类已通过的定理，核对原模块中的宇宙参数、类型和证明与导入环境中的定理一致，拒绝直接自引用。随后用固定 Lean 的 `CollectAxioms.collect` 遍历依赖并输出所选定理的公理并集。各条定理可能只依赖其中一部分。该检查以已经导入的上游声明为前提。[上游公理收集实现](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Util/CollectAxioms.lean)

| 输入 | 实测传递公理并集 |
| --- | --- |
| 首次通过的 176 条 | `propext` |
| 升为封闭验证的 370 条 | `Classical.choice`、`Quot.sound`、`propext` |
| 全部 6,767 条 | `Classical.choice`、`Quot.sound`、`propext` |

延用上面设置的路径。使用固定版 Mathlib 工作树和已填充的 Lake 依赖缓存。

```sh
export PATH="$(dirname "$LEAN"):$PATH"
(cd "$mathlib_src" &&
  test "$(git rev-parse HEAD)" = c44e0c8ee63ca166450922a373c7409c5d26b00b &&
  for input in "$work/new.tsv" "$work/promoted.tsv" "$results"; do
    lake env "$LEAN" --run "$project/mathlib4/ReplayAxioms.lean" "$input" || exit 1
  done)
```

## 第十九阶段的整模块复核

对 `Mathlib.Data.Nat.*` 和 `Mathlib.Logic.*` 的全部 134 个模块，新的对照程序从各模块的直接导入重新构造环境，用官方内核检查了 6,100 条原始定理，其中 5,956 条超出汇编规则。两种检查的计数和逐模块复现命令见[整模块内核复核](REPLAY-MODULE-KERNEL.md)。

## 第二十阶段的压缩缓存与逐条复核

以 `Mathlib` 为根，[汇编遍历](CACHE-CLOSURE.md)输出 323,901 条定理记录。用 leantar 0.1.15 独立解包，并用官方 Lean 4.19.0 从原始模块枚举声明序号和名称。对 6,641 个模块，逐行核对压缩缓存重放与 `.olean` 重放的结果。Mathlib 与外部依赖分别有 790,502 和 51,297 条声明。

| Mathlib 汇编分类 | 数量 | 仅导入 Init 后官方内核接受 | 需要外部常量 |
| --- | ---: | ---: | ---: |
| 同时检查声明类型和证明 | 4,678 | 4,678 | 0 |
| 以声明类型良构为前提检查证明 | 3,780 | 425 | 3,355 |
| 合计 | 8,458 | 5,103 | 3,355 |

[对照程序](ReplayClosureOracle.lean)读取原始定理的宇宙参数、类型和证明，排除直接自引用，换用新名称逐一提交给只导入 Init、信任级别为零的内核。每条复核后丢弃扩展环境。[驱动程序](replay-closure-oracle.py)按 24 个模块一批解包，只有遇到未知常量才记录为需要外部环境。任何封闭记录无法通过，或先前通过的证明丢失，都会导致失败。命题恒真记录从原清单保留，由 `test-catalog-full-corpus` 单独验证。

逐条比较第十九阶段清单，有 530 条原先相对通过的记录升级为封闭验证，均在 Init 中通过。新增的 1,691 条证明中，1,690 条在 Init 中通过。`Finset.forall_coe` 在含 `Mathlib.Data.Finset.Defs` 的环境中换名复验通过。另从其直接导入开始重建该模块，官方内核接受了全部 87 条定理。其余 3,354 条需要外部常量的旧记录与先前完整环境复核对应的声明相同，本阶段未重新导入全部外部依赖逐条复验。

从项目根目录运行，需要固定版压缩缓存、官方 Lean 4.19.0 及 leantar 0.1.15。

```bash
cache=/absolute/path/to/archives
toolchain=/absolute/path/to/lean-4.19.0-linux
leantar=/absolute/path/to/leantar
make
make -C mathlib4 test-replay-closure-full FULL_CORPUS="$cache" \
  LEAN="$toolchain/bin/lean" LEANTAR="$leantar" FULL_JOBS=3
make -C mathlib4 test-catalog-full-corpus FULL_CORPUS="$cache" \
  LEAN="$toolchain/bin/lean" LEANTAR="$leantar" FULL_JOBS=4 FULL_REPLAY=1
```

要重新生成增量清单并独立复核最后一个模块，可接着运行以下命令。请使用新的临时目录。

```bash
work=$(mktemp -d)
git show bde2fc5f3ae214d508ccecb9e3e28899cef99f3b:mathlib4/proof-results.tsv > "$work/previous.tsv"
reader="$PWD/build/mathlib4/mathlib-ltar"
rc=0
"$reader" --replay-module "$cache" "$toolchain/lib/lean" Mathlib > "$work/rows.tsv" || rc=$?
test "$rc" -eq 1 || exit 2
python3 mathlib4/replay-closure-oracle.py --lean "$toolchain/bin/lean" \
  --leantar "$leantar" --archives "$cache" --rows "$work/rows.tsv" \
  --olean build/mathlib4/mathlib-olean --previous "$work/previous.tsv" \
  --output "$work/results.tsv" > "$work/changes.tsv"
cmp "$work/results.tsv" mathlib4/proof-results.tsv
tree="$work/finset"
"$reader" --restore-module "$tree" "$cache" "$toolchain/lib/lean" Mathlib.Data.Finset.Defs
export LEAN_PATH=$(find "$tree" -type d -path '*/build/lib/lean' | paste -sd : -)
python3 mathlib4/replay-cache-modules.py --lean "$toolchain/bin/lean" \
  --ltar "$reader" --archives "$cache" --jobs 1 Mathlib.Data.Finset.Defs
```

每行增量依次为模块、变化类别、当前分类、定理全名和 Init 复核结果。顶层模块重放输出的 SHA-256 为 `b5af6af326b2b99bb3f7f29162d93401ce63e2f1e179c15df37dc54b649e8ad1`。包含 8,458 条存储证明与 59 条经典判定的[结果清单](proof-results.tsv)的 SHA-256 为 `b005d8a2ab546b351a1d87c4129a28d92f30ca6e1cb836d084d3cd6d20a535ad`。

## 第二十一阶段的完整清单复核

对压缩缓存直接重放通过的全部 9,931 条 Mathlib 定理重新进行官方内核检查。重放结果涵盖 2,275 个源模块。与第二十阶段相比，新增的 1,473 条保留原始声明类型、宇宙参数及证明项，1,456 条在 Init 中通过，另有 17 条需要 14 个源模块的环境。333 条原有证明从相对检查升级到封闭检查，也都在 Init 中通过。

| 汇编状态 | 总数 | 换名后仅导入 Init 即可通过 | 导入源模块及依赖后通过 |
| --- | ---: | ---: | ---: |
| `verified-closed` | 5,422 | 5,422 | 0 |
| `verified-relative` | 4,509 | 1,137 | 3,372 |
| 合计 | 9,931 | 6,559 | 3,372 |

这次也重新检查了旧版本中需要外部常量的记录。第二步从 784 个源模块的原始声明表取证，使用官方 Lean 4.19.0 的新定理名复核，逐项对齐所有请求和成功报告。两步均不把临时声明加入下一个证明的初始环境。复核成立的前提包括官方 Init、已导入依赖及其公理。尚未通过汇编重放的 309,739 条不计入本表。

在[批量复核说明](RECHECK-DEPENDENCIES.md)中给出了命令。重放以单个 `Mathlib` 为根，包含外部依赖的 323,901 条记录。各文件 SHA-256 如下。

| 内容 | SHA-256 |
| --- | --- |
| 汇编直接重放输出 | `1b8190942480ba26d6644fb0107936136235311b0f7add59f0c630011f6e8f4f` |
| [清单](proof-results.tsv)，含 9,931 条存储证明和 59 条单独的经典命题判定 | `1769b4ea56d6513c84100680896b293d09d2becddf21e0e3459462d746c66b73` |
| 3,372 条外部环境接受报告，按模块名与定理全名排序 | `b84746bd2691ece54c60501632c74eefe242a74d606b6fe623c0c5e8a4dc8c47` |

另以 `FULL_REPLAY=1` 的 `test-catalog-full-corpus` 测试对照单文件、压缩归档与索引。6,306 个 Mathlib 模块中的 790,502 条声明全部可查询，存储证明和经典命题判定结果逐行匹配清单。
