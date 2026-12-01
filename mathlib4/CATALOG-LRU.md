# Mathlib4 双模块缓存与计时

第九阶段的 `mathlib-catalog terms` 保留最近使用的两个已解码模块。查询在这两个模块间交替时，可以直接复用对应的 `.olean` 映像。命中会更新最近使用顺序，第三个模块进入时淘汰较早使用的模块。每个条目同时保存目录中稳定的归档路径、载入时计算的完整归档 XXH64 和模块视图。

最多保留两个解码映像，映像按 4096 字节向上取整后的合计上限为 64 MiB。单个超过上限的映像可以独占缓存，开始解码另一模块前先释放它。解码器在发布结果前已释放多分配的尾部容量，淘汰条目时解除完整映射。此上限约束保留的解码映像，索引映射、查询和图导出工作区以及解码期间的临时内存另行占用。

回归检查使用实际生产上限覆盖了三种映像大小组合。两个映像恰好占用 64 MiB 时同时保留，按页取整后超过一个页面时发生淘汰，单个超过 64 MiB 的映像可以重复命中并在切换模块时释放。FIFO 控制读取次序，配合归档内容修改，核验命中、LRU 淘汰、重新载入及过期指纹错误。

每次命中仍将保存的归档指纹与索引快照比较。新载入及淘汰后的重新载入会打开归档并重新计算完整指纹。进程内保留的映像代表首次载入时的快照，归档在保留期间发生的外部修改会在重新载入时检查。结果按输入顺序输出，重复和缺失项保留，错误时已输出的记录保留，退出码约定沿用原入口。

2026 年 12 月 1 日，在 Linux 6.18.64、x86-64、AMD EPYC 7763 环境实测。第八阶段来自提交 `6d1c331`，两个程序均为直接使用 Linux 系统调用的汇编可执行文件。每个场景包含 240 次定理查询。先逐字节比较两版完整输出，各预热一次，再进行九对计时，奇数轮先运行第八阶段，偶数轮先运行第九阶段。每次计时启动一个进程，标准输出写入 `/dev/null`，包含进程启动、索引映射、查询、解码及证明图输出。下载、构建和建立索引在计时前完成。

| 输入顺序 | 第八阶段中位数 | 第九阶段中位数 | 第八阶段 / 第九阶段 |
| --- | --- | --- | --- |
| `(A B)` 重复 120 次 | 157.00 ms | 26.04 ms | 6.03 |
| `A` 重复 120 次，再 `B` 重复 120 次 | 25.80 ms | 25.68 ms | 1.00 |
| `(A B C)` 重复 80 次 | 153.50 ms | 154.97 ms | 0.99 |

A 为 `Mathlib.Data.Nat.Basic` 中的 `Nat.succ_injective`，B 为 `Mathlib.Data.Nat.Pairing` 中的 `Nat.unpair_pair`，C 为 `Mathlib.Data.Nat.Sqrt` 中的 `Nat.sqrt_zero`。双模块交替命中对应本次主要收益。分组查询已有连续模块复用，三个模块依次循环会持续触发淘汰，两个对照场景的中位耗时接近。共享环境的调度会使单轮耗时变化，例如分组场景第九阶段第九轮为 48.25 ms。

| 轮次 | 交替 S8 / ms | 交替 S9 / ms | 分组 S8 / ms | 分组 S9 / ms | 三模块循环 S8 / ms | 三模块循环 S9 / ms |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 157.004 | 22.808 | 27.679 | 26.986 | 151.307 | 155.607 |
| 2 | 197.402 | 22.758 | 25.797 | 26.884 | 152.953 | 154.967 |
| 3 | 194.766 | 26.083 | 25.997 | 26.003 | 162.168 | 152.207 |
| 4 | 147.264 | 26.045 | 23.046 | 25.111 | 149.893 | 160.327 |
| 5 | 152.601 | 21.185 | 25.591 | 25.684 | 179.752 | 156.972 |
| 6 | 150.675 | 28.250 | 24.169 | 24.233 | 148.816 | 148.545 |
| 7 | 191.835 | 35.208 | 26.622 | 24.391 | 153.789 | 152.409 |
| 8 | 151.957 | 28.704 | 26.442 | 21.766 | 155.396 | 161.586 |
| 9 | 174.811 | 20.754 | 22.173 | 48.246 | 153.501 | 152.430 |

三个场景的两版输出分别逐字节一致，完整帧包含 `theorem<TAB>名称` 行及类型、证明图。校验覆盖缓存读取和证明图导出。

