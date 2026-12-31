# 检查结构体的依赖字段和投影

[汇编入口](../lean4/cache-structure.inc) · [Lean 样例](../tests/v5/Telescope.lean) · [检查程序](../tests/v5/structures.py) · [验收数据](../tests/v5/records/fixture.json)

手写汇编现在可以沿着先前的字段检查后续字段的类型。全库严格模式核对了 12,120 个模块中的 585,804 条声明。第 155 阶段有 15,163 条通过，本次有 23,825 条通过，增加 8,662 条。通过项全部与官方结果一致，561,979 条仍不支持，拒绝 0 条。

## 从一个例子看检查过程

以 Telescope.Family.ok 为例，字段的类型引用了更早的字段，不能把所有字段当成彼此独立的值。检查器按声明顺序引入参数和字段，检查每个定义域的层级以及结论。内核在投影上验证对象所属的类型和字段编号，再代入先前的投影。对 Prop 结构体只接受证明字段。

[内核](../lean4/core-structure.inc)处理字段、投影约简和结构体的 η 规则。[声明缓存](../lean4/cache-declarations.inc)只在当前根声明内复用成功结果。相同形状的两个结构体仍要核对各自的身份。[Owner](../tests/v5/owner.py)提供 8 项专门测试。

支持单构造器、非递归、无索引的结构体，含 1 到 16 个字段、至多 8 个层级和 8 个参数。更一般的归纳类型仍需其他路径。

把 Wide.f15 的编号从 15 改成 14，编号仍在有效范围内，但 Telescope.many 依赖最后一个字段。检查器拒绝这条证明，其余 28 条通过。

## 离线复验

完整解压本地 LeanAsm-Proof-Records.zip 到可写目录。Windows x64 双击 Win7-Test.cmd，Linux x86-64 运行 sh Linux.sh。每次保留新的 Check 目录。应有 7 行 PASS 且退出码为 0。两端分别核对 34 份 COFF、33 份 ELF 对象以及静态库重建结果。Windows 7 SP1 x64 已检查 PE 版本和静态导入，仍待实机运行。

[离线图解](../tests/v5/records/Index.html)展示已保存的样例。它不会在浏览器里执行证明检查。所有故意损坏的映像只供本项目的检查器读取。请勿将它们导入官方 Lean。

## 从仓库构建

在仓库根目录运行下列命令。准备 Python 3.11、GNU Binutils、可写的空目录 scratch 和一份独立的 SDK 副本。SDK 使用 Lean 4.39.0-nightly-2026-12-19。构建目录须使用未占用的路径。Windows 使用 x86-64 MinGW 工具。

### Windows x64

```text
python -B windows/build.py --tests --with-linker --out win-base
python -B windows/build_reloc.py --fieldview --out win-view
python -B windows/build_shared.py --base win-base --out win-share --stress
python -B windows/build_records.py --base win-base --out win-records --view win-view/lean-fieldview.exe --stress
python -B tests/v5/structures.py win-records/lean-v5-records.exe win-share/lean-v5-share.exe --toolchain SDK --scratch scratch --stress win-records/lean-v5-records-small.exe win-records/lean-v5-records-collide.exe
```

### Linux x86-64

```sh
make -C linux -j2 records-fields records-stress
python3 -B tests/v5/structures.py build/lean4/lean-v5-records build/lean4/lean-v5-share --toolchain SDK --scratch scratch --stress build/lean4/lean-v5-records-small build/lean4/lean-v5-records-collide
```

已有小包时，可将最后一条命令的 `--toolchain SDK` 换成 `--sample Examples`，把 Examples 指向完整解压出的样例目录。此方式复用已保存的官方输入。

## 怎样读结果

Telescope.lean 中的 29 条定理，上一版通过 1 条，本版通过 29 条。两种公理策略各复验 72 个变异样本。官方 Lean 对所有样例定理均报告无公理依赖。按名称检查、映射文件和打包输入的结果一致。附加的两个构建把表达式缓存限制为一个槽位或一个桶，用于排查容量和冲突造成的错误复用。

显式允许 propext 时，依赖它的定理单独记录。unsupported 表示规则或资源超出范围，不能据此推断命题真假。全库数据在 strict_only 中单列，仅统计严格模式。
