# 用 Mathlib 的布尔运算写一个八位加法器

项目的 [x86-64 汇编读取器](c-flow.inc)可以处理 Lean 生成的带局部跳转的标量函数。这个例子分别从同一个 C 模块生成 `Bool.xor3` 和 `Bool.carry` 的目标文件。两个对象都不需要先改名，直接用项目的 Windows 或 Linux 链接器和[入口程序](../tests/uint64/scalar/adder/Entry.s)组合。

## 先做一次加法

解压 `LeanAsm-Add8.zip`，从根目录运行对应平台的程序。包内 [说明](../tests/uint64/scalar/adder/Guide.txt) 介绍便携自测和完整重建。GitHub 源码目录中的 `Adder.html` 是模板，打包程序会把结果和源码实际填入 `Demo.html`。

| 加数与进位 | Windows | Linux | 输出 | 和 |
| --- | --- | --- | --- | --- |
| 7 + 8 | `Windows\Add8.exe 7 8` | `./Linux/add8 7 8` | `15 0` | 15 |
| 255 + 1 | `Windows\Add8.exe 255 1` | `./Linux/add8 255 1` | `0 1` | 256 |
| 255 + 255 + 1 | `Windows\Add8.exe 255 255 1` | `./Linux/add8 255 255 1` | `255 1` | 511 |

输出的两项依次为低八位和输出进位。第一个参数和第二个参数各占一个字节，第三个参数可省略，默认为 0。无参数时遍历所有 131,072 种组合。`--all` 写出全部结果。程序退出码 2 表示输入无效，3 表示内部比对或输出失败。

从最低位开始，每一步都把相同的三个输入位交给两个函数，先写入和的一位，再把新进位传给下一位。这样共调用 16 次。手写入口最后独立执行一次整数相加校验结果。把两个对象的分组对调会导致程序返回 3。

- [Lean 证明和参考程序](../tests/uint64/scalar/adder/Oracle.lean)先验证一位等式，再用归纳法证明任意位宽下的逐位加法。运行它得到八位输入的所有结果。这里没有形式化验证机器码。
- 对照程序使用完整模块中 Clang 生成的两段机器码和[适配入口](../tests/uint64/scalar/adder/Reference.s)。Windows 读取无重定位的代码节，Linux 丢弃无关节。对照程序和手写编译器产生的程序都逐行比较同一份 Lean 输出。
- 便携版 `Win7-Test.cmd` 和 `sh Test-Add8.sh` 使用随包工具重建、回读并链接两个对象。Windows 另从六份汇编重建读取器、链接器和入口。Windows 11 x64 和离线 Linux x86-64 虚拟机已跑过这些测试。Windows 7 x64 仅检查 PE 和导入，待实机运行自测。

## 三种目标文件与一条独立编译路径

固定 Lean 4.39 的提交为 `d633083e56e123dccdbeb6ca4e392fa47ad54e5a`。使用配套 SDK 在独立目录重新编译 `Mathlib.Data.Bool.Basic`。输入 Lean 文件 7,243 字节，产生 C 文件 10,768 字节，六份 Lean 编译产物与配套 SDK 逐字节相同。

下表分别记录完整 C 模块直接编译、Clang 输出汇编后组装、从对象恢复汇编再组装的结果。每个平台内三份文件相同。最后一列另列只链接了两个独立导出和入口的加法器大小。

| 目标 | 完整模块大小 | 三个对象共同的 SHA-256 | 独立程序 |
| --- | ---: | --- | ---: |
| Windows x64 COFF | 7,521 | `d340a77157a120e62540116615d275c8a62b924072b7873532d4ea5703597b4c` | 6,656 字节 |
| Linux x86-64 ELF | 8,072 | `43a054aa97f1e3e694d40bb3df1cf057a7dffadd214ee3b04ebc420c9e8dd850` | 2,880 字节 |

`lean-c-flow` 直接读取所选函数的 C 定义，沿用[上一阶段的标量接口](SCALAR.md)。参数和结果使用 64 位寄存器，在读取时按声明的位宽截断。两份新对象的指令可以和原模块不同。独立程序按行为与 Lean 比较，链接结果和相同输入对象经 GNU 工具链产生的可执行文件逐字节相同。离线页可以在上述几种汇编之间切换。

