# 将两个捕获了数据的函数编译成独立程序

`lean-c-closed` 是手写 x86-64 汇编实现的可选编译器，读取固定 Lean 4.39 快照内生成的 C。输出只使用项目的 UInt64 标量接口。两个独立程序均不加载 Lean 运行库。

## 从解压包运行

| Windows 命令 | 结果 | 含义 |
| --- | --- | --- |
| `Windows\SignCmp.exe 1 0` | 0 | 负数小于零 |
| `Windows\SignCmp.exe 2 2` | 1 | 两个正号相同 |
| `Windows\SignCmp.exe 2 1` | 2 | 正号大于负号 |
| `Windows\JsxChar.exe 60` | 0 | 小于号不能直接写入 JSX 普通文本 |
| `Windows\JsxChar.exe 945` | 1 | 字母 α 可直接写入 |

Linux 对应命令为 `./Linux/SignCmp 1 0` 和 `./Linux/JsxChar 60`。输入用十进制。比较器输入标签 0、1、2 分别表示零、负、正，输出 0、1、2 分别表示小于、等于、大于。比较前按原声明保留低八位，字符判断保留低三十二位。对照 C 时另测超出 Lean 构造器范围或 Unicode 标量值的情形。

## 专用编译器的范围

[汇编实现](c-closed.inc)在检查整个模块时接受 LF 和 CRLF，也可有一个 UTF-8 BOM。两个模板只留出下列可变位置。外部函数的行为依赖锁定版本的 Mathlib 和 Lean，移植到其他版本时要重新核对。

- `Mathlib.Basic.Sign.Defs` 的 `SignType.instLinearOrder` 使用一个没有自由变量的二元闭包。五个返回位置各允许 0 或 1。标量编译器重新解析并编译被调用的 `instDecidableLE`。若 `a ≤ b` 不成立，返回 2。否则结果就是反向比较 `b ≤ a` 的布尔位。这个化简对所有两位布尔决定都成立，见[Lean 证明](../tests/uint64/scalar/closed/Oracle.lean)。改动后的关系未必是数学上的线性序。
- `ProofWidgets.Data.Html.Jsx` 的 `jsxText` 捕获五字节字符串及左右边界。内容可换成五个可打印 ASCII 字符，禁用双引号、反斜杠和问号以排除转义与三字符序列。起止下标满足 `0 ≤ start ≤ end ≤ 5`。生成的判断只遍历左闭右开区间。此处保留快照中已弃用的解析器，便于核对当时的代码。

## 从源代码验证

在仓库根目录、配置了 MinGW x64 和 Python 的 Windows 环境执行

```console
python -B windows/build_c_u64.py --closed --out build/closed
python -B tests/uint64/scalar/check_closed.py build/closed/lean-c-closed.exe build/windows/bin/lean.exe --ir ir --out build/closed-test
```

目录 `ir` 包含 `Mathlib/Basic/Sign/Defs.c`、`Mathlib/Order/Defs/PartialOrder.c` 和 `ProofWidgets/Data/Html/Jsx.c`。可重复指定 `--ir`。独立包根目录也提供这三个文件。Linux 执行 `make -C linux test-c-closed CLOSED_DIR=ir CLOSED_OUT=build/closed-test`。完整包和便携版的运行方法见[随包说明](../tests/uint64/scalar/closed/Guide.txt)。

[回归测试](../tests/uint64/scalar/check_closed.py)覆盖 32 种比较配置和 22 种字符串配置，包括原始捕获及另一字符串的全部 21 个切片。每种配置复核两个目标文件、两个可执行文件和汇编文本。50 组错误输入在三种输出方式下都应被拒绝。在有 C 工具链时指定 `--cc`、`--include`、`--as`、`--objcopy`，Windows 可另加 `--windows-sdk`。

每个平台以原始 C 函数体对照 26,607,628 次，包括 32 × 65,536 组字节对、22 × 1,114,112 个三十二位值以及 12 个额外参数。小型[测试支撑代码](../tests/uint64/scalar/closed/Closure.s)只支持本例需要的一次一个闭包，检查引用计数和释放。Windows 还用官方 Lean 运行库重新完成同一批测试。原始 Lean 比较覆盖九种合法输入，字符测试覆盖全部 1,112,064 个 Unicode 标量值。
