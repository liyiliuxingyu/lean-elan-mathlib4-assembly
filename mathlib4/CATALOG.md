# 跨压缩归档查询声明

`mathlib-catalog` 为一组本地 `.ltar` 建立可重复使用的声明索引。索引记录声明种类、完整名称和来源归档，不保存解包后的 `.olean`。构建时按命令行顺序逐个解码归档。名称查询只映射索引文件，导出证明时才解码命中的模块。

从仓库根目录构建。下面的例子适用于包含 `Mathlib.Data.Set.Defs` 的缓存集。

```sh
make
build/mathlib4/mathlib-catalog build mathlib.idx /path/to/cache/*.ltar
build/mathlib4/mathlib-catalog stats mathlib.idx
build/mathlib4/mathlib-catalog lookup mathlib.idx Set.ext Set
build/mathlib4/mathlib-catalog term mathlib.idx Set.ext > Set.ext.tsv
```

| 命令 | 输出和使用条件 |
| --- | --- |
| `build INDEX ARCHIVE...` | 成功后在指定位置生成索引，或原子替换已有的同格式索引。每个输入文件须包含唯一一个可解码的 LGZ 类型 `.olean`。构建失败时已经发布的索引仍可读取。 |
| `stats INDEX` | 列出输入归档数、已索引声明记录数、超出查询名称语法的记录数。同名声明在记录数中分别计数。 |
| `lookup INDEX NAME...` | 每个命中输出三列 TSV，依次为种类、输入名称、建索引时的绝对归档路径。缺失时输出两列 `missing` 和输入名称。结果按参数顺序排列，重复查询保留。同名声明取输入顺序靠前的归档及该模块内靠前的记录。 |
| `term INDEX THEOREM` | 重新打开命中的归档，比较完整归档的 XXH64 与构建时的记录，核对当前模块中的名称、种类，再输出与 `mathlib-ltar --term` 同格式的类型与证明图。归档路径失效或内容已改变时返回错误。 |
| `terms INDEX THEOREM...` | 按参数顺序输出。每个定理先输出 `theorem<TAB>名称`，随后是与单条命令逐字节相同的证明图。重复名称保留。缺失项输出 `missing<TAB>名称` 并继续，有缺失时返回 1。遇到非定理或读取错误时停止并返回 2，已输出的记录保留。 |

批量命令默认保留最近使用的两个模块，环境变量 `MATHLIB_CATALOG_CACHE_MODULES` 可将槽数设置为 1 到 64。每次载入时核对整个归档的指纹，命中时读取已核对的内存快照。所有常驻解码映像按页取整后的总预算为 64 MiB，单个超过预算的模块可独占缓存。逐出后再次访问须重新读取归档。[替换规则](CATALOG-LRU.md) · [三模块与八模块计时](CATALOG-ASSOCIATIVITY.md)

`lookup` 的结果反映构建时的内容。源归档移走后仍能查到原路径。归档集合、内容或位置更新后可重跑 `build`。索引本身可放在其他目录。路径输出中的制表符、换行、反斜杠及其他 ASCII 控制字节以 `\xHH` 转义。`lookup` 和 `term` 成功返回 0，指定声明缺失返回 1，参数、I/O、格式错误和把非定理交给 `term` 时返回 2。

若想同时读取本阶段移植的配对函数和上游逆函数定理，可以使用公开的 `Mathlib.Data.Nat.Pairing` 归档。在项目根目录执行以下命令。

```sh
cache=$(mktemp -d)
curl -fLsS https://lakecache.blob.core.windows.net/mathlib4/f/836f4072582cbc3e.ltar \
    -o "$cache/836f4072582cbc3e.ltar"
build/mathlib4/mathlib-catalog build "$cache/pairing.idx" "$cache/836f4072582cbc3e.ltar"
build/mathlib4/mathlib-catalog lookup "$cache/pairing.idx" Nat.pair Nat.unpair_pair
build/mathlib4/mathlib-catalog term "$cache/pairing.idx" Nat.unpair_pair > "$cache/unpair_pair.tsv"
build/mathlib4/mathlib-catalog terms "$cache/pairing.idx" Nat.unpair_pair Nat.pair_unpair > "$cache/both.tsv"
```

在该版本上，两个查询分别返回定义和定理，单独读取 `Nat.unpair_pair` 时导出 761 行类型与证明记录。这个归档和所用上游生成代码的校验方式见[配对函数对照](PAIRING.md)。

## 名称与文件格式

名称解析复用 `mathlib-olean` 的代码。一个名称最多含 64 个分量，数字分量支持 0 到 2⁶³−1。例如 `A.007` 和 `A.7` 对应同一个数字分量，`A.«7»` 对应字符串分量。带点的字符串分量可写成 `A.«has.dot»`。合法的序列化名称如超出可查询范围，会计入 `unqueryable`。指针无效、名称前缀成环或声明记录损坏时，构建报错。

当前磁盘格式 `MLCAT002` 依次存放 64 字节文件头、模块记录、声明记录、哈希槽表和字节区。名称按从根到叶的顺序编码，每个分量区分字符串或数字，字符串保留字节长度。查询先用 XXH64 选择槽，再比较完整键。槽数为二的幂，表的装填率至多为一半。文件记录使用小端整数和相对偏移。读取器检查段长度，并在探查时检查记录和路径的边界。

新索引在每条原有 40 字节记录的种类字段低三位保存声明种类，高位保存该声明在模块数组里的原始序号。不可查询的名称仍占用原始序号。读取证明时，程序按序号定位，逐分量比较完整名称，再检查种类、类型和证明记录。序号越界或名称不符时，命令返回错误。已有的 `MLCAT001` 索引继续按完整名称扫描模块，重跑 `build` 可原子升级。两个版本在相同输入下的文件长度相等。[索引兼容性与计时](CATALOG-ORDINAL.md)

缓存兼容范围为本项目固定的 Lean 4.19.0 Linux x86-64 格式。另对固定版本 `Mathlib/Data/Nat/` 下全部 80 个模块逐条核对声明种类、来源和定理导出结果。[跨归档查询计时](CATALOG-CORPUS.md) · [自然数模块清单与复现命令](CATALOG-NAT-CORPUS.md)

## 批量读取实测

在清单固定的 80 个自然数模块上，按模块分组分别运行两个批量入口，再将全部 3,134 个定理交给一次跨归档查询。去掉新增的分组行后，共 709,180 行类型与证明记录，与第七阶段程序逐条读取的输出逐字节一致。测试覆盖缓存读取与图导出，未执行内核证明检查。

在同一 Linux x86-64 环境，预热一轮后交替运行两种方式七轮，标准输出重定向到 `/dev/null`。读取 `Mathlib.Data.Nat.Pairing` 的全部 35 个定理时，第七阶段分别启动 35 个进程的中位耗时为 45.00 ms，第八阶段在一个进程内批量读取为 3.61 ms。计时包含进程启动、索引读取、归档解码和图输出，排除下载和建索引。
