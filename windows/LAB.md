# Lean 编译对照实验

**相同的是计算结果，差别在于代码由谁生成、需要哪些运行时，以及能否从结果反推出原程序。**

Lean 4 编译器主要用 Lean 编写，运行时包含 C++ 实现。官方编译流程可以先把各模块中的可执行函数翻译成 C，再调用 C 编译器。[Lean FAQ](https://lean-lang.org/faq/) 和 [Lean 编译流程](https://lean-lang.org/doc/reference/latest/Elaboration-and-Compilation/) 解释了这两部分。

原项目已经自己实现了一部分 Lean 语法、证明检查、对象操作和代码生成。这次 Windows 版保留这些实现，并为 UInt64 增加直接写出 COFF 的功能。

| 路线 | 本次实际产物 | 适合观察的内容 |
| --- | --- | --- |
| 官方 Lean → C → 汇编 | `Mix.lean` → `Mix.c` → `Mix.s` | Lean 生成的 C 调用，以及 Clang 优化后的汇编源码 |
| 官方 Lean → C → 目标文件 → 反汇编 | `Mix.o` → `Mix.disasm.txt` | 机器码字节、指令、符号和重定位 |
| 汇编版 Lean → 汇编 → 目标文件 | `Direct.s` → `Direct.from-s.o` | 本项目生成的 GNU 汇编及由 Clang 组装的文件 |
| 汇编版 Lean → 目标文件 → 反汇编 | `Direct.o` → `Direct.disasm.txt` | 自己写的 COFF 生成器，不需要在目标机安装 C 编译器或汇编器 |

`.o` 是可重定位目标文件。Windows 此处使用 AMD64 COFF。它通常需要链接成可执行程序或 DLL 才能运行。`.s` 是可以再交给汇编器的源文件。`llvm-objdump -dr` 输出的是带地址、机器码和重定位信息的清单。原变量名、注释、被优化掉的步骤和完整证明一般无法据此恢复。需要可继续编辑并重新汇编的文件时，使用 `clang -S -masm=intel` 或本项目的 `--compile-u64`。[Clang 命令行](https://clang.llvm.org/docs/CommandGuide/clang.html) 和 [llvm-objdump](https://llvm.org/docs/CommandGuide/llvm-objdump.html) 分别说明了两种输出。

若只剩本项目批量导出或 Lean-Builder 生成的目标文件，请看[由目标文件恢复汇编](../tools/RECOVERY.md)。该工具额外处理符号、数据和重定位，并重新组装后逐字节检查。

## 还原可以重新组装的汇编

第 31 阶段的 `bin\lean.exe --disassemble-u64-o Direct.o > recovered.s` 可从本实验的 `Direct.o` 还原 `Direct.s`。在 `cmd.exe` 中运行，按实际存放位置调整 `lean.exe` 路径，再用 `fc /b Direct.s recovered.s` 比较。读取器只接受项目直接写出的 COFF 格式。实验目录的 `Mix.o` 来自官方工具链，可看 `Mix.disasm.txt`。便携程序目录的 `examples\Mix.o` 来自本项目，可用窗口中的“反汇编 .o”打开。

## 看同一个函数

```lean
def mix (x y : UInt64) : UInt64 := (x - y) * 3 + x
```

输入 `7` 与 `2` 时，先算 `7 - 2 = 5`，再算 `5 × 3 + 7 = 22`。计算规则为 UInt64 的模 2⁶⁴ 运算。

打开 `Mix.disasm.txt`，定位 `l_mix`。以下五条来自本次生成的目标文件。

```asm
mov  rax, rcx
sub  rax, rdx
lea  rax, [rax + 2*rax]
add  rax, rcx
ret
```

`rcx` 和 `rdx` 接收前两个参数，`rax` 返回结果。`lea` 在这里算三倍。对照 `Direct.s`，汇编版先把中间值压栈，再用 `imul` 相乘。入口 `lean_u64_eval` 把 Windows 调用约定转换为内部寄存器约定。`Mix.o` 还带有装箱入口和模块初始化，完整链接通常需要 Lean 的运行库。`Direct.o` 在本组测试中没有未定义外部符号。

`Call.c` 调用两个入口。直接目标文件和由 `.s` 再组装的目标文件各两种，四种链接组合都实际返回了 `22`。`Results.txt` 是运行记录，`summary.tsv` 保存了 42 个函数乘 64 组输入的摘要。样本一致是测试证据，不能据此推出所有 Lean 代码都等价。

## 在这台电脑试自己的文件

1. 保持 `Lean-C-Lab` 和同一工作区中的 `work\dev` 副本不变。双击 `LeanToAsm.cmd`，默认使用 `Mix.lean`。
2. 把单个可信的 `.lean` 文件拖到 `LeanToAsm.cmd` 上，可在 `Runs` 中得到独立结果目录。程序将输入复制成 `Input.lean`，编译工作在工作区副本的临时目录完成。需要工程中其他自定义模块时，应先准备对应依赖。
3. 把 `.o` 或 `.obj` 拖到同一入口可生成 `Input.disasm.txt`。这一步只读目标文件，不运行里面的代码。
4. 用 `Full.lean` 试完整导入 Mathlib。这里的 `Nat.succ_injective` 和 `ring` 在官方 Lean 上通过，`#eval wordDistance 3 11` 的输出为 `8`。

此实验使用这台电脑的 Python、复制的 `4.39.0-nightly-2026-12-19`、Mathlib 已有缓存和 Clang 23.1.7。编译源文件可能执行其编译期代码，请只用信任的输入。程序不访问原始安装目录，也不使用原始 `leanc` 的内嵌路径。这个启动器单独依赖工作区副本，Windows 7 便携包可以独立运行。

开发者也可以从仓库根目录执行以下命令。`--copy` 指向包含 `tc`、`clang64`、`ml` 的已复制工作区，分别对应 Lean 根目录、Clang 根目录和含 `.lake` 构建缓存的 Mathlib 根目录。`compare.py` 可以重新生成完整对照样例。

```bat
python -B windows/lab.py --copy ..\dev --results ..\runs examples\Full.lean
python -B windows/compare.py --toolchain ..\dev\tc --clang ..\dev\clang64 --mathlib ..\dev\ml --work ..\dev\paired-new
```
