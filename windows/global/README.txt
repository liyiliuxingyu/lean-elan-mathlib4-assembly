LeanAsm 172   ·   Windows x64 离线编译套件
=============================================

解压 LeanAsm-Studio-172-x64.zip 到可写的短路径，保留 LeanAsm 下面的目录结构。
请为解压、编译和两份新生成的程序预留 22 GiB 空间。套件面向现代 Windows x64。
使用前核对整个 ZIP 的 SHA-256。运行自己编写或信任的 Lean 代码。

第一次使用

    Test-Global.cmd     从汇编生成测试程序，逐个调用 15,011 个全局访问函数
    Open-Global.cmd     查找 C 和汇编并按编号下载目标文件
    Global\LeanAsm-Global\Pick.cmd    按编号生成两个目标、字段和指令清单
    Global\LeanAsm-Global\Win7-Full.cmd    独立便携工具全量自测

建议先试 14384。原函数访问 Mathlib 中的邻域滤子。第一次调用触发初始化，
第二次读取已保存的结果。Test-Global.cmd 会把每个函数的初始状态写入
Globals-*\Execution.txt，对照 Checks\Live.txt 校验。程序按固定顺序已初始化
所需模块。首次访问的状态只对这次运行顺序有效。完整输出位于 Lean-Builder。
链接映射为 Program.map。Checks\Accesses.tsv 记录每个编号的预期状态。
本版本沿用第 171 阶段的离线查询页，页面中的编号和输入保持一致。

    Open-Translate.cmd  在编译窗口打开平移示例与 Lean 定理
    Test-Translate.cmd  编译、比对两条路径，运行 9,663 个闭包包装函数
    Translate\LeanAsm-Translate\Index.html    图像、实测表与调用地址
    Test-Portable.cmd   只测试独立平移包，支持 Windows 7 SP1 x64 自测

示例会调用 Mathlib.Algebra.Group.Translate 中的平移函数。
输入 3 和 13 得到 (13 − 3)² = 100，输入 −4 和 7 得到 (7 + 4)² = 121。
Lean 证明适用于任意整数。命令行接受 −23170 到 23170，越界或缺参返回 2。
库函数的 ABI 与机器指令经过独立对照，Lean 定理本身没有证明编译器的正确性。
完整程序使用标准群实例与 Lean 运行时。独立小包使用精简字典与汇编实现的回调。
直接在 Lean-Builder 打开命令提示符，可用以下命令编译和运行。

    LeanFieldBuild.exe examples\TranslatedSquare.lean MyShift
    MyShift\Program.exe 3 13 -4 7

其他入口

    Open-Rows.cmd       在图形窗口打开杨辉三角和数学证明
    Test-Rows.cmd       编译两条路线，运行样例并核对每行的和
    Open.cmd            在窗口打开条件判断示例
    Open-Objects.cmd    查看 Windows 与 Linux 目标文件
    Test.cmd            检查对象、编译、预览、越界和错误证明

自测命令都支持 --batch。双击时会停在结果处。每次运行都在自己的工具目录
下新建输出目录。Test-Rows.cmd 的输出目录名以 Binomial- 开头。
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

静态库的 33,854 个初始化定义由 lean-c-init 直接从 C 生成。
另有 9,663 个闭包包装函数由 lean-c-apply 生成。
15,011 个全局访问入口由 lean-c-global 生成。依赖的其余定义
来自已验证的原生汇编库。保留归档中的旧函数体以维持原成员布局，改名后不再
提供原来的入口。对示例的链接映射和最终字节复核确认旧入口未进入最终映像。
工具链仍包含 Lean、Elan、Clang、LLD 和运行库，不需要预先在系统里安装它们。

检查资料放在 Checks 下面。Guard-Counts.json 来自独立的运行记录程序，分别
记录启动之前、Lean 初始化之后、两次 Init 调用之后、首次与第二次 Mathlib
调用之后的标志。Observed.tsv 逐行列出编号、名称和 5 个时点的 0 或 1。
SDK.sha256 核对基础环境，SHA256SUMS.txt 覆盖包内其余初始文件。
请把自定义修改和新生成的输出另存，方便日后对照。

完整套件需要现代 Windows。Windows 7 SP1 x64 请先运行 Test-Portable.cmd 或 Win7-Test.cmd。
前者测试平移程序，后者测试 Win7\LeanAsm-Init 的初始化工具。两者无需完整 SDK。
也可在 Global\LeanAsm-Global 下运行 Win7-Full.cmd 验证全局访问工具。
用现代浏览器打开 Win7\LeanAsm-Init\Index.html 可逐个对照 33,860 个 C 函数
和它们对应的汇编。自测已在现代 Windows 上运行，Windows 7 仍待实机验证。
