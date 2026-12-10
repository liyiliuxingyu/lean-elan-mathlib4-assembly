# 从官方缓存恢复 Mathlib v4.19.0 并导入

Linux x86-64 的 `mathlib-ltar --restore NEW_DIR FILE.ltar...` 读取本地归档，在新目录中还原 Lake 的构建树。归档解析、Zstandard/LGZ 解码和文件写入均由静态链接的汇编程序执行。官方 Lean 4.19.0 随后可以从这棵树直接导入顶层 `Mathlib`。这条路径适用于已经取得匹配版本缓存的项目。

## 从离线包使用

在 Bash 中从本仓库根目录执行。离线包包含 6,641 份原始归档、模块清单、校验和和许可证。下面以两个尚未存在的目录 `cache-input` 和 `restored` 为例。

```bash
make -j4
unzip -q /path/to/mathlib4-v4.19.0-cache.zip -d cache-input
(cd cache-input && sha256sum --quiet --strict -c SHA256SUMS)
build/mathlib4/mathlib-ltar --restore restored cache-input/archives/*.ltar
bash mathlib4/test-restored-mathlib.sh restored /path/to/lean-4.19.0-linux/bin/lean
```

在自己的 Lean 源码所在目录使用恢复结果时，用以下方式设置搜索路径。官方工具链自带核心库。各依赖的目录名来自固定版本的 Lake 清单，Linux 下区分大小写。

```bash
root=/absolute/path/to/restored
export LEAN_PATH="$root/.lake/build/lib/lean"
for pkg in aesop batteries importGraph LeanSearchClient plausible proofwidgets Qq; do
    LEAN_PATH+=":$root/.lake/packages/$pkg/.lake/build/lib/lean"
done
/path/to/lean-4.19.0-linux/bin/lean -o MyProof.olean MyProof.lean
```

也可以使用本仓库的 Elan 来选择已安装的官方工具链。将上面命令的编译器替换为 `/path/to/build/elan/lean +4.19.0`。仓库自带的受限源码检查器所覆盖的语言范围见[Lean 前端](../lean/frontend/README.md)。

## 只恢复编译所需的模块

`--restore-olean` 从每份归档选择唯一的 LGZ 编码 `.olean`，按成员的原始相对路径发布整棵树。需要运行编辑器、检查 Lake 构建记录或使用生成的 C 源码时，可以用上面的 `--restore` 取得全部成员。两个模式都要求目标目录尚未存在。

```bash
build/mathlib4/mathlib-ltar --restore-olean modules-only /path/to/archives/*.ltar
bash mathlib4/test-restored-mathlib.sh modules-only /absolute/path/to/lean
```

对固定的 6,641 份归档实测，精简树含 6,641 个模块文件，合计 4,381,906,320 字节。与完整恢复相比，少写 39,846 个文件、586,451,922 字节。用 leantar 0.1.15 独立解包后逐一比较了模块路径和全部文件内容。精简树的清单摘要为 `49032b45b3ca454832e5621a64ff637ac291804a81dc61b33f26e1085fffd86e`。官方 Lean 从该树导入顶层 `Mathlib` 并编译文末的三个证明，输出的 `FullCache.olean` 与完整恢复时逐字节相同。

选择模块前会验证每份归档的整个目录。缺失模块、多个候选模块、选中的模块损坏、输出路径冲突或写出失败都会撤销整批恢复。未选成员仅检查目录记录和存储边界，跳过其压缩内容。要复验已发布的精简树，可在下文的全库核对命令中增加 `--olean-only` 并传入精简树目录。

## 从官方站点取得相同归档

从汇编工程根目录运行以下 Bash 命令。下载目录使用平坦的哈希文件名。清单同时固定源码导出的缓存标识和官方压缩字节的 SHA-256。[源码重算及各依赖数量](../verification/inventory/cache-closure.md)

```bash
archives=$(mktemp -d)
awk -F '\t' '{print $3 "  " $2}' mathlib4/{catalog-full-corpus,cache-dependencies}.tsv > "$archives/SHA256SUMS"
awk '{print "url = \"https://lakecache.blob.core.windows.net/mathlib4/f/" $2 "\""; print "output = \"" $2 "\""}' \
    "$archives/SHA256SUMS" > "$archives/download.conf"
(cd "$archives" && curl --parallel --parallel-max 12 --fail --silent --show-error --retry 2 --config download.conf && \
    sha256sum --quiet --strict -c SHA256SUMS)
build/mathlib4/mathlib-ltar --restore restored "$archives"/*.ltar
```

## 全库核对

| 实测项 | 固定版本结果 |
| --- | ---: |
| Mathlib 归档 | 6,306 |
| 7 个外部包的依赖归档 | 335 |
| 压缩归档总字节 | 272,488,998 |
| 恢复文件数 | 46,487 |
| 子目录数 | 2,030 |
| 恢复文件总字节 | 4,968,358,242 |

用官方 leantar 0.1.15 逐归档独立解包，核对目录、文件集合及每个文件的全部字节，覆盖 `.olean`、`.ilean`、生成的 C 源码、哈希和 Lake trace。按相对路径排序，把 UTF-8 路径、一个 NUL、8 字节小端文件长度和 32 字节文件 SHA-256 逐项送入 SHA-256，结果为 `77d27efb7ef8b5eafc88881758defe1d0b2059a1d85c1feb77e20fa495ee5212`。从同一个归档目录复验可运行下面的命令。

```bash
python3 mathlib4/restore-full-oracle.py build/mathlib4/mathlib-ltar /path/to/leantar \
    "$archives" restored mathlib4/cache-dependencies.tsv "$archives"
```

通过汇编 Elan 启动官方 Lean 后，测试源码成功执行 `import Mathlib`、检查 `MeasureTheory.integral_add`，并用 `decide`、`ring`、`norm_num` 分别证明自然数最大公因数、交换环平方展开式和素数命题。生成的 `FullCache.olean` 为 77,712 字节，SHA-256 为 `e42bdfb0dcb1b971031dabb09757235bcdb062b981c7d21b80f89d8f828ba14f`。同一环境拒绝了 `(1 : ℕ) = 2` 的测试证明。[通过样例](../tests/cache/FullCache.lean) · [拒绝样例](../tests/cache/BadCache.lean)

精简复验只需真实模块 `Mathlib.Tactic.DeclarationNames` 及两个传递依赖。使用 Make 目标 `test-ltar-restore-import`，传入 `LTAR_CORPUS`、`LEAN`、`LEANTAR`。该测试分别用官方解包器和汇编恢复器生成新目录，比较完整文件树，并用相同源码从两个环境独立编译。生成的两个 `.olean` 逐字节相同。

## 发布目录与错误处理

目标的父目录应当已存在，各级父目录按目录描述符打开。成员允许 `./` 前缀和中间的 `.`。绝对成员名、`..`、结尾斜杠、重复的正规化路径以及文件与目录冲突会导致状态码 2。此规则也适用于同一批次中的不同归档。成功时状态码为 0，目录权限为 0700，普通文件为 0600。

程序在目标父目录下准备临时树，全部归档成功后一次性改名发布。目标已存在或另一个进程抢先发布时保留原目标。普通解码或文件系统错误会触发清理。被强制结束或突然断电时，父目录中可能留下未发布的 `.mathlib-ltar-*`。解码与写入按成员进行，运行时保留当前成员所需的工作内存。
