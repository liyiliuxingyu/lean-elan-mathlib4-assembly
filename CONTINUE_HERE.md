# 接续说明

当前基线是第二十六阶段。先确认工作树和远端 main 是否已有后续提交，保留未发布改动。历史验收保存在 [README](README.md) 各阶段记录中。固定版本与验收范围见[上游清单](verification/inventory/README.md)。

## 两个平台的入口

[Linux](linux/README.md) 和 [Windows](windows/README.md) 分目录维护构建、目标格式和发布。两边复用根目录下的实现和样例。提交共用内核改动前，在 Linux 运行 `make -C linux -j4 test`，在 Windows 运行 `python -B windows/build.py --tests` 和 `python -B windows/check.py`。程序通过 `--compile-u64-o` 直接生成对应平台的目标文件。

## Windows 接续

先读 [Windows 验收与复验步骤](windows/README.md)。第 25 阶段在 Windows 11 x64 上增加了原生程序、图形界面、UInt64 的直接 COFF 输出、离线 Elan、v2 缓存检查和独立的 v5 元数据读取入口。原 Linux 工作流仍在下文。

下一步是在 Windows 7 x64 上解压相同 ZIP，运行随包自测和图形窗口，保留系统版本、包哈希和输出。当前只做了 PE 检查和 API 文档对照。另一条独立工作线是扩充缓存证明验证。v5 公开元数据无法证明对应定理，切勿把公开缓存中的占位条目交给 v2 证明路径。

## 当前可用功能

- `build/lean4/lean` 将三种运行模式链接到同一静态 ELF。检查依赖类型源码、检查命题策略、编译 UInt64 函数分别有独立的语法限制。没有自动调用官方 Lean 的后备路径。
- 独立静态库提供原生对象管理、Nat 算术、对象数组、六种 Level 和十二种 Expr 构造器、变量与绑定操作，以及受限依赖类型检查。运行时链接边界及入口见[独立内核](lean4/STANDALONE.md)。
- `lean-cache-check` 能直接检查原始或压缩模块中的一个定理及其同模块、跨模块定理依赖。调用者用 `MODULE=FILE` 提供最多 31 个导入模块；程序只接受导入图可达的声明并拒绝环。每次引用先检查被引用的声明，若有宇宙参数还会在调用方的实际层级重新检查。对六个真实 Mathlib 模块检查 817 条记录，直接通过两条。原有 `mathlib-ltar --replay` 继续使用另一套带签名规则的检查器。两项测试尚未合并分类，保留第二十一阶段 9,931 条原始重放记录，不将新结果直接加到旧统计中。

## 复验

在 Linux x86-64 的仓库根目录运行。默认构建只需 GNU Make 和 Binutils。离线回归使用 shell、Python 3、tar 及常用系统命令。上游对照另需系统 C 编译器、pthread 和 [Lean 4.19.0 正式版](https://github.com/leanprover/lean4/releases/tag/v4.19.0)。缓存对照另需 [leantar 0.1.15](https://github.com/digama0/leangz/releases/tag/v0.1.15)。

```sh
make -j4
make -j4 test
export LEAN=/path/to/lean-4.19.0-linux/bin/lean
export LEANTAR=/path/to/leantar
make -j4 test-upstream
make test-cache-check-oracle test-cache-dependencies
make test-cache-check-imports
make test-expr-toolchain EXPR_JOBS=4
```

`test-expr-toolchain` 逐个读取正式版的 1,471 个模块，计量其中定理类型与证明可达节点的位移、代入和抽象。开销比常规回归大。它没有从源码构建这些模块。对照中的 C、Python 和 Lean 代码只用于测试。

以下命令仅下载这轮真实缓存复验需要的 19 个归档。两份清单都由测试重新校验。已有完整缓存时可直接设置 LTAR_CORPUS 并跳过下载。

```sh
export LTAR_CORPUS=$(mktemp -d)
awk '{print $2}' mathlib4/ltar-corpus.sha256 > "$LTAR_CORPUS/paths"
awk '$1 ~ /^Mathlib[.]Logic[.](Basic|Equiv[.]Defs|Function[.]Basic|Lemmas|Nonempty|Unique)$/ {print $2}' \
  mathlib4/catalog-full-corpus.tsv >> "$LTAR_CORPUS/paths"
while read -r file; do
  curl --fail --retry 2 "https://lakecache.blob.core.windows.net/mathlib4/f/$file" -o "$LTAR_CORPUS/$file" || exit 1
done < "$LTAR_CORPUS/paths"
make test-cache-check-real test-expr-shift-corpus
make -C mathlib4 test-ltar-corpus
```

## 下一步

1. 把 `lean-cache-check` 的显式导入集合扩展为按 `LEAN_PATH` 或固定缓存清单自动按需装载，同时保持包优先级、缺包、重名、非导入注入和损坏传递依赖的拒绝语义。六个 Mathlib 样本模块有 813 条定理引用模块外的声明，其中 549 条直接引用外部 Eq。下一项内核规则是一般定义及单构造器归纳声明；以 `Fact.out` 和 `Fact.elim` 验证构造器与投影，不预设 Eq 或 Fact 为真。
2. 在前端建立统一的声明环境，把命题策略产生的证明项交给原生内核检查。补全归纳类型、递归器、商、投影归约、宇宙等价与相应反例，支持标准库所需的语言特性。
3. 完成运行时中的闭包调用、Thunk 求值、任务调度、并发、字符串和 I/O 等子系统，扩展编译器、标准库和 Lake。用移植后的工具链从源码构建 Init、Std、Lean 和 Lake，并对照上游测试。
4. Elan 的在线生命周期及 Mathlib 的定义、定理、策略仍需继续。用相同基线同时验证空缓存、命中缓存和损坏输入。仅在完整上游范围独立验收后标成完成。