| 场景 | 输出字节数 | 输出 SHA-256 |
| --- | --- | --- |
| 双模块交替 | 2,718,120 | `c36e1f640fe4c1eb7379cad59bf697cdc1348d4ab60d0abb438f172c3a7fe48e` |
| 按模块分组 | 2,718,120 | `544a07dbaf3c4b65e9879156ca51afcc4fc24281263378c860aeefb383a3d473` |
| 三模块循环 | 1,857,680 | `1fa2b9a52c490403e4e27233edbe212872edc54a9696030fa35e48e443a0499c` |

所用归档来自项目固定的 `catalog-nat-corpus.tsv`，兼容固定 Lean 4.19.0 格式。

| 模块 | 缓存文件 | SHA-256 |
| --- | --- | --- |
| Basic | `9bd03678b95dd983.ltar` | `da3d2aeef98ae8d49e89002a3af9bb1c45d16fec897f655b3930fc9d339b5465` |
| Pairing | `836f4072582cbc3e.ltar` | `d6a286c527a76aadc3c4f056dbf5944629eadcbd8901854375d9c91f06be9f71` |
| Sqrt | `60dc04d62ed7e7ee.ltar` | `19a7f8b157057d54caa6c03317b959e010e4f4ed84fbc8a389dd057bb41b46a1` |

本次可执行文件 SHA-256 为第八阶段 `5431f661f618d8fc89855efb84163e1836153243e37781149ace7ef9c10d7009`，第九阶段 `09b165cf35afa3e2b07a503a45027be6c7c0e99a06761d8c58e54c11c6f98741`。

以下命令从项目根目录复现，依赖 GNU Make、GNU Binutils、Git、curl 和 Python 3。第八阶段通过独立工作树构建，计时脚本自动比较输出并打印九轮原始值和中位数。

```sh
make -C mathlib4 BUILD_DIR="$PWD/build/mathlib4" all
bench_root=$(mktemp -d)
git worktree add --detach "$bench_root/stage8" 6d1c331
make -C "$bench_root/stage8/mathlib4"     BUILD_DIR="$bench_root/stage8/build/mathlib4" all
export STAGE8="$bench_root/stage8/build/mathlib4/mathlib-catalog"
export STAGE9="$PWD/build/mathlib4/mathlib-catalog"
export CACHE_DIR="$bench_root/cache"
export BENCH_INDEX="$bench_root/index"
mkdir "$CACHE_DIR"
for archive in 9bd03678b95dd983 836f4072582cbc3e 60dc04d62ed7e7ee; do
    curl -fLsS "https://lakecache.blob.core.windows.net/mathlib4/f/$archive.ltar"         -o "$CACHE_DIR/$archive.ltar"
done
python3 - <<'PYTHON'
from pathlib import Path
import hashlib
import os
import statistics
import subprocess
import time

cache = Path(os.environ['CACHE_DIR'])
old = os.environ['STAGE8']
new = os.environ['STAGE9']
index = os.environ['BENCH_INDEX']
checks = {
    '9bd03678b95dd983': 'da3d2aeef98ae8d49e89002a3af9bb1c45d16fec897f655b3930fc9d339b5465',
    '836f4072582cbc3e': 'd6a286c527a76aadc3c4f056dbf5944629eadcbd8901854375d9c91f06be9f71',
    '60dc04d62ed7e7ee': '19a7f8b157057d54caa6c03317b959e010e4f4ed84fbc8a389dd057bb41b46a1',
}
files = [cache / (key + '.ltar') for key in checks]
for key, digest in checks.items():
    assert hashlib.sha256((cache / (key + '.ltar')).read_bytes()).hexdigest() == digest
subprocess.run([new, 'build', index, *files], check=True)
a, b, c = 'Nat.succ_injective', 'Nat.unpair_pair', 'Nat.sqrt_zero'
cases = {
    'alternating': [a, b] * 120,
    'grouped': [a] * 120 + [b] * 120,
    'cyclic': [a, b, c] * 80,
}
for label, names in cases.items():
    expected = subprocess.check_output([old, 'terms', index, *names])
    actual = subprocess.check_output([new, 'terms', index, *names])
    assert actual == expected
    print(label, len(actual), hashlib.sha256(actual).hexdigest())
    for exe in (old, new):
        subprocess.run([exe, 'terms', index, *names], check=True, stdout=subprocess.DEVNULL)
    samples = {'stage8': [], 'stage9': []}
    for trial in range(9):
        order = [('stage8', old), ('stage9', new)]
        if trial % 2:
            order.reverse()
        for version, exe in order:
            start = time.perf_counter_ns()
            subprocess.run([exe, 'terms', index, *names], check=True, stdout=subprocess.DEVNULL)
            samples[version].append((time.perf_counter_ns() - start) / 1e6)
    for version, values in samples.items():
        print(version, 'ms', values, 'median', statistics.median(values))
PYTHON
```
