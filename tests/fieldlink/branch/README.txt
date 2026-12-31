两条指令，八组输入

请先独立核对 ZIP 的 SHA-256，再解压到可写的短路径。不要运行来源不明的改动。
在 Windows x64 双击 Flip.cmd。在 Linux x86-64 进入包目录执行 sh Flip.sh。
若解压工具未保留执行权限，先运行 chmod +x Linux/lean-*。
每次会建立新的 Condition-* 目录，成功时 Report.txt 有三行 PASS。

Windows 和 Linux 目录各包含完整的 Mathlib.Data.Bool.Basic 汇编。
Basic.s 是第 151 阶段的模块 07355。Modified.s 只改 Bool.xor3 里最后一条
条件传送指令的条件，cmove 变为 cmovne。两个对象逐字节比较只有一处变化。
Windows 对象的偏移为 0x680，Linux 对象为 0xf1。字节 44 变为 45。

lean-fields 先组装完整目标文件，lean-slice 再按符号提取 36 字节的函数。
Prefix.inc 和 Suffix.inc 给它配上独立目标文件所需的节和符号。
lean-link 或 lean-link-elf 用同一个 Main.o 链接两个版本。两次 call 的位置、
目标和机器码一致。只运行与已知 SHA-256 一致的小程序。程序没有加载完整的 Mathlib。

编号 i = 4a + 2b + c，每个返回值占退出码的第 i 位，最低位是输入 000。
原版得到 150，二进制写作 10010110。实验版得到 40，二进制写作 00101000。
当 a 与 b 相同，条件传送之前 eax 中是 c，edx 中是 0。否则 eax 是 0，edx 是 1。
最后的 test 检查 c 是否为零。原版在 c 为零时采用 edx，实验版在 c 为一时采用 edx。
因此实验版计算的是 (a XOR b) AND c。变化只影响这里的样例机器码，Lean 定义和证明文件原样保留。

delta.json 给出对象、调用者、程序和工具的 SHA-256，表中偏移为十进制。
Windows EXE 的代码字节变化后，PE 校验和也从 49248 变成 49504。
Linux ELF 的可执行文件只变一个字节。Windows 7 SP1 x64 仍需实机运行。
