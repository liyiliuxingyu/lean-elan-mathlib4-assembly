LeanAsm　｜　125 个证明样例
============================================

Windows x64　解压整个文件夹，双击 Test-Examples.cmd。
运行时会显示报告目录。如果与已有目录重名，脚本会另选目录并保留原始报告。
Linux x86-64　解压后进入该目录，执行 sh Test-Examples.sh。
如果解压工具丢失执行权限，请先运行 chmod +x bin/lean-v5-check。

这两套汇编检查器读取同一批 Lean 4.39 模块。运行时不需要另装 Lean、Python 或 Mathlib。
程序先分别检查 8 条指定的证明，然后检查每个模块中的所有定理。预期合计通过 104 条，
21 条暂不支持，拒绝 0 条。8 条单独检查的证明已包含在这 125 条中。
自测会显示报告保存位置。reports 目录存放应当逐字节匹配的结果。

第一次试用
--------------------------------------------
在解压目录打开 cmd，运行

  bin\lean-v5-check.exe --explain examples\Bounded.olean Bounded.value Init.Prelude=examples\Init\Prelude.olean
  echo %ERRORLEVEL%

退出码 0 表示检查通过。把 Bounded.value 换成 --all，可看到整个模块逐条判断。
其中有 6 条用于测试边界，预期返回 1。Linux 下将程序改为 bin/lean-v5-check，
路径中的反斜杠改成正斜杠，用 echo $? 查看退出码。

模块                 通过   暂不支持   建议先看
SmallNat               12          1   自然数 2 和自然数上限 64
Heterogeneous          13          3   三个类型参数的二元函数
DataFields             14          3   固定类型在不同参数位置的用法
Bounded                22          6   带边界证明的记录
Indexed                11          5   由构造器决定索引的命题
Rigid                   9          2   重复引用与引用深度的边界
Shared                 13          0   在同一次检查中复用封闭表达式的类型
Scoped                 10          1   用相同的证明比较三层、四层、五层绑定环境

原始 .lean 文件供阅读。检查器读取编译后的 .olean 及相邻分片。
只修改 .lean 不会改变已有模块的验证结果。源码中的 tests/v5/EXAMPLES.md 说明如何重建。
unsupported 表示检查器目前不能给出结论。它既不证明定理为假，也不能计为通过。
Windows 7 x64 仅做静态检查。可在目标机运行 Test-Examples.cmd 进行补充测试。

Lean 4.39　d633083e56e123dccdbeb6ca4e392fa47ad54e5a
项目　https://github.com/liyiliuxingyu/lean-elan-mathlib4-assembly
