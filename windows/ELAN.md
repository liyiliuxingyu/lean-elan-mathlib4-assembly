# 从汇编重新链接 Windows 版 Elan 4.2.4

现代 Windows x64 使用整合包里的 `Elan-4.2.4`，也可以将 `LeanAsm-Elan-4.2.4-Windows-x64.zip` 解压到 `Lean-4.39` 旁边。先运行 `Elan-4.2.4\Elan-Test.cmd`。它只写入新建的测试目录，使用同包编译器，检查工具链选择、正确程序和错误证明。测试不需要安装管理器、修改用户 PATH 或联网。

在整合包根目录打开新的 PowerShell 窗口。以下设置只在该窗口内生效。

```powershell
$env:ELAN_HOME = Join-Path $PWD 'Elan-4.2.4\LocalHome'
$env:ELAN_TOOLCHAIN = (Resolve-Path '.\Lean-4.39').Path
.\Elan-4.2.4\bin\elan.exe dump-state --no-net
.\Elan-4.2.4\bin\lean.exe --version
.\Elan-4.2.4\bin\lake.exe --version
.\Elan-4.2.4\bin\lean.exe --run .\Elan-4.2.4\examples\Platform.lean 100
```

三个入口使用相同的程序字节，文件名决定管理器或代理模式。工具链路径应指向 Lean 安装根目录。将代理本身选为工具链会产生递归。4.2.4 在列出以绝对路径保存的目录覆盖项时可能报 `invalid toolchain name`。需要用 `override` 时，可先用 `toolchain link` 为独立的工具链指定名称。取消环境变量后，普通 Elan 命令会恢复其默认配置及下载行为。

要从现成的 `.s` 和清单恢复整个程序，见[785 份汇编和内置链接器](ELAN-LINK.md)或 [GNU 参考构建](ELAN-ASSEMBLY.md)。下文记录如何从 Rust 与原生依赖第一次导出汇编，以及如何生成对照程序。

## 重建范围

[上游 Elan](https://github.com/leanprover/elan/tree/227caca133724d5516bee25c2aeb3e609478f2d8) 主体由 Rust 编写。这条路线和 [Lean 的 C 后端](RUNTIME.md)、[手写的 Elan 子集](../elan/)使用不同的输入。`Elan-Windows-x64.zip` 里的 `reports/UNITS.tsv` 把每个处理单元映射到可汇编的 `module.s`、COFF 文件 `module.o` 和带重定位的 `module.disasm.txt`。

| 输入 | 本次实测 |
| --- | --- |
| Rust | 148 个 crate 编译单元、一个主入口和一个分配器单元 |
| 原生依赖 | curl 112 个、zlib 15 个、Zstandard 36 个库成员，按规范化的目标文件去重后为 161 个 |
| 重组结果 | 311 份不同的汇编单元。替换 Rust 归档内对应成员，重新链接并和同一次 Cargo 构建的程序逐字节比较 |
| 保留的输入 | Rust 工具链的 20 个链接输入、3 个导入桩、空的符号锚点、系统和工具链库。构建工具、构建脚本和宿主机插件另计 |

[发射器](emit_assembly.rs)分别调用 rustc 输出汇编和原始目标文件。它也保留 GCC 的汇编输入。分配器取自保存的 LLVM 位码。[重新汇编脚本](elan_native.py)将 16 处单独的 REX.W 前缀与相邻间接跳转放在同一条指令中，保留原始 `emitted.s`，核对重定位和所有 COFF 字节，比较时只屏蔽 COFF 的时间戳。[原生成员检查](elan_c.py)按归档偏移替换相同大小的对象。[打包器](elan_package.py)复查每个成员、归档、反汇编与测试报告。

只对受信任的源代码、工具和工作目录运行这些脚本。Cargo 构建会执行构建脚本，链接记录也包含本机路径和命令行选项。重新链接限于自己刚生成的记录。不要从第三方导入 `link.txt`。换构建目录时，Rust 可能在程序中嵌入不同的路径，验收针对同一工作目录的一对程序。

## 在隔离的工作目录复现

准备 Python 3.11+、Rust GNU x64 工具链、MinGW-w64 GCC、含 `llc` 的 LLVM、MSYS 的 make 和 Perl。使用匹配位码版本的 LLVM。准备上述提交的完整 tar.gz 存档和独立的 Cargo 缓存副本。缓存应含锁文件所需的索引和 268 个 crate 压缩包，可先从同一版本的源码工作副本用 `cargo fetch --locked` 准备。准备本地静态 OpenSSL 前缀可以跳过其构建。这里的 OpenSSL 用于满足构建依赖，统计只纳入最终链接的成员。

在仓库根目录运行。变量代表本机副本，按实际位置修改。新建的工作目录路径宜短，使用 ASCII 且无空格。构建脚本使用 `--locked --offline`，核对源树的 68 个文件及模式、Git 树 ID 和 Cargo.lock 中的校验值。失败后可在相同参数上增加 `--resume`，输入发生变化时另建工作目录。

```powershell
$archive = '..\inputs\elan.tar.gz'
$rust = '..\inputs\rust'
$gcc = '..\inputs\mingw64\bin'
$llvm = '..\inputs\clang64\bin'
$cargo = '..\inputs\cargo'
$msys = '..\inputs\msys\usr\bin'
$ssl = '..\inputs\openssl'
$kit = '..\drop\Lean-4.39'
$d = '..\elan-build'
python -B windows/elan_build.py --archive $archive --rust $rust --mingw $gcc --cargo-home $cargo --msys-bin $msys --openssl $ssl --jobs 2 --out $d
python -B windows/elan_native.py --rust $rust --mingw $gcc --llvm $llvm --source "$d\source" --target "$d\target" --recipe "$d\link.txt" --captures "$d\asm" --cache "$d\cache" --out "$d\native"
python -B tests/export/elan_formats.py
python -B tests/export/elan_check.py --exe "$d\native\elan-init.exe" --kit $kit --out "$d\tests"
python -B windows/elan_notices.py --archive $archive --cargo-home $cargo --rust $rust --mingw (Split-Path $gcc) --out "$d\notices"
python -B windows/elan_package.py --build "$d\native" --notices "$d\notices" --tests "$d\tests" --out "$d\package"
```

在命令间检查 `$LASTEXITCODE`，非零时先处理该步错误。工具目录可以在构建时重复传入 `--msys-bin`。如果 Perl 使用单独的库目录，使用 `--perl-lib` 指定 MSYS 格式的路径。`--reserve-mib` 让耗内存的子进程在启动前等待可用物理内存和提交空间。

[离线测试](../tests/export/elan_check.py)将程序复制为三个入口，使用隔离的用户目录、临时工具链和中文路径。28 项检查覆盖相对路径、目录覆盖、工具链代理、递归限制、运行 Lean 程序及拒绝错误证明。保留 `LICENSES` 下的许可和通知。要把它加入[整合包](COMPLETE.md)，为 `windows/combined.py` 增加 `--elan "$d\package\Elan-4.2.4"`。打包时核对测试使用的 Lean 与 Lake 的哈希。

本次测试没有执行上游安装器、自动更新、在线安装或卸载用户工具链。Windows 7 x64 请单独使用[手写汇编便携版](README.md)及其兼容性自测。