## 局部跳转的范围

上一版只能处理结构化分支。Lean 在 `xor3` 等函数中复用了分支末尾的代码，并用 `goto` 进入带标签的块。新目标保留旧有编译选项，单独启用 `C_FLOW`。

1. 在函数体尾部索引最多 32 个 `v___jp_N_:` 块。标签可以按任意顺序存放，跳转图必须无环。每个标签至少从入口到达一次。
2. 顶层最多声明 16 个 `v___y_N_` 形参槽。只接受同位宽的已赋值变量，赋值序列后必须立即跳转。别名引用当前栈上的不可变值。
3. 在跳转处按当前绑定展开目标块，禁止从目标块直接访问已离开的分支局部变量。离开该路径时恢复作用域。每个函数最多展开 128 条边，另受编译栈和代码缓冲区限制。
4. 重复、未定义、不可达或循环标签，缺失绑定、越界及错误类型均拒绝。仍不处理任意 C、可变对象和一般循环。

[固定清单](../tests/uint64/scalar/LIBRARY.tsv)保留上一版预期。`--flow` 仅提升 [7 个新通过项](../tests/uint64/scalar/check_library.py)。从 9,250 个 C 文件按既有签名规则选出的 216 项中，200 项通过，分布于 79 个模块。原有 193 个 Windows 对象和单函数程序保持相同。仍有 11 个未支持调用、3 个异常或不可达路径及 2 个循环。此样本无法表示整个 Mathlib 的移植比例。

每个平台将这些函数与 Clang 编译的原 C 函数体对照 106,515,995 次。其中 `Mathlib.*` 有 60 个模块的 153 项，共 87,833,883 次。另用[整数模型](../tests/uint64/scalar/check_scalar.py)与[跳转测试](../tests/uint64/scalar/check_flow.py)核对 103 个小程序的 729 组输出和 175 个无效输入。

## 从源码构建

在独立工作区使用 Python 3.12 和已有的 GNU 工具。[Windows 构建说明](../windows/README.md)列出工具依赖。设置 `MATHLIB` 为配套源码副本，`FULL` 为第 119 阶段完整包内的 LeanAsm 目录。下列输出目录须为新目录。

```bat
python -B windows\build.py --tests --with-linker --out out\native
python -B windows\build_c_u64.py --flow --tools out\native\bin --out out\flow
set "T=tests\uint64\scalar"
python -B %T%\prepare.py --adder --source "%MATHLIB%\Mathlib\Data\Bool\Basic.lean" --tools out\native\bin --full "%FULL%" --out out\sample
python -B windows\build_add8.py --tools out\native\bin --compiler out\flow\lean-c-flow.exe --source out\sample\Reference\Mathlib\Data\Bool\Basic.c --out out\link
python -B %T%\check_scalar.py out\flow\lean-c-flow.exe out\native\bin\lean.exe --flow --out out\model
python -B %T%\check_module.py --adder --module out\sample\Module\Windows\Direct.o --driver out\link\entry.o --expected out\sample\Reference\Expected.txt --out out\control
```

库级验证按[原有步骤](SCALAR.md#库样本与独立验证)传入 C 文件根目录。把编译器改为 `out/flow/lean-c-flow.exe`，增加 `--flow`，另指定新输出目录。

将 `out/sample` 的内容复制到 Linux，运行下列命令。也可直接指定离线包的 `input.c` 和 `Module/Linux/Direct.o`。

```sh
make -C linux -j2 test-add8 ADDER_C=out/sample/Reference/Mathlib/Data/Bool/Basic.c ADDER_ELF=out/sample/Module/Linux/Direct.o ADDER_OUT=out/linux
```

把 `out/linux` 复制回 Windows，保留文件内容和大小写，生成带有离线对照页的压缩包。

```bat
python -B tests\uint64\scalar\adder\package.py --compiler out\flow --linker out\link --tools out\native\bin --linux out\linux --reference out\sample\Reference --module out\sample\Module --license "%MATHLIB%\LICENSE" --out out\LeanAsm-Add8.zip
```
