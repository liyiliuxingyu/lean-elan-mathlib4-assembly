LeanAsm · 把 Mathlib 的一个函数链接为 Linux 程序

这是 x86-64 的离线重建包。请完整解压到简短的可写路径，保留原文件和清单。Windows 建议使用 NTFS。

Windows x64
双击 Win7-Test.cmd 或在命令行运行 Win7-Test.cmd --batch。输入只需要解压后的文件。脚本在新建的 PIE-数字-数字 目录中重建 Windows 和 Linux 的建库、链接工具，再生成 ELF 文件 xor3 并核对其字节。Windows 主机不直接执行这个 Linux 文件。请查看 Report.txt 和 Refusals.log。Windows 7 x64 兼容性需在目标系统上执行本测试，静态检查和其他 Windows 上的自测都不能代替它。

Linux x86-64
保留 ZIP 的执行权限，或解压后运行 chmod +x Linux/*。在有执行权限的文件系统上进入目录，运行 sh Linux.sh。需要常用 shell 工具、cmp 和 sha256sum。脚本会在新的 PIE-Linux- 目录重建本机的两个工具、库和示例程序。有 /lib/ld-musl-x86_64.so.1 时直接执行 xor3，缺少时在报告中写明跳过执行。成功执行会写出 Bool.xor3 8/8 mask=0x96，退出值为 150，这是八次布尔结果组成的位掩码。

如何阅读
Original 是两个手写调用文件。Demo 中的 .s 是对应目标文件的 .image64 汇编表示。Sample/Linux 以汇编保留 14 个模块，其中 9 个成为静态库成员，另有 5 个驱动。链接器读取归档中 Mathlib.Data.Bool.Basic 的真实指令，计算 11 处重定位，还会生成调用 write 的 PLT 入口。运行时不要交换两个 .o 的次序。自测故意提交四个错误请求，要求程序拒绝且已有文件不变。

使用范围
lean-link-pie 只接受核定的布局及对应输入。布局包含从 LLVM 参考链接获得的符号绑定和非执行区元数据。重建时从目标文件和静态库读取代码，按规则完成重定位并验证整个成品。生成新布局要使用开发工具链。发行包重建不调用 LLVM、Python 或网络。文件校验用于核对已知来源的内容，请先从独立提供的清单核验 ZIP。
