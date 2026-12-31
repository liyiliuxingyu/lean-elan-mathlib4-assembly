LeanAsm 152 | 从两个起始程序重建工具与链接输入

解压整个 ZIP 到较短的本地可写路径。先对照交付记录检查 ZIP 的 SHA-256。
样例目录需要约 1 GB 可用空间。所有文件只在本机处理，无需安装 Python。
每次自测都建立新的 Fields-* 目录。请保留 Report.txt 和错误日志。

在 Windows x64 双击 Win7-Test.cmd，或从命令提示符运行 Win7-Test.cmd --batch。
在 Linux x86-64 运行 sh Linux.sh。若解压工具未保留权限，请先在包根目录运行
chmod +x Linux/lean-fields Linux/lean-link-elf。需可执行的文件系统。

两种系统使用同一套 .field64 汇编输入。Windows 从两个程序生成 17 个对象、
7 个 PE 和 5 个 ELF 工具。Linux 使用两个本机程序重建 17 个对象和 5 个 ELF。
自测还包括带压缩调试节的三个 musl 启动对象、Windows 和 Linux 各 14 个
Lean 与 Mathlib 示例模块、29 个 Windows 链接库和三个启动对象。两个宿主
都核对完整输出和原件摘要。成功时 Report.txt 有六行以 PASS - 开头的记录。
Windows 7 SP1 x64 已做静态检查，仍待系统实测。请在目标机记录返回码和报告。

可在浏览器中离线打开 Frames.html，比较 Mathlib.Data.Bool.Basic 的指令和栈
展开记录。对应汇编在 Sample/Windows/src/Mathlib.Data.Bool.Basic.s。
Changed.txt 和 Legacy.txt 只用于静态错误测试。

完整 Linux 包还包含 Full.cmd 和 Full.sh。建议解压后另留 20 GiB。在 Windows
执行 Full.cmd --batch，或在 Linux 运行 sh Full.sh。除样例以外，还将从全部
12,120 个模块和 172 个运行时对象链接七个 Linux 程序，成功后报告有八行 PASS。
从 Windows 只能构建这些 Linux 程序。实际运行需要匹配的 Linux x86-64 musl 系统
和 Shared.sha256 所列的动态库。使用 sh Smoke.sh 结果目录 已验证的系统根目录
可进行附带的执行测试。保留包内所有许可文件，只处理可信的汇编与目标文件。
