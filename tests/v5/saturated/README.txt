LeanAsm 164  |  深层表达式检查  |  Windows x64 与 Linux x86-64

先做离线自测

1. 把整个 ZIP 解压到可写的短路径，保留全部子目录。
2. Windows 双击 Win7-Test.cmd。命令行运行 Win7-Test.cmd --batch 可取消末尾暂停。
   Linux 请在允许执行程序的目录解压，保留可执行位，运行 sh Linux.sh。
3. 应有 10 行 PASS，退出码为 0。检查日志在新建的 Check-* 目录。每次自测
   都重建 35 个 Windows 目标文件和 34 个 Linux 目标文件，分别链接并核对
   程序摘要。只运行当前系统的程序。
4. 在浏览器打开 Index.html，对照 36 条定理和真实回归案例。页面展示已经
   保存的结果。运行证明检查器请使用上面的命令。

如何解读报告

New.tsv 有 28 条 checked、8 条 unsupported、0 条 rejected。深度值 255
表示字段已经到达上限。本版核对这些节点及其子树，再交给原有内核验证。
深度超过 384 或一次遍历超过 4,096 个饱和节点会触发 kernel-limit。
超过计算步数时也可能出现同一原因。超限不对定理真假作判断。

Examples/Depth.lean 是可信输入。请勿把 Invalid、Signature 中刻意改动的
二进制样例交给官方 Lean。这两组只给随包的汇编检查器做负例测试。

运行后可在解压目录复验单条声明。把下面的 Check-123-456 改为实际目录。

set "LEAN_PATH=%CD%\Examples"
Check-123-456\lean-v5-depth.exe --explain Examples\Depth.olean Depth.bind207 --lean-path
Check-123-456\lean-v5-depth.exe --explain Examples\Depth.olean Depth.bind208 --lean-path

第一条退出码为 0。第二条在类型检查阶段超限，退出码为 1。
遇到 --with-propext 条件成立时，单项查询使用退出码 4。自测还会核对
ExtProof.olean 的严格模式和显式允许该公理后的结果。

环境和范围

Windows 自测只需系统命令和随包程序，无需 Python、Lean、网络或编译器。
Windows 7 SP1 x64 只做 PE 版本、系统 DLL 和静态导入核对，仍待实机验证。
Linux 需要 sh、mktemp、cmp、sha256sum 等基础工具。
示例基于 Lean 4.39.0-nightly-2026-12-19。扩展检查器只处理受支持的构造。
请在运行前核对 ZIP 的 SHA-256。包内清单用于发现意外更改。
上游许可证位于 LICENSES，原项目的许可证位于 LICENSE。
