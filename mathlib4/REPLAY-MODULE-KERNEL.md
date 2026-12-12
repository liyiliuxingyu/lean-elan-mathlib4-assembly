# 从导入依赖重新检查整个缓存模块

[复核程序](ReplayCacheModule.lean)以模块声明的直接导入及其依赖作为初始环境，逐个核对模块名、声明名和槽位。目标模块必须尚未被导入，待加入的名称也不能已在初始环境或本模块的其他槽位出现。随后，官方 Lean 4.19.0 的 `Environment.replay` 把安全的声明按依赖顺序提交给内核，重新生成归纳类型的构造器和递归子，并检查其与存储记录一致。每条定理都用缓存里的原名、宇宙参数、类型和证明加入，再与原记录比较。[固定版本的上游实现](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Replay.lean)

[归档驱动程序](replay-cache-modules.py)先用项目清单核对归档的 SHA-256。汇编 `mathlib-ltar --cat` 取得原始模块，`--replay-all` 对同一归档输出定理分类。复核程序按零起算的原始槽位逐行对照，遇到遗漏、重复或额外行会失败。模块内的 `unsafe` 和 `partial` 记录按上游规则跳过并单列。声明的公理只有类型，新增公理也会单列。导入的其他模块及公理仍是这次复核的前提。

## 第二十一阶段的汇编覆盖

按相同模块范围统计，`Mathlib.Data.Nat.*` 的 3,134 条记录中有 130 条通过封闭验证，30 条通过相对验证，2,974 条未验证。`Mathlib.Logic.*` 的 2,966 条记录中相应数字为 67、48 和 2,851。两组共 275 条存储证明通过汇编重放。下面的整模块复核均标注了原测试阶段。

## 第二十阶段复验

在第十九阶段已复核的同一批 6,100 条定理上，本次汇编程序检查了 153 条封闭证明和 43 条相对证明，留下 5,904 条未验证。其中 `Mathlib.Data.Nat.*` 三类分别为 91、17、3,026，`Mathlib.Logic.*` 分别为 62、26、2,878。下文保留上阶段的原始计数和摘要。

本次还用官方内核从直接依赖开始重建了 `Mathlib.Data.Finset.Defs`。186 条声明中跳过 64 条 `unsafe` 或 `partial`，无新增安全公理。全部 87 条定理通过官方检查。汇编程序按给定声明类型通过 2 条，另有 85 条未验证。[缓存及复核命令](replay-kernel-oracle.md)

## 第十九阶段的两组实际模块

固定清单中 `Mathlib.Data.Nat.*` 和 `Mathlib.Logic.*` 各自的全部模块均通过这项官方内核检查。汇编规则的通过数和官方内核重新检查的定理总数分别统计。

| 模块范围 | 模块数 | 声明记录 | 跳过 unsafe 或 partial | 本模块新增安全公理 | 汇编封闭验证 | 汇编相对验证 | 汇编未验证 | 官方内核检查的定理 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mathlib.Data.Nat.* | 80 | 4,786 | 1,167 | 0 | 51 | 20 | 3,063 | 3,134 |
| Mathlib.Logic.* | 54 | 7,727 | 3,688 | 0 | 45 | 28 | 2,893 | 2,966 |
| 合计 | 134 | 12,513 | 4,855 | 0 | 96 | 48 | 5,956 | 6,100 |

有 5,956 条原始证明在本次由官方内核通过，其汇编检查状态仍为 `unverified`。两组都没有在对应模块新增安全公理，它们仍可依赖导入环境里的公理。

## 复现

从项目根目录运行。需要官方 Lean v4.19.0（含 `leanc`）、Python 3、汇编版 `mathlib-ltar`、[固定版归档及对应的缓存目录](CACHE-RESTORE.md)。下列 Bash 命令使用完整恢复目录或仅含 `.olean` 的恢复目录。把 `tree`、`cache` 和 `lean` 设为本机的绝对路径。

```bash
export LEAN_PATH="$tree/.lake/build/lib/lean"
for package in aesop batteries importGraph LeanSearchClient plausible proofwidgets Qq; do
    LEAN_PATH+=":$tree/.lake/packages/$package/.lake/build/lib/lean"
done
make
mapfile -t nat < <(awk -F '\t' '$1 ~ /^Mathlib\.Data\.Nat\./ {print $1}' mathlib4/catalog-full-corpus.tsv)
mapfile -t logic < <(awk -F '\t' '$1 ~ /^Mathlib\.Logic\./ {print $1}' mathlib4/catalog-full-corpus.tsv)
python3 mathlib4/replay-cache-modules.py --lean "$lean" \
    --ltar build/mathlib4/mathlib-ltar --archives "$cache" --jobs 3 \
    "${nat[@]}" "${logic[@]}" > module-results.tsv
sha256sum module-results.tsv
```

按上述顺序输出的 134 行 TSV 的 SHA-256 是 `ba9365a5e1b06493249453d47378cdffe4412a454212b7a9387181fc9077829a`。每行依次为模块名、声明总数、跳过的声明数、新增安全公理数，以及汇编报告的封闭验证、相对验证、未验证定理数。每行仅在整个模块核验通过后写出。也可指定一个模块运行。

`make -C mathlib4 test-replay-cache-module-oracle LEAN="$lean"` 用本地编译的真实模块检查成功路径，再验证七组拒绝条件，包括把 `True.intro` 用作 `False` 的证明、让两条定理互相引用、目标已经导入以及四种无效的分类记录。
