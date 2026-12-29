同一个定理，两种证明
====================

这里使用两个完整导入 Mathlib 的程序，只有加法交换律的证明不同。

  Left.lean     直接用 Nat.add_comm x y
  Right.lean    对 Nat.add_comm y x 取对称
  Invalid.lean  尝试用 rfl。任意 x 和 y 的加法交换律不能这样证明。

在成品包中，打开 查看证明和机器码.html 可离线浏览已生成的例子和逐文件摘要。
双击 Test-Erasure.cmd 可在本机从源码重复实验。放置方式有两种。

  1. 把 Proof-Lab 和完整包解压出来的 LeanAsm 文件夹放在同一目录。
  2. 把 Proof-Lab 放到 LeanAsm 文件夹内。

需要完整 Windows x64 套件。测试可能持续数分钟，每次约新增 600 MB 文件。
若完整套件在其他位置，可在命令提示符执行下行，把路径替换为实际位置。

  Test-Erasure.cmd --batch "D:\Apps\LeanAsm"

测试把两份有效程序都作为 Program 模块独立构建，逐字节比较输出。
两份源文件不同，编译的 Lean 模块 Program.olean 也应不同。
Program.c、Direct.obj、Program.s、Program.o、Program.disasm.txt 和 Program.exe 在本例中应完全相同。
这项实验只改变证明项。更换会改变编译结果的定义、导入、编译选项或工具链可能产生不同机器码。

脚本会将两个可信程序分别运行一次，参数都是 7 和 2。两次均应打印 22。
第三个例子必须被 Lean 拒绝，并且没有生成 C、目标文件或可执行程序。
结果在新建的 Proof-数字-数字 文件夹中。请保留三个构建日志和两份 Program.olean。
