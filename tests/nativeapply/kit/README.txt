LeanAsm 168   /   x86-64  ·  独立汇编闭包运行时

打开 Index.html 可以离线查看 9,663 个函数。先看 3290 的两次闭包调用，
再选 1516，看第 17 个位置为何需要指针数组。浏览器需要支持 DecompressionStream。
页面只读内置数据，实际执行请用对应系统的程序。

Windows 7 SP1 x64 和较新的 Windows
---------------------------------
解压到新的可写目录，双击 Win7-Test.cmd。结果写入新建 Check-* 目录的 Report.txt。
Windows 7 做过静态兼容检查，尚无 Windows 7 系统实测记录。
Windows 11 x64 已执行。无需另装 Lean、Python 或运行库。
在解压目录的 PowerShell 中可单独运行

    .\Windows\Object.exe 3290
    .\Windows\Listing.exe 3290
    .\Windows\Object.exe

Linux x86-64
------------
解压并保留可执行权限。运行 sh Linux.sh 或单独使用

    ./Linux/Object 3290
    ./Linux/Listing 3290
    ./Linux/Object

两个平台的编号均从 0 到 9662。省略编号会执行全部函数。
Object 直接链接从 Lean 生成的 C 函数提取的目标文件。
Listing 从相同目标文件恢复汇编，再用 GNU as 汇编并链接。
两条路径分别运行 19,326 次，检查 24,766 次回调和 109,824 个夹具对象。
Sample 3290 expects "PASS row 3290, 2 trials, 4 callbacks, 14 objects".
Stress 检查对象深度、最大闭包参数数、跨页分配与计数边界。
Shared 让四个执行单元访问同一个闭包，检查回调、返回值和最后一次释放。

可选的源码复建
--------------
测试程序本身由 x86-64 汇编编写。可用 Python 3.10+ 和 GNU as、ld 从源码复建。
在解压目录执行 python -B Rebuild.py New-Run，Linux 可以使用 python3。
New-Run 须为新目录。脚本用包内的汇编编译器重新生成 9,663 个目标和汇编，
从源文件重新组装运行时及测试入口，比较所有调用、成品、摘要和失败用例。
参考工具链固定，使用不同版本的 GNU binutils 可能得到不同摘要。
Source/tests/nativeapply/Oracle.c 是与完整 Lean 运行时对照的独立测试，
未链接进上述四个程序。只允许在本运行时内分配和释放同一对象图。
支持构造器、闭包和标记整数。完整 Lean 运行时、语言前端和证明内核另行提供。
测试使用构造的输入，不表示重新证明了 Mathlib 的定理。
