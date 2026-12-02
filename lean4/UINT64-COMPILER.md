# 从 Lean 的 UInt64 算术定义编译到 x86-64

`lean-u64-compile [FILE|-]` 从文件或标准输入读取一条 Lean 定义，将 GNU x86-64 汇编写到标准输出。解析、局部变量解析、常量转换和机器指令选择均由本仓库的手写汇编执行。生成的函数以 `lean_u64_eval` 导出，接受 System V AMD64 ABI 的 0 至 6 个 UInt64 参数，用 RAX 返回 UInt64。该入口可以直接同汇编调用程序链接，无需 Lean 运行时。

```sh
make
printf '%s\n' 'def mix (x y : UInt64) : UInt64 := (x - y) * 3 + x' |
  build/lean4/lean-u64-compile > mix.s
as --64 -o mix.o mix.s
```

例如调用者将 7、2 分别放在 RDI、RSI 并调用 `lean_u64_eval`，返回值为 22。变量引用按最近的同名形参解析。加减乘的中间值及十进制字面量都按模 2⁶⁴ 计算。无符号除法与取余保留 Lean 对零除数的约定，`x / 0 = 0`、`x % 0 = x`。乘除及取余优先于加减，同级运算从左向右结合。读完整条定义并确认有效后才开始输出。

```text
definition = "def" name { "(" name { name } ":" "UInt64" ")" }
             ":" "UInt64" ":=" sum
sum        = product { ("+" | "-") product }
product    = atom { ("*" | "/" | "%") atom }
atom       = parameter | decimal | "-" atom | "(" sum ")"
```

输入可含空白、行注释与嵌套普通块注释。名称使用共享前端支持的 ASCII 标识符，定义不得重名于默认 Init 的根声明。无效标识符、未知局部变量、类型不符、未实现的语法和超过资源上限的输入均报告错误。输入上限为 1 MiB，汇编文本缓冲上限为 4 MiB，另有共享前端的递归和工作量上限。这个入口一次编译一条定义，导出固定符号；一般函数调用、跨定义链接、通用类型推导和 Lean 对象 ABI 待实现。

`make test-uint64-compiler` 检查静态组装、调用、拒绝输入及输出错误。另用 `make test-uint64-compiler-oracle LEAN=/path/to/lean` 将生成的机器码运行结果与固定官方版本逐值比较。16 条算术定义分别接受 64 组输入（含 0、2⁶³、2⁶⁴−1），1,024 个返回值通过对照。测试也包含大于 2¹²⁸ 的源代码字面量、重复绑定名、六个参数寄存器的传递顺序和嵌套运算。
