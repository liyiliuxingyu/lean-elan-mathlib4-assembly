# 从 Mathlib 平移函数追到最终的 CALL

[TranslatedSquare.lean](../examples/TranslatedSquare.lean) 计算平移后的平方。先将抛物线向右平移 a 个单位，再在 x 处求值，得到 (x − a)²。输入 a = 3、x = 13 时，结果是 100。输入 a = −4、x = 7 时，结果是 121。

## 先运行程序

本地有三份独立的归档。源码库提供构建脚本、[固定数据](../tests/translate/results.json)和核对程序。大包留在本地。每条命令都在相应包的内层目录执行。

| 文件 | 快速入口 | 内容 |
| --- | --- | --- |
| LeanAsm-Translate.zip | Windows 用 `Win7-Test.cmd`，Linux 用 `sh Linux.sh` | 独立的汇编运行时、示例、C、两种目标格式和可查看调用的离线网页 |
| LeanAsm-Studio-169-x64.zip | `Open-Translate.cmd` 或 `Test-Translate.cmd --batch` | 现代 Windows x64 的 Lean、Mathlib、Elan、编译窗口和合并静态库 |
| LeanAsm-Mathlib-169-x64.tar.gz | `sh Test.sh --verify` | Linux x86-64 musl 的静态库、五个可运行程序和重链接脚本 |

可从源码仓库根目录运行下面的命令。只提供已有的包也可以。核对程序顺序读取归档，不执行里面的程序。请先确认用作参照的源码版本可信。

```sh
python -B tests/translate/verify_release.py --portable LeanAsm-Translate.zip --windows LeanAsm-Studio-169-x64.zip --linux LeanAsm-Mathlib-169-x64.tar.gz
```

在便携包的 Windows 命令提示符试两条生成路线。两条命令都输出 100 和 121。Linux 使用 `./Linux/Object` 和 `./Linux/Listing`。输入必须成对，每个整数的范围为 −23170 到 23170。程序遇到错误时保留之前已写出的行，退出码为 2。这个范围保证示例使用的小整数不会溢出。Lean 中的公式适用于任意整数。

```bat
Windows\Object.exe 3 13 -4 7
Windows\Listing.exe 3 13 -4 7
```

在 Windows 完整套件中进入 `Lean-Builder`，分别给两个命令指定新目录。

```bat
LeanFieldBuild.exe examples\TranslatedSquare.lean Fields
LeanFieldBuild.exe --clang examples\TranslatedSquare.lean Intel
Fields\Program.exe 3 13 -4 7
fc /b Fields\Program.o Intel\Program.o
fc /b Fields\Program.exe Intel\Program.exe
```

第一条路线由 Lean 生成 C，Clang 产生 COFF，再按节、符号和重定位等字段恢复为 `.field64` 文本。另一条路线先用 Clang 输出 Intel 语法再汇编。两个 `Program.s` 的内容和用途不同。本次实测两条路线重建的 `Program.o` 相同，最终的 `Program.exe` 也相同。阅读机器指令请打开 `Program.disasm.txt`。

## 编译一个真实的 Mathlib 函数

在便携包里打开 `Example/Input.c`。这是 [闭包调用编译器](../tools/C-APPLY.md) 的零基编号 3290，来自 `Mathlib.Algebra.Group.Translate`。它读取群字典里的减法，把 x 和 a 交给 `lean_apply_2`，然后用 `lean_apply_1` 把差交给平方函数。独立程序只实现这个例子需要的槽位。完整程序使用标准整数群和 Lean 4.39 运行时。

下面的命令在便携包中演示单个 C 函数直接生成机器码。专用编译器和字段工具都拒绝覆盖已有输出。前者识别它自己生成的有限指令序列，后者保留对象各字段。它们都无法从机器码复原被删去的注释、变量名和证明。

```bat
mkdir trace
Windows\lean-c-apply.exe --coff Example\Input.c trace\T.o
Windows\lean-c-apply.exe --recover trace\T.o trace\T.s
Windows\lean-c-apply.exe --assemble trace\T.s trace\Back.o
fc /b trace\T.o trace\Back.o
Windows\lean-fieldview.exe list trace\T.o trace\Instructions.txt
Windows\lean-fieldview.exe dump trace\T.o trace\T.field64
Windows\lean-fieldview.exe build trace\T.field64 trace\Fields.o
fc /b trace\T.o trace\Fields.o
```

