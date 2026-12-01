# 可配置的 Mathlib4 模块缓存

`MATHLIB_CATALOG_CACHE_MODULES` 控制 `mathlib-catalog` 在一个进程中保留的已解码模块数。未设置或值为空时使用两个槽位，十进制 1 到 64 可指定其他容量，允许前导零。例如一次读取三个或八个模块时可指定八个槽位。

```sh
MATHLIB_CATALOG_CACHE_MODULES=8 build/mathlib4/mathlib-catalog terms mathlib.idx \
    Nat.succ_injective Nat.unpair_pair Nat.sqrt_zero \
    Nat.succ_injective Nat.unpair_pair Nat.sqrt_zero
```

命中会提升条目的使用顺序，容量满时淘汰最早使用的条目。未命中的查询仍读取归档、计算完整 XXH64 并核对索引快照。重复查询、缺失项和错误发生前的输出按原有顺序保留。配置值错误时，定理查询在打开索引前返回 2 并将诊断写到标准错误。`build`、`lookup` 和 `stats` 按各自原有参数执行。

槽位数和保留映像的内存预算共同约束容量。所有保留映像按 4096 字节向上取整后的总量最多为 64 MiB。单个超过上限的映像可以独占缓存，开始解码另一模块前会先释放它。槽位满时也会在解码前释放被选中的旧条目，载入后继续按 LRU 淘汰到预算范围。索引映射、图导出工作区和解码期间的临时内存另行占用。条目保存首次载入时的模块快照，重新载入会再次核对归档指纹。

新增回归检查覆盖 1、2、3、8、64 个槽位，实际填满 64 个条目后逐个复用。FIFO 控制查询与修改归档的先后关系，覆盖命中、LRU 淘汰、过期重载，以及精确 64 MiB、按页取整越界、多条目预算淘汰和单映像超限。测试直接观察公开命令的输出和错误结果。

```sh
make -C mathlib4 BUILD_DIR="$PWD/build/mathlib4" test-catalog-assoc
```

2026 年 12 月 1 日，在 Linux 6.18.64、x86-64、AMD EPYC 7763 环境，对固定 Lean 4.19.0 格式的真实缓存计时。第九阶段基线来自 `2e5fa3e`，新增版分别使用两个和八个槽位。下列数据测于接入 `replay` 命令前的可执行文件。每种顺序均含 240 个定理查询，三版完整输出先逐字节比较，然后各预热一次。正式计时做十二组，三版的六种运行次序各使用两次，每版在组内的每个位置出现四次。计时进程固定到允许使用的一个 CPU，子进程继承该亲和性。

每次计时启动一个进程，包含索引映射、查询、解码和证明图输出，标准输出写入 `/dev/null`。归档下载、程序构建和建立索引在计时前完成。共享环境的调度仍会影响各轮耗时，下面列出全部原始数值。

| 查询顺序 | 第九阶段，两槽位 | 新增版，两槽位 | 新增版，八槽位 | 基线 / 八槽位 |
| --- | --- | --- | --- | --- |
| 前三个模块循环 80 次 | 162.15 ms | 165.39 ms | 18.59 ms | 8.72 |
| 八个模块循环 30 次 | 136.38 ms | 138.50 ms | 17.82 ms | 7.65 |
| 每个模块连续读取 30 次 | 17.65 ms | 17.19 ms | 17.12 ms | 1.03 |
| 前两个模块交替 120 次 | 23.94 ms | 24.05 ms | 21.84 ms | 1.10 |

三个和八个模块循环时，八槽位复用分别得到约 8.72 倍和 7.65 倍的中位耗时比。两槽位配置在这些顺序下继续发生容量淘汰。按模块分组和双模块交替两个对照场景的中位耗时接近。

