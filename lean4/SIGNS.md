# 从两个 Mathlib 函数到一个符号变化计数器

`+0-++-` 里有三个正号、两个负号和一个零。去掉零得到 `+-++-`。合并连续同号后剩下 `+-+-`，共四段，符号改变三次。全零输入和空串的结果都是零。

完整解压本阶段的 `LeanAsm-Signs.zip`，在包目录运行下列命令。无需安装 Lean 或 Python。

```bat
Windows\SignChanges.exe --trace +0-++-
Windows\SignChanges.exe +-0+0-
Win7-Test.cmd --batch
```

```sh
sha256sum -c SHA256SUMS.txt
sh Test-Signs.sh
chmod +x Linux/signs
./Linux/signs --trace +0-++-
```

第一条带 `--trace` 的命令显示四行。

```text
input    +0-++-
nonzero  +-++-
runs     +-+-
changes  3
```

只输入序列时，程序输出一个十进制数。空串可写为 `""`。允许 0 到 4,096 个半角字符，字符集为 `0-+`。不带参数时程序检查所有长度为八的序列，`--all` 会输出每一行。退出码 2 表示输入无效，3 表示内部结果检查或输出失败。

打开 `Demo.html` 可在本地试算并复制命令。网页不执行本机程序。它一边逐项计算，一边按块查询随包的参考表。每块保留上一块最后一个非零符号，再加入最多七个新字符，不足时补零。

## 程序从哪里来

1. [入口](../tests/uint64/scalar/signs/Entry.s)把字符转换为 SignType 的标签，零、负、正的编号依次是 0、1、2。初始状态为零。
2. [双文件读取器](PAIRS.md)从 `Mathlib.Data.List.SignVariations` 选择两个函数，并从 `Mathlib.Basic.Sign.Defs` 取得相等判断。每读一个输入就调用 Nonzero。非零时，若已见过非零符号，调用 Different 决定是否加一。两个返回值都要通过独立的标签检查。
3. Windows 用 [PE 链接器](../windows/lean-link.s)，Linux 用 [ELF 链接器](../linux/lean-link-scalar.s) 装配入口和两个独立目标。入口按宿主 ABI 传参。把两个函数对调的测试要求程序以 3 退出且不打印结果。便携包内的重建不调用外部 C 编译器。

## 数学证明和程序测试各自覆盖什么

[Oracle.lean](../tests/uint64/scalar/signs/Oracle.lean) 中 `scan_correct` 证明，带有前一个符号的扫描结果等于把该符号放到列表开头再求 `List.signVariations`。通过初始符号为零得到 `variations`，并由 `signs_of_list` 推广到有零元的线性序类型。这个证明针对递推算法，尚未形式化证明 x86-64 指令的正确性。

`Oracle.lean` 还调用 Mathlib 原函数输出 6,561 行结果。每个目标的[程序测试](../tests/uint64/scalar/signs/check_signs.py)比较完整输出、32 组计数和轨迹，以及 11 组非法输入。Windows x64 调用 `Full.cmd "完整包中 LeanAsm 的路径"` 会用固定版 Lean 4.39 检查证明、重建两个模块的 C、重编译相关函数并重新链接。Windows 7 x64 仅做静态检查并附带[便携自测](../tests/uint64/scalar/signs/Win7-Test.cmd)，仍需实机验证。

另用 Clang 生成的两个模块的原始机器码作为对照。[Windows 检查](../tests/uint64/scalar/signs/check_reference.py)在提取前后验证两处 `IMAGE_REL_AMD64_REL32` 的目标均为外部符号 `lp_mathlib_instDecidableEqSignType`，并检查指令未变。更改引用的符号编号必须被拒绝。只检查调用指令和重定位数目可能漏掉目标改变。[Linux 检查](../tests/uint64/scalar/signs/linux.sh)用 GNU ld 从两个 ELF64 模块链接原函数。两份对照程序都需要匹配全部 6,561 行结果。

## 从源码构建

在 Windows 上准备解压后的第 126 阶段实验包。把 PAIRS 设置为 LeanAsm-Pairs 的绝对路径。从仓库根目录运行命令，输出保存在新建的 Result 目录。

```bat
python -B windows\build_signs.py --out Result --tools "%PAIRS%\Windows" --compiler "%PAIRS%\Windows\lean-c-pair.exe" --source "%PAIRS%\Mathlib\Data\List\SignVariations.c" --provider "%PAIRS%\Mathlib\Basic\Sign\Defs.c"
Result\SignChanges.exe --trace +0-++-
```

Linux 从仓库根目录构建。使用同一实验包中的两个原始模块作对照。

```sh
make -C linux -j2 test-signs PAIRS_DIR="$PAIRS" SIGNS_OUT="$PWD/Result"
./Result/signs --trace +0-++-
```

发行包生成器见 [package.py](../tests/uint64/scalar/signs/package.py)。它还会核对第 126 阶段实验包、原函数输出、两套链接结果和每个 Windows 程序的静态兼容性。
