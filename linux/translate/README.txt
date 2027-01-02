LeanAsm 169 · Linux x86-64 · Mathlib 平移、闭包与初始化

在 Alpine 3.22 x86-64 上安装 musl、libgcc、libstdc++、libuv 和 libcrypto3。
需要 sh、sha256sum、cmp、mktemp 等基础命令。动态库由运行环境提供。
请先核对来自可信渠道的 tar.gz 摘要，解包后在 LeanAsm-Mathlib 目录运行。

    sh Test.sh --verify
    ulimit -s 102400
    bin/Shift 3 13 -4 7
    bin/Dispatch
    bin/Binomial 5 8 12 18
    bin/Mathlib 65 98 255

单独执行 sh Test.sh 会先核对运行所需的文件。加 --verify 核对全部文件。
若使用单独的可信 musl 环境，可向 Test.sh 指定 LEANASM_LIBDIR 的绝对路径。
该目录须包含 ld-musl-x86_64.so.1 和上述依赖的 SONAME 文件。普通用户即可执行。

平移函数

bin/Shift 每次读入一对 a 和 x，求 (x − a)²。示例输出 100 和 121。
无参数可看五组示例。接收十进制整数，范围 −23170 到 23170。错误时返回 2。
shift/Program.lean 证明任意整数上的公式。原生调用固定到当前 Mathlib 构建的
lp_mathlib_translate___redArg。它通过 lean_apply_2 和 lean_apply_1 依次做减法、平方。
bin/Dispatch 使用 Lean 4.39 运行时，逐个检查 9663 个函数，一共 19326 次试验。
其中的自定义回调检查调用约定和所有权。数学示例的数值检查由 bin/Shift 完成。
每个最终程序会保留自己用到的库成员。checks 下的 *.calls.json 记录实际数量。

快速阅读

    rows/Program.lean    导入 Mathlib，证明所有行的和等于 2 的行号次幂
    rows/Program.c       Windows 版 Lean 导出的同一份 C
    rows/Program.s       Linux x86-64 的 Intel 语法
    rows/Program.o       重新组装的 ELF，与直接编译 C 的结果逐字节一致
    lib/libLeanAsm.a     33,854 个初始化入口和 9,663 个闭包包装函数由汇编编译器生成
    checks/Observed.tsv  编号、函数名、五次观测。每个 1 都是实际运行时读取的标志
    checks/Rows.tsv      编号、函数名、代码地址、标志地址。地址为装载前的十进制值

bin/Observe 先读取所有标志，调用 lean_initialize，再调用两次 Init，
最后调用两次 Mathlib。5 次采样的置位数依次为 0、6994、6994、33402、33402。
标志由 0 变 1 能说明入口已执行。单独的标志不能证明常量和所有数学结论正确。
运行时不需要编译器。示例程序把行号限制到 0 到 18，这个限制不影响源码中的定理。

重做链接

    python3 Relink.py --llvm /path/to/llvm/bin --sysroot /path/to/sysroot --out /tmp/new-build

使用 Python 3.11 以上版本、LLVM 23.1.7 和 linux/runtime_inputs.py 对应的
Alpine 输入。请指定新的输出目录。脚本会核对输入、重汇编五个目标，再用 ld.lld 链接
五个程序并与随包结果逐字节比较。发布时使用 MSYS2 CLANG64 交叉构建。
Linux 上不同工具链构建的字节如有差异，脚本会停止并保留已写出的诊断材料。
不应混用旧 platform.o，它也含有两个已替换的初始化定义。
许可证见 LICENSES。归档内没有第三方动态库。