使用 GNU as 重组 `Translation.s` 的物理节布局允许不同。独立包另外对比了两份程序的运行结果。使用 Python 与同一版 GNU binutils 可在包中执行 `python -B Rebuild.py NewBuild` 复建两份程序及目标。Windows 和 Linux 各自核对 11 个产物。

## 哪个函数真正进入程序

`@[extern]` 将示例固定到当前构建的四参数符号 `lp_mathlib_translate___redArg`。Lean 的 `translated_square` 通过 `translate_apply` 和 `pow_two` 确认定义的数学意义。原生符号匹配、调用约定和机器码需要另验。此次在 `l_evaluatePair` 找到以下位置。地址均以本次链接结果为准。

| 平台 | 第一个 CALL | 第二个 CALL | 同一个目标 |
| --- | --- | --- | --- |
| Windows x64，RVA | 0x181f | 0x1847 | 0x71d00 |
| Linux x86-64，装载前地址 | 0xa7dd58 | 0xa7dd80 | 0xa7f870 |

例如 Windows 的第一条 `e8 dc 04 07 00` 使用小端的 32 位相对位移。将 0x181f 加上指令长度 5，再加 0x704dc，就得到 0x71d00。可在 `Index.html` 对照图像、原始字节与调用表。页面在本地计算预览，实测行来自已运行的程序。

| 实测项 | Windows | Linux |
| --- | ---: | ---: |
| 新静态库的成员数 | 55,632 | 55,632 |
| 本次加入的闭包包装函数 | 9,663 | 9,663 |
| 更新的引用位置 | 18,798 | 18,840 |
| Mathlib 基本程序中的包装函数 | 5,885 | 987 |
| 平移程序中的包装函数 | 5,886 | 988 |
| Dispatch 中的包装函数 | 9,663 | 9,663 |
| Dispatch 中核对的直接调用位置 | 17,197 | 17,197 |

使用相同平台的编号集合做差，平移程序只多出 3290。静态库仍保留旧成员布局。旧入口改名并从导出索引移除，调用和取地址的位置重新指向新目标。两种格式都保留第 166 阶段的 33,854 个初始化替换。观察程序读了 33,402 个实际链接的标志，五次计数为 0、6,994、6,994、33,402、33,402。两个系统的逐行表相同。

## 可重复的核对

以下示例使用第 166 阶段同平台的合并库 `Base.a`，第 167 阶段的索引 `Inputs/Apply.tsv` 和同一次输出 `Objects`。输出位置必须为空或尚未创建。将 `coff` 改为 `elf` 时也要更换基础库。含有符号表、重定位及编译工具的材料均须来自可信版本。

```sh
python -B tools/apply_archive.py coff Base.a Inputs/Apply.tsv Objects Split --external
python -B tools/apply_archive.py coff Base.a Inputs/Apply.tsv Objects New
python -B tools/check_apply_archive.py coff Base.a Split/LeanFiltered.a New/libLeanAsm.a Inputs/Apply.tsv Objects Report.json
python -B tests/translate/linked.py Program.exe Program.map Inputs Objects Retained --mode shift --driver Program.o
```

独立检查器对照原始索引、剥离的库、最终成员和各批目标。链接审核还需要链接器生成的映射和对应的驱动目标，ELF 添加 `--elf`。使用 `python -B windows/build_reloc.py --out View --fieldview --front-elf` 或 `make -C linux front-fieldview` 构建支持前置 ELF 节头表的查看器。用 `python -B tests/translate/verify_fields.py VIEW Objects NewCheck` 替换 VIEW 为查看器路径，可做字段往返、指令清单和 8 类异常输入检查。两台宿主逐字节核对 19,326 个目标，共列出 692,863 条指令，核对 34,394 个重定位。

三个包分别见 [Windows 套件说明](../windows/translate/README.txt)、[Linux 重链接说明](../linux/translate/README.txt) 和[独立运行时说明](../tests/translate/kit/README.txt)。全部 9,663 个函数使用构造的输入做了 19,326 次调用试验，包括独占和共享对象。平移数值试验另有 6 个程序，每个运行 14 组，逐行核对 528 行输出，包含边界、负数、非法输入和部分输出。完整 Windows SDK 面向现代系统。便携包中的 5 个 PE 通过 Windows 7 SP1 x64 静态筛查并附有离线自测，尚缺 Windows 7 真机结果。
