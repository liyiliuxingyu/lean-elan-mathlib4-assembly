# 重算 `import Mathlib` 的缓存清单

Mathlib v4.19.0 的根文件 `Mathlib.lean` 通过导入引入 6,306 个 Mathlib 模块（含根模块自身），并引入 7 个依赖包的 335 个模块。官方 Lean 发行包提供 `Init`、`Std` 和 `Lean` 等模块。其余 6,641 个模块的归档名可从源码重算。[固定版 Cache.Hashing](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/Cache/Hashing.lean)

| 模块前缀 | Lake 包目录名 | 导入闭包内模块数 |
| --- | --- | ---: |
| Aesop | aesop | 130 |
| Batteries | batteries | 168 |
| ImportGraph | importGraph | 2 |
| LeanSearchClient | LeanSearchClient | 4 |
| Plausible | plausible | 8 |
| ProofWidgets | proofwidgets | 11 |
| Qq | Qq | 12 |
| Cli | Cli | 0 |

准备官方 Linux x86-64 Lean v4.19.0，以及提交 `c44e0c8ee63ca166450922a373c7409c5d26b00b` 的 Mathlib 源码。在这个源码目录运行下列命令可按固定清单取得依赖。已有这些源码时可跳过此步。每个检出的目录名使用对应的 `name`，区分大小写。[固定版本依赖清单](https://github.com/leanprover-community/mathlib4/blob/c44e0c8ee63ca166450922a373c7409c5d26b00b/lake-manifest.json)

```sh
python3 - <<'PY'
import json
from pathlib import Path
import subprocess
for pkg in json.loads(Path("lake-manifest.json").read_text())["packages"]:
    directory = Path(".lake/packages") / pkg["name"]
    directory.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", directory], check=True)
    git = ["git", "-C", directory]
    subprocess.run(git + ["fetch", "--depth=1", pkg["url"], pkg["rev"]], check=True)
    subprocess.run(git + ["checkout", "--detach", pkg["rev"]], check=True)
PY
```

在汇编工程根目录运行以下命令。依赖若位于其他目录，可增加 `--packages /path/to/packages`。程序核验 Lean、Mathlib 和清单内 8 个源码仓库的提交，用官方 Lean 编译上游 `Cache.Lean`、`Cache.IO`、`Cache.Hashing`，从 `Mathlib.lean` 递归计算模块与归档名，再与两张表的前两列逐项比较。成功时，`--emit` 将按模块排序的映射写入标准输出。[Mathlib 模块](../../mathlib4/catalog-full-corpus.tsv) · [依赖模块](../../mathlib4/cache-dependencies.tsv)

```sh
python3 verification/inventory/check-cache-closure.py \
    /path/to/lean-4.19.0-linux/bin/lean /path/to/mathlib4 --emit > cache-ids.tsv
```

归档名中的 16 位十六进制数由源码、工具链和依赖计算。两张表第三列是实际下载的压缩字节的 SHA-256。将已有归档放在本地目录后，可在汇编工程根目录用下列命令核对全部字节摘要，或对其中一张表单独核对。

```sh
awk -F '\t' '{print $3 "  " $2}' mathlib4/catalog-full-corpus.tsv \
    mathlib4/cache-dependencies.tsv > archive-bytes.sha256
sha_file="$PWD/archive-bytes.sha256"
(cd /path/to/archives && sha256sum --strict --check "$sha_file")
```
