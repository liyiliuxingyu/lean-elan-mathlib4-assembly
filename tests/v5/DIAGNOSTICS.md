# 诊断 Lean 4.39 证明检查结果

第 138 阶段新增[显式采用命题外延性的可选模式](PROPEXT.md)。默认模式不变。按名查询时，依赖这一前提的成功返回 4。批量结果在 `--with-propext` 模式下增加 `conditional-propext` 行，并在模块末尾单独计数。下文沿用原有模式的统计。

`lean-v5-check` 从第 94 阶段开始支持 `--explain`。它用汇编记录检查在哪一步停止、遇到了哪类声明，以及当时能确定的引用名。原来的类型检查、证明检查和退出码都保留。版本、支持的输入和检查范围见[证明检查说明](proofs.md)。

第 95 阶段扩展了元数据和字面量支持。可在[小自然数示例](SMALL_NAT.md)中比较 `SmallNat.bound` 和 `SmallNat.over`。两条定理都由 Lean 4.39 检查过，手写程序只有在展开到 65 时才会在这组对照中显示 `type literal -`。本文末尾的旧版结果保留作历史对照。

## 用同一条定理做两次检查

在带 v5 示例的 Windows 便携包根目录打开命令提示符，依次运行这两条命令。

```bat
bin\lean-v5-check.exe --explain examples\v5\RelationForward.olean chained
bin\lean-v5-check.exe --explain examples\v5\RelationForward.olean chained RelationTests=examples\v5\RelationTests.olean
```

第一次返回 1。在标准输出中会看到一行以制表符分隔的字段。

```text
issue	type	unresolved	RelationTests.Same
```

检查器正在重建 `chained` 的类型。它找不到可用的 `RelationTests.Same`。第二次提供该定理实际导入的模块，检查通过，退出码是 0，标准输出为空。若将不相干的模块列在命令行上，检查器仍会遵守导入关系。

在 Linux 便携包里也可以让检查器沿导入图查找依赖。

```sh
bin/lean-v5-check --explain examples/v5/RelationForward.olean chained
LEAN_PATH=examples/v5 bin/lean-v5-check --explain examples/v5/RelationForward.olean chained --lean-path
```

如果检查 `RelationTests.olean` 中的 `RelationTests.viaAxiom`，即便能加载所有依赖，仍会得到以下结果。

```text
issue	proof	axiom	RelationTests.unverified
```

这条证明需要尚未验证的公理。检查器不会自动信任它。

## 输出和退出码

把 `--explain` 放在命令的第一个参数位置。单条定理检查失败且已有检查结果时，诊断行写到标准输出。原有错误消息仍写到标准错误。找不到目标定理、输入损坏、用法错误时，可能没有诊断行。只有退出码 0 表示全部所需证明通过。

批量模式支持 `--all`、`--batch`、`--closure` 和 `--library`。只有 `unsupported` 和 `rejected` 两种定理行会追加三个字段。它们依次表示根定理的检查阶段、停止原因和相关引用。成功行、模块顺序、模块统计和退出码保持原样。退出码 1 包括暂不支持、内核拒绝或没有定理。遇到退出码 2 或 3 时舍弃本次不完整的输出。

- `phase` 取值为 `header`、`type` 或 `proof`。后两者对应根定理的类型和证明体。在这个阶段中还可能递归检查其他声明。
- 最后一列显示当前失败路径上能确定的最内层引用。单独的 `-` 表示没有对应的名字或无法安全显示该名字。显示时使用声明名格式器重新验证名称。控制字符会转义。
- 每条未通过的定理只记录一个停止位置。同一条证明可能还有后续障碍。某项出现在多次诊断中，无从据此推断修复它就能让相同数量的证明通过。

