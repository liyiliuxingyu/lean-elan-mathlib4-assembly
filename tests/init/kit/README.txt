LeanAsm · 第 165 阶段   模块初始化函数
========================================

1. 解压到本机可写目录，保留所有子目录。Windows x64 双击 Win7-Test.cmd。
   快速检查对每种格式处理 1,696 个函数。完整检查在 cmd.exe 中运行
       Win7-Test.cmd --batch --full
   完整检查会保留所有中间文件。建议预留 1 GB 可用磁盘空间。
   每次都会另建 Check-... 目录，打开其中的 Report.txt 核对 8 项结果。
   Windows 7 SP1 x64 只做了静态兼容性核查。仍需在实际 Win7 上运行本程序。
   本包包含编译器和测试程序，无需安装 Lean、Python 或 C 编译器。

2. 双击 Pick.cmd，按回车查看 Mathlib.Data.Nat.Basic 的初始化函数。
   也可输入 0 到 33859。8612 是 Mathlib 总入口，依赖调用有 8808 次。
   程序会另建 Function-... 目录。Input.c 是 Lean 生成的一个函数片段。
   coff.o 与 elf.o 分别使用 Windows 和 Linux 的 x86-64 调用约定。
   打开 coff.s 和 elf.s 查看从目标文件恢复的汇编。用相应的 -again.o 做逐字节核对。
   文件较大时只显示保存位置。链接目标文件还需要匹配的运行库和依赖定义。

3. 用新版浏览器离线打开 Index.html，按模块名或函数名搜索。双击命令文件
   独立于浏览器运行。旧浏览器可以用文本编辑器查 Library.tsv 的第一列编号。
   仅查看网页不会执行本机程序。网页从已验证的归档数据中提取文件。
   Windows 和 Linux 命令行工具从输入的 C 片段生成新文件。

4. Linux x86-64 使用保留权限的解压工具，再在本目录运行
       sh Linux.sh
   如解压时执行位丢失，先运行
       chmod +x Linux/lean-* Linux/Direct Linux/Assembled
   脚本使用 sh、cmp、sha256sum、mktemp 等常用工具，直接进行完整检查。

5. 测试从 Mathlib 总入口出发，沿 143174 次调用访问 32448 个由本项目
   生成的初始化函数（对照组分别用 Clang 和 GCC 编译）。2178 个外部目标使用受控替身。四种场景分别是全部成功
   和在第一次、中间、最后一次外部调用处返回错误。每次都检查重复进入行为。
   这里检验调用顺序、错误返回和引用计数。完整数学库的全局值和证明内容另行验证。
   Checks/SDK.json 和 Imports.json 记录独立的 Windows 真实 Lean 运行库测试。
   这些测试使用的官方 DLL 未随包分发。详细复现步骤见仓库 tools/C-INIT.md。

LICENSE 和 LICENSES 记录项目及输入来源的许可证。SHA256SUMS.txt 用于检查解压完整性。
请先将整个 ZIP 的 SHA-256 与发布记录核对，然后再运行包内工具。