| 字母 | 模块 | 定理 | 缓存文件 |
| --- | --- | --- | --- |
| A | `Mathlib.Data.Nat.Basic` | `Nat.succ_injective` | `9bd03678b95dd983.ltar` |
| B | `Mathlib.Data.Nat.Pairing` | `Nat.unpair_pair` | `836f4072582cbc3e.ltar` |
| C | `Mathlib.Data.Nat.Sqrt` | `Nat.sqrt_zero` | `60dc04d62ed7e7ee.ltar` |
| D | `Mathlib.Data.Nat.PSub` | `Nat.ppred_succ` | `5933869df22817ce.ltar` |
| E | `Mathlib.Data.Nat.Cast.Commute` | `Nat.cast_commute` | `0c5b8b3931ec91ef.ltar` |
| F | `Mathlib.Data.Nat.Cast.Prod` | `Prod.snd_ofNat` | `a4883db0d69e2794.ltar` |
| G | `Mathlib.Data.Nat.Factorization.Defs` | `Nat.factorization_zero` | `0fb2d5c785d131d1.ltar` |
| H | `Mathlib.Data.Nat.Set` | `Nat.range_succ` | `3d345fb1d0f297ab.ltar` |

| 场景 | 轮次 | 基线 / ms | 新增版两槽位 / ms | 新增版八槽位 / ms |
| --- | --- | --- | --- | --- |
| three-cyclic | 1 | 163.790 | 154.240 | 21.170 |
| three-cyclic | 2 | 153.684 | 150.299 | 17.914 |
| three-cyclic | 3 | 149.944 | 151.846 | 16.560 |
| three-cyclic | 4 | 173.794 | 155.815 | 17.583 |
| three-cyclic | 5 | 167.063 | 171.715 | 17.809 |
| three-cyclic | 6 | 160.506 | 207.755 | 22.802 |
| three-cyclic | 7 | 225.575 | 219.841 | 21.177 |
| three-cyclic | 8 | 157.041 | 210.870 | 19.095 |
| three-cyclic | 9 | 153.664 | 158.845 | 17.331 |
| three-cyclic | 10 | 172.446 | 160.715 | 18.826 |
| three-cyclic | 11 | 202.184 | 170.071 | 18.360 |
| three-cyclic | 12 | 156.055 | 177.875 | 22.533 |
| eight-cyclic | 1 | 143.720 | 145.537 | 17.028 |
| eight-cyclic | 2 | 128.893 | 150.016 | 23.137 |
| eight-cyclic | 3 | 138.703 | 151.605 | 23.729 |
| eight-cyclic | 4 | 164.645 | 141.562 | 29.993 |
| eight-cyclic | 5 | 139.052 | 139.534 | 17.530 |
| eight-cyclic | 6 | 129.807 | 138.194 | 18.357 |
| eight-cyclic | 7 | 139.088 | 136.788 | 18.049 |
| eight-cyclic | 8 | 134.055 | 135.341 | 16.947 |
| eight-cyclic | 9 | 130.804 | 131.953 | 17.431 |
| eight-cyclic | 10 | 149.739 | 138.803 | 21.999 |
| eight-cyclic | 11 | 128.953 | 130.788 | 17.601 |
| eight-cyclic | 12 | 130.581 | 129.697 | 17.036 |
| eight-grouped | 1 | 18.480 | 18.038 | 16.466 |
| eight-grouped | 2 | 16.589 | 16.379 | 16.642 |
| eight-grouped | 3 | 23.660 | 16.540 | 17.185 |
| eight-grouped | 4 | 19.130 | 17.973 | 18.464 |
| eight-grouped | 5 | 16.297 | 16.943 | 17.062 |
| eight-grouped | 6 | 17.744 | 17.940 | 16.976 |
| eight-grouped | 7 | 16.836 | 16.834 | 16.906 |
| eight-grouped | 8 | 17.562 | 16.940 | 17.286 |
| eight-grouped | 9 | 16.652 | 16.549 | 16.488 |
| eight-grouped | 10 | 17.243 | 17.432 | 18.257 |
| eight-grouped | 11 | 20.693 | 23.127 | 20.050 |
| eight-grouped | 12 | 20.906 | 21.010 | 17.965 |
| two-alternating | 1 | 19.926 | 20.224 | 20.068 |
| two-alternating | 2 | 40.287 | 31.348 | 21.440 |
| two-alternating | 3 | 40.646 | 24.092 | 21.486 |
| two-alternating | 4 | 34.411 | 23.232 | 24.792 |
| two-alternating | 5 | 22.600 | 23.065 | 21.786 |
| two-alternating | 6 | 24.786 | 25.177 | 24.527 |
| two-alternating | 7 | 23.882 | 24.010 | 23.929 |
| two-alternating | 8 | 24.490 | 24.093 | 22.110 |
| two-alternating | 9 | 21.952 | 26.046 | 24.416 |
| two-alternating | 10 | 22.366 | 21.105 | 20.815 |
| two-alternating | 11 | 23.998 | 25.258 | 21.895 |
| two-alternating | 12 | 21.845 | 22.071 | 21.615 |

