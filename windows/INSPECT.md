# 用手写 x64 汇编查看 Windows 目标文件

把整份 LeanInspect-Windows-x64 解压到一个新的、可写的本地短路径。三个 EXE 是手写汇编程序。查看目标文件时不用安装 Lean、Python、LLVM 或编译器。支持 Windows x64 上本项目 Lean-Builder 生成的标准 AMD64 COFF 子集。

## 第一次使用

1. 双击 Win7-Test.cmd。看到 PASS 和退出码 0 后，打开新生成的 SelfTest-* 文件夹。
2. 打开 Program.disasm.txt 看字节和指令，打开 Program.s 看可以重新组装的源文件。
3. 把自己的 Direct.obj 或 Program.o 拖到 Inspect-Object.cmd。每次使用一个新的 Inspect-* 目录。只处理可信的本地文件。

也可以在这个目录的命令提示符中执行

```bat
LeanInspect.exe Example.obj ExampleRun
lean-assemble.exe --check ExampleRun\Program.s Example.obj
lean-object.exe --listing Example.obj -
```

## 对照示例

示例的第 4 节包含 27 个字节。文件偏移和节内偏移均以十六进制显示，从 0 开始。节号从 1 开始，用十进制表示。

| 节内偏移 | 文件偏移 | 原始字节 | 含义 |
| --- | --- | --- | --- |
| 00000000 | 000000dc | 48 85 c9 | test rcx, rcx 检查第一个参数 |
| 00000003 | 000000df | 74 11 | 条件成立时跳到节内 0x16 |
| 00000005 | 000000e1 | 48 8b 05 00 00 00 00 | 在链接时填入指向 item 的位移 |
| 00000011 | 000000ed | e9 00 00 00 00 | 跳转到外部符号 worker |

重定位表记录需要填写的字段位置。第一条记录在节内 0x08，第二条在 0x12。它们指向指令内部的四字节字段。符号编号按 COFF 表的十进制索引显示。列表中的 .Lsec 名称指向节符号。文件偏移不等同于程序加载后的内存地址。

## 改一条指令再核对

复制 ExampleRun\Program.s 为 Changed.s。在纯文本编辑器中将唯一的 `test` 指令的两个 `rcx` 改成 `rdx`。保留其余制表符、UTF-8 无 BOM 编码和 LF 换行。使用新的目录名执行

```bat
LeanInspect.exe --assemble-native-only Changed.s Modified
LeanInspect.exe --compare Example.obj Modified\Program.o
lean-object.exe --listing Modified\Program.o -
```

第二条命令应报告文件内容不同，第三条命令可看到第一条指令变成 `48 85 d2`。节校验值也可能随代码变化。原样重新组装时比较仅忽略 COFF 头中偏移 4 至 7 的时间戳。查看原始时间戳或做逐字节比较时，保留输入副本 Direct.obj。

## 支持范围

- 输入格式限于受支持的 .obj 和 .o 目标文件。请在 LeanAsmStudio 选择 Lean 文件，按默认的目标文件路线构建，拿输出目录中的 Direct.obj 查看。
- 不支持的布局、指令或重定位会导致失败。已有输出目录或文件会被拒绝。失败后用新的目录名重试。
- Program.s 保留重新组装需要的符号、节和重定位表达式。Program.disasm.txt 增加文件位置、原始字节和重定位表，供阅读。查看器不会执行目标文件里的代码。目标文件不能还原被编译器擦除的证明。
- Win7-PE.txt 记录三个 EXE 的 Windows 7 x64 静态检查。目标机上的运行结果以 Win7-Test.cmd 为准。命令脚本还使用系统自带的 cmd、fc 和 findstr。
- 在仓库根目录可用 Python 3.11 以上和面向 Windows x64 的 GNU binutils 执行 `python -B windows/inspect_build.py --out ../InspectBuild` 重新打包。交叉构建时另加 `--prefix x86_64-w64-mingw32-`。
