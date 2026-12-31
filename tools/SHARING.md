# 第 155 阶段 · 在汇编检查器中复用共享子证明

[新增记录](../tests/v5/sharing/Gains.tsv) · [验收数据](../tests/v5/sharing/results.json) · [字节图解](../tests/v5/sharing/Index.html) · [上一版内核对照](../tests/v5/PROPEXT.md)

## 先做一次离线复验

在本地完整解压 `LeanAsm-Proof-Sharing.zip`，使用可写的短路径。Windows x64 运行 `Win7-Test.cmd`，Linux x86-64 执行 `sh Linux.sh`。脚本会新建一个 Check 目录，生成两个平台的检查器并在本机运行对应版本。应看到 7 行 PASS 和退出码 0。原有的 `lean-v5-check` 仍作独立对照。这个小包不用安装官方 Lean、Python 或 GCC。

打开 Index.html。拖到第 14 层，观察左右两个参数各自所在的 8 字节。原本都引用上一层。切到错误样本，只有文件偏移 2024、2025、2026 改变，右参数指向命题变量，失去所需的证明类型。网页展示已记录的结果，重跑需要使用自测脚本。错误样本仅供汇编检查器测试，请勿导入官方系统。

| 验证对象 | 结果 |
| --- | --- |
| 原版检查器 | 样例 5 条中 4 条严格通过，doubled 达到环境限制 |
| 共享版检查器 | 5 条全部严格通过，官方 Lean 报告 doubled 无公理依赖 |
| 错误引用 | 4 条通过，doubled 被内核拒绝 |
| 额外公理样例 | 严格通过 3 条，显式允许 propext 时再通过 6 条，3 条仍不支持 |
| 跨平台重建 | 34 份 Windows COFF、33 份 Linux ELF，其中 26 个 ELF 成员组成运行时库。两端均核对 PE、ELF 和库的摘要 |

本机是 Windows x64 10.0.26200.9168，Linux 测试在隔离的 x86-64 客体中运行。小包的 5 个预制 Windows 工具和新构建的检查器通过 [PE 静态检查](../windows/audit.py)，共 3 个系统 DLL、55 个不同的导入函数。Windows 7 SP1 x64 仍待实机复验。完整编译工具链和下面的 Python 开发脚本面向现代系统。

## 共享的边界

[样例生成器](../tests/v5/sharing.py)从 x 开始，让下一层等于 `both t t`。展开 14 次会写出 16,384 个 x 和 16,383 个 both。编译后的表达式保留重复引用。对同一节点反复递归解码会消耗语法和环境预算。

[共享实现](../lean4/cache-sharing.inc)只缓存一次验证中**已成功解码**的节点。查找时核对当前映射视图、序列化地址和剩余语法深度。只检查本帧登记的节点。嵌套声明有各自的起点，返回时逆序恢复桶头并释放额外引用，失败也会清理。刚性检查、实际证明和记录字段探索分别处理。类型推断、转换判断以及未完成的解码结果都不缓存。

固定表有 4,096 个桶、至多 16,384 项。至多检查六个候选，表满或未命中便照常解码。命中仍计一次预算。原来的深度 256、表达式预算 65,536 和环境上限 512 均保留。开发测试覆盖单槽、单桶竞争和 17 组变异输入，包括循环、越界和错误绑定。原来的 38 个程序及 7 个 Elan 别名仍可按原方式构建。Windows 基线的 206 个文件逐字节相同。

## 12,120 个模块上的结果

| 模式 | 第 138 阶段 | 第 155 阶段 | 本次变化 |
| --- | ---: | ---: | ---: |
| 严格通过 | 15,077 | 15,163 | +86 |
| 仅在允许 propext 时通过 | 12,591 | 12,787 | +196 |
| 仍不支持 | 558,136 | 557,854 | −282 |
| 拒绝 | 0 | 0 | 0 |
| 合计 | 585,804 | 585,804 | 0 |

