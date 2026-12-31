# 用投影检查结构体消去规则

[汇编入口](../lean4/cache-eliminate.inc) · [Lean 样例](../tests/v5/Rules.lean) · [检查程序](../tests/v5/rules.py) · [验收数据](../tests/v5/rules/fixture.json)

检查器从构造器和投影推导结构体消去器的计算规则。只有规则本身和展开后的证明都通过检查，调用才能成立。这次单独验证了 8 个消去器，并能区分计算规则被改动和证明本身错误。

## 从一个例子看检查过程

消去器告诉内核如何用结构体的各个字段得出一个结果。这里支持非递归、无索引、单构造器的结构体，至多 8 个结构体层级参数、8 个参数和 16 个字段。只接受一个动机、一个分支、非 K 的安全规则。

检查器核对消去器所属的类型、参数、层级、构造器、字段顺序和计算规则。然后使用 [变量移位](../lean4/cache-shift.inc) 构造形如 fun params M f s => f s.0 … s.(k−1) 的项，交给内核重新检查。没有额外的证明公理。

两个负例都影响 Rules.last。Swapped 交换 Wide.rec 规则最后两个引用，检查器停在 recursor。Invalid 保留计算规则，让证明返回 f14，内核拒绝这条证明。两次都还有 22 条通过。

## 离线复验

完整解压本地 LeanAsm-Proof-Rules.zip 到可写目录。Windows x64 双击 Win7-Test.cmd，Linux x86-64 运行 sh Linux.sh。每次保留新的 Check 目录。应有 8 行 PASS 且退出码为 0。两端分别核对 34 份 COFF、33 份 ELF 对象以及静态库重建结果。Windows 7 SP1 x64 已检查 PE 版本和静态导入，仍待实机运行。

[离线图解](../tests/v5/rules/Index.html)展示已保存的样例。它不会在浏览器里执行证明检查。所有故意损坏的映像只供本项目的检查器读取。请勿将它们导入官方 Lean。

## 从仓库构建

在仓库根目录运行下列命令。准备 Python 3.11、GNU Binutils、可写的空目录 scratch 和一份独立的 SDK 副本。SDK 使用 Lean 4.39.0-nightly-2026-12-19。构建目录须使用未占用的路径。Windows 使用 x86-64 MinGW 工具。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_records.py --base win-base --out win-records --stress
python -B windows/build_records.py --base win-base --out win-rules --view win-view/lean-fieldview.exe --stress --rules
python -B tests/v5/rules.py win-rules/lean-v5-rules.exe win-records/lean-v5-records.exe --toolchain SDK --scratch scratch --stress win-rules/lean-v5-rules-small.exe win-rules/lean-v5-rules-collide.exe
```

### Linux x86-64

```sh
make -C linux -j2 rules-fields rules-stress
python3 -B tests/v5/rules.py build/lean4/lean-v5-rules build/lean4/lean-v5-records --toolchain SDK --scratch scratch --stress build/lean4/lean-v5-rules-small build/lean4/lean-v5-rules-collide
```

已有小包时，可将最后一条命令的 `--toolchain SDK` 换成 `--sample Examples`，把 Examples 指向完整解压出的样例目录。此方式复用已保存的官方输入。

## 怎样读结果

Rules.lean 中的 23 条定理，上一版通过 5 条，本版通过 23 条。两种公理策略各复验 89 个变异样本。官方 Lean 对所有样例定理均报告无公理依赖。按名称检查、映射文件和打包输入的结果一致。附加的两个构建把表达式缓存限制为一个槽位或一个桶，用于排查容量和冲突造成的错误复用。

显式允许 propext 时，依赖它的定理单独记录。unsupported 表示规则或资源超出范围，不能据此推断命题真假。本页给出固定样例的结果，不外推全库覆盖率。
