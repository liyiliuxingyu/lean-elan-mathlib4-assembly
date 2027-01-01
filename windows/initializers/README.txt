LeanAsm 166   ·   Windows x64 离线编译套件
=============================================

解压 LeanAsm-Studio-166-x64.zip 到可写的短路径，保留 LeanAsm 下面的目录结构。
请为解压、编译和两份新生成的程序预留 18 GiB 空间。套件面向现代 Windows x64。
使用前核对整个 ZIP 的 SHA-256。运行自己编写或信任的 Lean 代码。

第一次使用

    Open-Rows.cmd       在图形窗口打开杨辉三角和数学证明
    Test-Rows.cmd       编译两条路线，运行样例并核对每行的和
    Open.cmd            在窗口打开条件判断示例
    Open-Objects.cmd    查看 Windows 与 Linux 目标文件
    Test.cmd            检查对象、编译、预览、越界和错误证明

两个自测命令都支持 --batch。双击时会停在结果处。每次运行都在 Lean-Builder
下面新建输出目录。Test-Rows.cmd 的输出目录名以 Binomial- 开头。
从第 0 行开始编号。第 5 行是 1 5 10 10 5 1，和为 32。第 12 行的和为
4096。程序接受 0 到 18，超过范围时以状态 2 退出。源文件中的 row_total
用 Mathlib 的 Nat.sum_range_choose 证明任意自然数行号的公式。

编译你的文件

把一个 .lean 文件拖到 Lean-Builder\Build-File.cmd 上。需要运行的程序请定义
main。也可以在 Lean-Builder 打开 cmd，给每个命令传入不同的新目录。

    LeanFieldBuild.exe examples\BinomialRows.lean FromObject
    LeanFieldBuild.exe --clang examples\BinomialRows.lean FromIntel
    FromObject\Program.exe 5 12 18
    fc /b FromObject\Program.exe FromIntel\Program.exe

Program.c 是 Lean 产生的 C。Direct.obj 是编译 C 所得的 Windows 目标。
FromObject\Program.s 使用 .field64 保存节、符号和重定位等字段。
FromIntel\Program.s 是 Clang 的 Intel 语法汇编。两条路线分别重组出
Program.o，再链接 Program.exe。可读机器指令位于 Program.disasm.txt。

这次更改了哪些部分

静态库的 33,854 个初始化定义由 lean-c-init 直接从 C 生成。依赖的其余定义
来自已验证的原生汇编库。保留归档中的旧函数体以维持原成员布局，改名后不再
提供原来的入口。对示例的链接映射和最终字节复核确认旧入口未进入最终映像。
工具链仍包含 Lean、Elan、Clang、LLD 和运行库，不需要预先在系统里安装它们。

检查资料放在 Checks 下面。Guard-Counts.json 来自独立的运行记录程序，分别
记录启动之前、Lean 初始化之后、两次 Init 调用之后、首次与第二次 Mathlib
调用之后的标志。Observed.tsv 逐行列出编号、名称和 5 个时点的 0 或 1。
SDK.sha256 核对基础环境，SHA256SUMS.txt 覆盖包内其余初始文件。
请把自定义修改和新生成的输出另存，方便日后对照。

完整套件需要现代 Windows。Windows 7 SP1 x64 请先运行 Win7-Test.cmd。
这会调用 Win7\LeanAsm-Init 中的独立汇编工具。该自测不需要完整 SDK。
用现代浏览器打开 Win7\LeanAsm-Init\Index.html 可逐个对照 33,860 个 C 函数
和它们对应的汇编。自测已在现代 Windows 上运行，Windows 7 仍待实机验证。