新增记录分布在 110 个模块。LeanSDK 新增 58 条严格及 138 条有条件通过，Mathlib 为 27 和 54，batteries 为 1 和 4。逐项按名启动新进程，严格通过返回 0，有条件通过返回 4 并写出公理提示。以官方 Lean 4.39 重新运行 [AxiomEdges](../tests/v5/AxiomEdges.lean) 的六组导入，所有通过记录的公理集合分别为空或只有 propext。直接读取与独立打包的 8,166,129,705 字节输入在同一公理策略下生成相同的 51,641,304 字节报告。

统计单位是模块内的定理记录。官方对照核验公理依赖，无法单独证明汇编实现的健全性。原来已通过的条目全部保留。资源消耗变化会使不支持记录的首个诊断位置发生变化。仍有 536,017 条首先受归纳类型支持限制。请保留 `unsupported` 与 `rejected` 的区别。当前工具只验证 Lean 的有限子集。

## 从源码重建

命令从仓库根目录运行，输出目录使用新名称。Windows 需要 Python、MinGW 的 GNU as 和 ld。Linux 需要 Make、Python 与 GNU 目标工具。

```bat
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_shared.py --base win-base --view win-view/lean-fieldview.exe --out win-share --stress
mkdir scratch
python -B tests/v5/sharing.py win-share/lean-v5-share.exe win-base/bin/lean-v5-check.exe --toolchain SDK --scratch scratch --stress win-share/lean-v5-share-small.exe win-share/lean-v5-share-collide.exe --export Cases
```

将 SDK 换成含 bin 和 lib/lean 的固定版本目录。在 Linux 上用相同的脚本，按实际文件名传入两个检查器，并用 `--sample Cases` 复用已编译的样例。单独的 ELF 构建目录保存调试符号。用于跨平台比较的 Rebuilt 文件去掉了调试符号，与采用同样选项的 GNU ld 结果完全相同。

```sh
make -C linux -j2 share-fields share-stress
mkdir scratch
python3 -B tests/v5/sharing.py build/lean4/lean-v5-share build/lean4/lean-v5-check --sample Cases --scratch scratch --stress build/lean4/lean-v5-share-small build/lean4/lean-v5-share-collide
```

离线自测包由 [share_kit.py](share_kit.py) 根据[固定摘要](../tests/v5/sharing/pins.json)生成。按顺序传入 win-base、win-share、Linux 的 build/lean4、已解压的第 154 阶段 GUI 小包、Windows 的 lean-link-elf.exe、GUI 小包 Linux 自测输出、Cases、含六个 Init 依赖及报告的第 138 阶段 ExtProof 样例、SDK 的 Lean 许可证目录和新的 ZIP 路径。脚本会校验每个输入，样本或工具发生变化时停止。

## 查记录与复跑全库

```sh
python3 -B tests/v5/sharing_report.py Search.html
python3 -B tests/v5/verify_sharing.py --reports REPORT/Strict.tsv REPORT/Direct.tsv REPORT/Packed.tsv --baseline REPORT/Baseline/Strict.tsv REPORT/Baseline/Direct.tsv --reference REPORT/Reference/Mathlib REPORT/Reference/Lake.All REPORT/Reference/Leanc REPORT/Reference/LeanChecker REPORT/Reference/LeanExport REPORT/Reference/LeanIR --out Audit
```

将 REPORT 换成已解压的 `LeanAsm-155-Reports.zip` 目录。第二条命令在既有报告上重算每个模块的计数和新增集合，并逐项核对官方公理依赖。若要用完整开发包重新执行检查器，可用下面的命令。请按实际位置替换路径。需要 64 位系统，打包输入及官方编译器会占用较多内存。

```bat
python -B tests/v5/verify_sharing.py --inventory KIT/Kernel-Replay/MODULES.tsv --lib SDK/lib/lean --checker win-share/lean-v5-share.exe --compiler SDK/bin/lean.exe --baseline REPORT/Baseline/Strict.tsv REPORT/Baseline/Direct.tsv --named --jobs 2 --out Again
```

原始模块顺序与第 138 阶段一致。完整打包输入通过管道读取。源码、配方、摘要与新增记录保存在 Git，完整离线包与全库报告保存在本地。