每种顺序下三版输出的字节数和 SHA-256 均一致。

| 场景 | 输出字节数 | SHA-256 |
| --- | --- | --- |
| three-cyclic | 1,857,680 | `1fa2b9a52c490403e4e27233edbe212872edc54a9696030fa35e48e443a0499c` |
| eight-cyclic | 1,616,490 | `f133240b6b6f791431e5b0df2082af11f20608728a493346649b37a571394ce1` |
| eight-grouped | 1,616,490 | `5244e543cc01981cc2396592c69adb66262c731e1fd31f514547c76859782ecf` |
| two-alternating | 2,718,120 | `c36e1f640fe4c1eb7379cad59bf697cdc1348d4ab60d0abb438f172c3a7fe48e` |

基线可执行文件 SHA-256 为 `09b165cf35afa3e2b07a503a45027be6c7c0e99a06761d8c58e54c11c6f98741`，接入 `replay` 前的新增版为 `af6fb53c52d59e06db864c8f1b466c7487762dc786fa0346da00f5a150b688df`。输入归档的校验值列在复现脚本中。计时测量本地缓存读取与证明图导出。

以下命令从项目根目录复现，依赖 GNU Make、GNU Binutils、Git、curl 和 Python 3。

```sh
make -C mathlib4 BUILD_DIR="$PWD/build/mathlib4" all
bench_root=$(mktemp -d)
git worktree add --detach "$bench_root/stage9" 2e5fa3e
make -C "$bench_root/stage9/mathlib4" \
    BUILD_DIR="$bench_root/stage9/build/mathlib4" all
export STAGE9="$bench_root/stage9/build/mathlib4/mathlib-catalog"
export STAGE10="$PWD/build/mathlib4/mathlib-catalog"
export BENCH_DIR="$bench_root"
export CACHE_DIR="$bench_root/cache"
mkdir "$CACHE_DIR"
for archive in 9bd03678b95dd983 836f4072582cbc3e 60dc04d62ed7e7ee \
    5933869df22817ce 0c5b8b3931ec91ef a4883db0d69e2794 \
    0fb2d5c785d131d1 3d345fb1d0f297ab; do
    curl -fLsS "https://lakecache.blob.core.windows.net/mathlib4/f/$archive.ltar" \
        -o "$CACHE_DIR/$archive.ltar"
done
python3 - <<'PYTHON'
from pathlib import Path
import hashlib
import os
import statistics
import subprocess
import time

cache = Path(os.environ['CACHE_DIR'])
index = str(Path(os.environ['BENCH_DIR']) / 'index')
old = os.environ['STAGE9']
new = os.environ['STAGE10']
checks = {
    '9bd03678b95dd983': 'da3d2aeef98ae8d49e89002a3af9bb1c45d16fec897f655b3930fc9d339b5465',
    '836f4072582cbc3e': 'd6a286c527a76aadc3c4f056dbf5944629eadcbd8901854375d9c91f06be9f71',
    '60dc04d62ed7e7ee': '19a7f8b157057d54caa6c03317b959e010e4f4ed84fbc8a389dd057bb41b46a1',
    '5933869df22817ce': '1fbe9d21bb0f78f6595825de3667a3469fd3227df0af5cce61e19b4300567f1e',
    '0c5b8b3931ec91ef': '9900117dd4f64180cbc3ba9263ed421e31d1502d3a8938ce94b255fb685ae557',
    'a4883db0d69e2794': 'fe7fefe128a9d7c381ae7ed34e55bac6d99935d4ade236182ae621e07504c8d6',
    '0fb2d5c785d131d1': '2bf8f25d6b00ce4fa334a25af087d18e4c05728db3bed6b9477726c39d92b577',
    '3d345fb1d0f297ab': '7f55715302391331459948d13373260349f50087e63c77ebda8b89a3bd4abb6b',
}
files = [cache / (key + '.ltar') for key in checks]
for key, digest in checks.items():
    assert hashlib.sha256((cache / (key + '.ltar')).read_bytes()).hexdigest() == digest
subprocess.run([new, 'build', index, *files], check=True)
cpu = min(os.sched_getaffinity(0))
os.sched_setaffinity(0, {cpu})
names = [
    'Nat.succ_injective', 'Nat.unpair_pair', 'Nat.sqrt_zero', 'Nat.ppred_succ',
    'Nat.cast_commute', 'Prod.snd_ofNat', 'Nat.factorization_zero', 'Nat.range_succ',
]
cases = {
    'three-cyclic': names[:3] * 80,
    'eight-cyclic': names * 30,
    'eight-grouped': [name for name in names for _ in range(30)],
    'two-alternating': names[:2] * 120,
}
base_env = os.environ.copy()
base_env.pop('MATHLIB_CATALOG_CACHE_MODULES', None)
variants = [
    ('stage9', old, base_env),
    ('two', new, dict(base_env, MATHLIB_CATALOG_CACHE_MODULES='2')),
    ('eight', new, dict(base_env, MATHLIB_CATALOG_CACHE_MODULES='8')),
]
for label, queries in cases.items():
    expected = None
    for tag, exe, env in variants:
        output = subprocess.check_output([exe, 'terms', index, *queries], env=env)
        if expected is None:
            expected = output
        else:
            assert output == expected
        subprocess.run([exe, 'terms', index, *queries], env=env,
                       check=True, stdout=subprocess.DEVNULL)
    print(label, len(expected), hashlib.sha256(expected).hexdigest())
    samples = {tag: [] for tag, _, _ in variants}
    orders = [(0, 1, 2), (2, 1, 0), (1, 2, 0),
              (0, 2, 1), (2, 0, 1), (1, 0, 2)]
    for trial in range(12):
        order = [variants[i] for i in orders[trial % 6]]
        for tag, exe, env in order:
            start = time.perf_counter_ns()
            subprocess.run([exe, 'terms', index, *queries], env=env,
                           check=True, stdout=subprocess.DEVNULL)
            samples[tag].append((time.perf_counter_ns() - start) / 1e6)
    for tag, values in samples.items():
        print(tag, values, 'median ms', statistics.median(values))
PYTHON
```

## 发布版复测

用同一组归档、查询序列和十二组平衡次序复测包含证明重放入口的发布版，可执行文件的 SHA-256 为 `98098d977dd41742a413ad61238a8e7bac614481b2ca69a75b8089f8bc07ab41`。公开仓库重新构建的文件得到相同校验值。每行的三种运行配置产生相同的完整输出。以下中位数以毫秒计，倍数等于第九阶段耗时除以发布版八槽位耗时。

| 查询顺序 | 第九阶段，两槽位 | 发布版，两槽位 | 发布版，八槽位 | 倍数 |
| --- | ---: | ---: | ---: | ---: |
| 前三个模块循环 | 233.79 | 244.35 | 23.93 | 9.77 |
| 八个模块循环 | 214.96 | 218.02 | 26.91 | 7.99 |
| 按模块连续读取 | 23.24 | 23.61 | 23.65 | 0.98 |
| 两个模块交替 | 27.48 | 28.38 | 29.99 | 0.92 |

这次复测中，八槽位配置在三个和八个模块的循环中减少了重复解码。按模块分组或只交替两个模块时，两槽位已能复用所需模块。
