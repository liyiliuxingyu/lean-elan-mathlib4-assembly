# 检查带默认策略的参数

[汇编入口](../lean4/cache-default.inc) · [Lean 样例](../tests/v5/Default.lean) · [检查程序](../tests/v5/defaults.py) · [验收数据](../tests/v5/defaults/fixture.json)

检查器读取 autoParam 的类型和封闭语法，不运行默认策略。这个程序预先信任固定版本 Init.Prelude 中的 20 个数据构件，并对三份映像核对位置与 SHA-256。此假设独立于是否允许 propext。

## 从一个例子看检查过程

autoParam 让参数在调用处可以省略。检查器先核对实际定义，确认它在类型 A 和语法数据上返回 A。然后检查封闭的策略语法、层级、字段和实际证明。不会执行其中的策略，也不会根据同名声明或缓存中的散列值直接接受证明。

只有 Lean 4.39.0-nightly-2026-12-19 的三份 Init.Prelude 映像中预先列出的 20 个数据构件可走这条路径。除了文件摘要，还检查声明所属映像和位置。这个信任边界只适用于本程序，不能将它的结果直接并入较早检查器的严格通过数。

修改类型的层级时，Default.carrier 的类型检查失败。另一个负例用 b = c 的证明代替 a = b 的证明，Default.remember 被拒绝。两次都还有 20 条通过。

## 离线复验

完整解压本地 LeanAsm-Proof-Defaults.zip 到可写目录。Windows x64 双击 Win7-Test.cmd，Linux x86-64 运行 sh Linux.sh。每次保留新的 Check 目录。应有 10 行 PASS 且退出码为 0。两端分别核对 35 份 COFF、34 份 ELF 对象以及静态库重建结果。Windows 7 SP1 x64 已检查 PE 版本和静态导入，仍待实机运行。

[离线图解](../tests/v5/defaults/Index.html)展示已保存的样例。它不会在浏览器里执行证明检查。所有故意损坏的映像只供本项目的检查器读取。请勿将它们导入官方 Lean。

## 从仓库构建

在仓库根目录运行下列命令。准备 Python 3.11、GNU Binutils、可写的空目录 scratch 和一份独立的 SDK 副本。SDK 使用 Lean 4.39.0-nightly-2026-12-19。构建目录须使用未占用的路径。Windows 使用 x86-64 MinGW 工具。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_records.py --base win-base --out win-rules --stress --rules
python -B windows/build_records.py --base win-base --out win-defaults --view win-view/lean-fieldview.exe --stress --defaults
python -B tests/v5/defaults.py win-defaults/lean-v5-defaults.exe win-rules/lean-v5-rules.exe --toolchain SDK --scratch scratch --stress win-defaults/lean-v5-defaults-small.exe win-defaults/lean-v5-defaults-collide.exe
```

### Linux x86-64

```sh
make -C linux -j2 defaults-fields defaults-stress
python3 -B tests/v5/defaults.py build/lean4/lean-v5-defaults build/lean4/lean-v5-rules --toolchain SDK --scratch scratch --stress build/lean4/lean-v5-defaults-small build/lean4/lean-v5-defaults-collide
```

已有小包时，可将最后一条命令的 `--toolchain SDK` 换成 `--sample Examples`，把 Examples 指向完整解压出的样例目录。此方式复用已保存的官方输入。

## 怎样读结果

Default.lean 中的 21 条定理，上一版通过 2 条，本版通过 21 条。两种公理策略各复验 100 个变异样本。官方 Lean 对所有样例定理均报告无公理依赖。按名称检查、映射文件和打包输入的结果一致。附加的两个构建把表达式缓存限制为一个槽位或一个桶，用于排查容量和冲突造成的错误复用。

显式允许 propext 时，依赖它的定理单独记录。unsupported 表示规则或资源超出范围，不能据此推断命题真假。本页给出固定样例的结果，不外推全库覆盖率。