| 原因 | 如何解读 |
| --- | --- |
| `unresolved` | 已走完相应的名字查找，没有在可达范围找到引用。优先核对模块版本、导入和 `LEAN_PATH`。 |
| `ambiguous` | 多个可达的外部模块提供了这个名字。 |
| `resolution` | 名字、查找预算或声明记录的检查没有完成。无法断言声明不存在。 |
| `axiom`、`opaque`、`quotient` | 检查遇到了公理、不透明声明或商类型相关声明。 |
| `inductive`、`constructor`、`recursor` | 遇到了归纳声明、构造器或递归器。结构、参数、层级、安全标志和计算规则中的一项未获验证。 |
| `declaration`、`arguments` | 声明头、定义、层级参数或实参未能重建。 |
| `expression`、`metadata`、`literal` | 表达式、元数据或字面量超出当前处理范围，或字段检查失败。 |
| `circular`、`reference-limit` | 依赖重新指向正在检查的声明，或引用深度达到上限。 |
| `expression-limit`、`kernel-limit`、`environment-limit` | 表达式或层级的深度和访问预算、内核资源或全局环境容量不足。第 125 阶段的 `kernel-limit` 也包括编号检查的栈保护和中间表达式深度上限，见[三例 UInt 回归](CONGRUENCE.md)。 |
| `kernel` | 内核未接受重建的类型或证明。被引用的声明未通过时，外层定理会标成 `unsupported`。 |

这些结果描述当前实现的检查范围。不能据此判断命题为假。检查包含多种候选结构的声明时，一次内部尝试失败不会直接覆盖最终结果。[入口和递归引用](../../lean4/cache-check.s)在每个栈帧保留独立的原因和只读名字地址。[输出程序](../../lean4/cache-batch.inc)在释放检查用对象、核对活动对象计数后才生成这一行。诊断不会向全局环境加入新声明。

## 比较两份报告

以下示例在 Linux 仓库根目录运行。也可在 Windows 的 cmd 下用相同参数和本机路径。保留二进制重定向的原始字节，标准错误另行保存。完整导入列表的输入格式见[全库检查](proofs.md#带导入的全库检查)。

```sh
checker=build/lean4/lean-v5-check
export LEAN_PATH=/copy/Lean-4.39/lib/lean
printf 'Init.Prelude\000Init.Coe\000Init.Notation\000Init.SizeOf\000Init.Tactics\000Init.Core\000' > roots.nul
"$checker" --library --lean-path < roots.nul > before.tsv
"$checker" --explain --library --lean-path < roots.nul > details.tsv
python3 -B tests/v5/explain_report.py details.tsv --baseline before.tsv --out report
```

这个样本含暂不支持的声明，两次检查的预期退出码都是 1。[汇总工具](explain_report.py)逐行去掉诊断附加字段并检查原始字节是否一致，再核对每个模块的统计。输出到新目录，生成 `MODULES.tsv`、`REASONS.tsv`、`REFERENCES.tsv` 和 `SUMMARY.tsv`。省略 `--baseline` 时只检查输入格式和统计的一致性。只有对照已知完整的原报告才能发现整段模块缺失。

## 实测范围

在 Windows x64 上用第 93 和第 94 阶段的检查器复查同一份 4.39 开发快照中的六个 Init 模块。还复查了 Windows 便携包中的 32 份 v5 样本。每一行都与上一阶段同样参数下的原始输出逐字节比较过。两种输入模式有重叠，应分开统计。

| 检查集合 | 定理记录 | 通过 | 暂不支持 | 内核拒绝 | 其中未解析引用 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 六个 Init 模块单独检查 | 662 | 71 | 591 | 0 | 412 |
| 六个 Init 模块含导入 | 662 | 260 | 402 | 0 | 0 |
| 32 份随包样本单独检查 | 477 | 345 | 132 | 0 | 70 |
| 32 份随包样本含导入 | 477 | 420 | 57 | 0 | 0 |

在六个 Init 模块里，加载依赖后保留了原来通过的 71 条，另有 189 条通过。仍暂不支持的 402 条中，314 条停在归纳声明，34 条停在元数据，32 条遇到公理，16 条遇到商类型相关声明，2 条停在字面量，2 条遇到不透明声明，实参与表达式预算各 1 条。最常出现的名字包括 `SizeOf`、`propext` 和 `OfNat`。

[合成回归用例](explain.py)还检查查找冲突、缺少间接依赖、重复使用同一序列化地址、内核拒绝、输出缓冲区边界、非法报告和原始结果不一致等情况。运行 `python3 -B tests/v5/explain.py build/lean4/lean-v5-check` 即可独立复验。
