LeanAsm  /  在 Windows x64 上查看和重组 Linux x86-64 模块

快速自测

把整个压缩包解压到可以写入的文件夹，再双击 Win7-Test.cmd。
成功时会显示 PASS。新建的 Test 文件夹保存样例源码、清单和目标文件。
Win7-PE.txt 记录系统版本字段和导入表的静态检查。实际兼容性以对应机器上的运行结果为准。
保存自测记录可在本目录打开命令提示符，运行下列命令。

    Win7-Test.cmd --batch > SelfTest.txt 2>&1
    echo %errorlevel%

返回 0 表示通过。自测只调用随包程序和 Windows 系统命令，不需要联网、Python、LLVM 或额外的运行库。

查看模块

双击 Inspect-ELF.cmd 查看 Example.o，或把随项目导出的 Linux .o 文件拖到它上面。
打开新建的 Inspection 文件夹。Listing.txt 显示节内偏移、文件偏移、机器码、Intel 汇编和重定位。
偏移及机器码使用十六进制，RELA 加数保留文件里的有符号十进制值。
Code.s 是可编辑的规范汇编。Rebuilt.o 是重新组装的结果。脚本会逐字节对比原件。

命令提示符

    lean-elf.exe --listing Example.o First.txt
    lean-elf.exe --recover Example.o First.s
    lean-elf.exe --check First.s Example.o
    lean-elf.exe First.s First.o

可复制 First.s，在副本里将 4*rax 改成 2*rax，保留其他格式，另存为无 BOM 的 UTF-8 文件。
将副本组装到新路径，查看新文件的清单，对比偏移 0x0c 处的 lea 指令。
输出文件必须是新路径。查看和重组过程不会加载或运行输入的目标代码。

使用范围

只用于本项目从指定工具链导出的可信 Linux ELF 模块。Windows COFF 请使用 LeanInspect 和 lean-assemble.exe。
普通 ELF 可执行程序、共享库和任意 Intel 汇编均超出这里支持的范围。
完整的 Lean 证明检查仍需要 Lean 环境和对应的声明数据。
