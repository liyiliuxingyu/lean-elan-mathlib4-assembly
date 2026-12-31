LeanAsm 156 | Elan 汇编小包 | Windows x64 与 Linux x86-64

先核对下载包的 SHA-256。整包解压到可写短路径，保留目录结构。
Windows 双击 Win7-Test.cmd，或在命令提示符运行 Win7-Test.cmd --batch。
Linux 在支持执行的本地目录运行 sh Linux.sh。若解压工具未保留权限，先运行 chmod +x Linux/lean-*。
会创建新的 Elan- 目录。成功时 Report.txt 有五行 PASS，进程退出码为 0。
自测无需 Python、Rust、GNU 编译器或网络。这里的 ELF 不会在 Windows 上执行。

从 Bin 目录开始看
  本项目的工具从 COFF 和 ELF 各五份 .s 重建三对程序。小包不含已链接的这六个程序。
  lean-elan-view 可双向处理 .field64，并显示每条指令对应的字节。
  lean-elfar 根据成员与符号顺序重建 GNU 静态库。
  lean-link-elan 只接受指定布局与 172 项输入。小包检查启动与用法。最后链接需要完整包。

14 个真实输入
  看 Objects.tsv 的编号、归属、字节数、指令条目数、重定位数和摘要。
  先看 Listings/0000.txt 的程序入口，再看 Assembly/0000.s。
  0046 与 0047 属于 Elan 本体库，一个是元数据，另一个包含代码。
  0640 是无符号表的空编译单元，0703 含带前缀的间接 TLS 调用。
  运行后对照 Objects、Export、Listing 三个目录和 Inputs 中的三份 .rlib。
  WrongOrder.txt 和 Occupied.txt 应当显示预期的拒绝信息。

Windows 7 SP1 x64
  只完成静态兼容检查，未在该系统上实测。建议保留新目录下的 System.txt、
  Report.txt 和 Trace.txt，失败时另存控制台的第一条错误。只运行可信文件。
  这套检查覆盖包内四个 Windows 启动工具和重建出的三个 Windows 工具。
  完整 Lean、Mathlib 和 Windows 版 Elan 的系统要求应单独评估。

本包只用于固定版本的本地复验。许可与来源见 Notices.txt。
