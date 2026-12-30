# 命题相同，证明不同

把 [ExtProof.lean](ExtProof.lean) 中的 `theorem same` 改成 `theorem same (a : Prop) : a = a := Eq.refl a`。两个版本都能通过固定版本的官方 Lean。原来的证明先构造双向蕴含，再用命题外延性。第二个直接使用自反性。

| 数据 | 使用 propext | 使用 Eq.refl |
| --- | --- | --- |
| 官方 Lean 对 same 的公理报告 | propext | 空 |
| 汇编检查器默认模式 | 未支持 | 严格通过 |
| 显式启用 `--with-propext` | 有条件通过 | 严格通过 |
| .olean.private 和 .olean.server | 两份均有变化 | 两份均有变化 |
| .olean 和生成的 C | 分别逐字节相同 | 分别逐字节相同 |
| AMD64 COFF 目标文件 | 3,076 字节 | 3,076 字节 |
| x86-64 ELF 目标文件 | 2,976 字节 | 2,976 字节 |

每份 C 走三条路线。直接生成目标文件、生成 Clang 汇编后组装、从目标文件还原汇编后重新组装。同一平台的六份对象逐字节相同。两个平台有各自的文件格式、节、重定位和调用约定。恢复出的汇编与编译器输出也可以有不同的标签和指令写法。指令清单供阅读，保留重组信息的文件才供汇编器使用。

证明被擦除，编译产物保留的是模块初始化等运行时代码。要复核证明，请使用匹配版本的完整缓存。

## 离线自测

独立包名为 `LeanAsm-Propext.zip`。完整解压到可写短路径。Windows x64 运行 [Win7-Test.cmd 的源码](../../windows/Propext-Test.cmd) 在包中的版本。Linux x86-64 解压后运行 [Test-Propext.sh](../../linux/Propext-Test.sh)。如果解压工具未保留 ELF 文件的执行权限，先执行 `chmod +x Linux/*`。Windows 7 x64 仅完成静态检查，仍需实机执行。

打开 Index.html 可以在 12 条定理中选择一条，对照包内实测结果。网页提供命令行示例，不会自动启动程序。Windows 在解压目录下的 cmd.exe 中试用以下三条查询。

```bat
set "LEAN_PATH=%CD%\Examples"
Windows\lean-v5-check.exe --explain Examples\ExtProof.olean ExtProof.same --lean-path
Windows\lean-v5-check.exe --with-propext Examples\ExtProof.olean ExtProof.same --lean-path
Windows\lean-v5-check.exe --with-propext Proof-Code\Plain\ExtProof.olean ExtProof.same --lean-path
```

退出码分别为 1、4、0。按名查询遇到有条件通过时，程序另在标准错误输出提示。0 仍表示严格通过。输入错误或调用错误返回 2，所有权异常返回 3。1 也可表示未找到、未支持或拒绝，请检查输出。

批量模式在启用额外前提时使用 `conditional-propext` 行，模块统计末尾增加一列。列顺序为总数、严格通过、未支持、拒绝、有条件通过。出现任何非严格结果时批量退出码为 1。默认模式和 `--explain` 的列数、行为及旧报告保持原状。`--with-propext` 自带诊断，应替代 `--explain`，不能和生成依赖流的 `--pack-library` 合用。

## 汇编规则的边界

[cache-propext.inc](../../lean4/cache-propext.inc) 处理已经解析到具体声明的普通引用。它检查单段名称、声明种类、安全标志、空层级参数、三个绑定器、两个参数的顺序、Iff、Eq 及其层级。重建类型后，检查 Iff 的两条蕴含和 Eq 的自反关系描述符，再让内核核对类型属于 Prop。只有形状和依赖都匹配时才在本次根检查中引入条件。成功记录单列，环境对象在每次根检查后释放。

这项实验把命题外延性作为明确列出的前提。它没有证明公理本身。检查器也没有据此接受 Classical.choice、Quot.sound 或其他同类型公理。包内保留了嵌套名字、混用其他公理、上下文重复引用和同命题不同证明等对照。[回归测试](propext.py) 另外检查 31 处结构改动、6 个错误证明、2 个循环引用与 2 个有效的证明交换。改动只应用于测试程序创建的临时副本。

## 逐条结果

固定版本为 Lean 4.39.0-nightly-2026-12-19，提交 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。按模块名和声明名组成的键比较，保留不同模块中同名定理的各自证明。Windows 11 x64 负责全量重算。Linux x86-64 负责对照小样、完整基础包测试、静态链接与解包复验。

| 来源 | 严格通过 | 额外依赖 propext | 未支持 | 拒绝 |
| --- | ---: | ---: | ---: | ---: |
| Lean SDK | 5,551 | 2,890 | 91,439 | 0 |
| Mathlib | 8,942 | 9,421 | 459,826 | 0 |
| 其余依赖 | 584 | 280 | 6,871 | 0 |
| 合计 | 15,077 | 12,591 | 558,136 | 0 |

12,120 个模块共 585,804 条记录。默认模式与第 125 阶段报告逐字节相同。显式允许 propext 的两种输入方式也逐字节相同。已用 [Lean 的公理收集器](AxiomEdges.lean) 单独核对以上两类成功记录。15,077 条没有公理依赖，12,591 条只依赖 propext。公理集合与类型检查是不同的问题。未支持不代表定理有误，也不能由集合为空反推出证明已通过手写内核。

| 文件或比较项 | SHA-256 |
| --- | --- |
| 默认诊断报告 | `065826760cf9be0c549538033aa8bbf2f31972ef7a160dd13b0b757c42e5af9a` |
| 显式前提报告 | `2d95ba39e465c4f5cb3816204fcaef1e1ad8e2a25ca63db8be10a7f4ba89810e` |
| 逐条公理比较 | `16c8563c0bf746d204791f020e615cbbc92132ad3c8e1e1392d9c6b0671c878b` |
| Windows 检查器 | `32720c85a6ac27de447c1515aa89151a29ef9c9079bc4d23ed1587d1e51f9fed` |
| Linux 检查器 | `2d177e5011d03255e6c6dcd9eac71f6cb1be125cd66e02d2f2026cd5c9a877fc` |
| 独立小包 | `bc417bfcdd4a18f435feb498fba3183c1c950453ff6db934d737cecbbed433c6` |

## 源码复验

用仓库的 [Windows 构建说明](../../windows/README.md)或 [Linux 构建说明](../../linux/README.md)编译检查器。下例在仓库根目录的 PowerShell 中执行。将 `$kit` 设为第 137 阶段 Windows 完整版的解压目录。需要 Python 3.12、GNU 工具及固定工具链。使用空白结果目录，保留大文件所需空间。

```powershell
$kit = (Resolve-Path .\LeanAsm).Path
$sdk = Join-Path $kit 'Lean-4.39'
$lib = Join-Path $sdk 'lib\lean'
$work = (New-Item -ItemType Directory -Path .\recheck138).FullName
python -B windows/build.py --out "$work/build" --tests --jobs 2 --with-linker
$tools = "$work/build/bin"
$checker = "$tools/lean-v5-check.exe"
python -B tests/v5/propext.py $checker --toolchain $sdk --scratch $work --export "$work/Examples"
python -B tests/v5/propext_compare.py --tools $tools --kit $kit --out "$work/Proof-Code"
```

全量复验另行运行。检查器需要完整的 .olean 及相应的私有数据。正式公理对照要读取六组完整导入并写出直接依赖表。`--named` 为每条有条件通过的定理新建进程，可能需要较长时间。仅需比较三个批量报告时可以省略 `--compiler` 和 `--named`。

```powershell
python -B tests/v5/verify_propext.py --checker $checker --lib $lib --inventory "$kit/Kernel-Replay/MODULES.tsv" --compiler "$sdk/bin/lean.exe" --named --jobs 2 --out "$work/Full"
```

[依赖导出](AxiomEdges.lean) 使用固定版本的 Lean 内部接口和完整的私有导入。每个名字对应环境中的一个声明。若多个模块含有同名定理，按每个实际证明的直接引用取公理依赖的并集，保留每个模块的单独记录。输入须为可信的本地缓存。

最后将本阶段 Linux 基础包中的 `bin` 目录记作 `$linux`。Windows 主机上的 [打包程序](propext_package.py) 会核对两端程序、匹配的对照数据和随附许可证，并运行本机自测。

```powershell
python -B tests/v5/propext_package.py --win $checker --elf "$linux/lean-v5-check" --reader "$kit/LeanELF-Windows-x64/lean-elf.exe" --comparison "$work/Proof-Code" --sample "$work/Examples" --notices "$sdk/LICENSES/Lean" --strict "$work/Full/Strict.tsv" --report "$work/Full/Direct.tsv" --scratch $work --out "$work/LeanAsm-Propext.zip"
```
