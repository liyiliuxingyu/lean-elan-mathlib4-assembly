# 宇宙层级构造器与 Level.Data

依据 [Lean 4.19.0 的 Level.lean](https://github.com/leanprover/lean4/blob/6caaee842e9495688c1567e78c0e68dbb96942aa/src/Lean/Level.lean) 和 Linux x86-64 正式发行版 ABI，[level-construct.s](level-construct.s) 实现 6 个构造器及其计算字段。下表中的入口数按 ELF 符号统计，其中 10 个别名与原始入口复用同一段汇编。

| 入口 | 数量 | 语义 |
| --- | ---: | --- |
| `lean_level_mk_{zero,succ,max,imax,param,mvar}` | 6 | 接收拥有的对象引用，返回新层级或立即数零 |
| `l_Lean_mkLevel{Succ,Max,IMax,Param,MVar}` 和对应的 `l_Lean_Level_*___override` | 10 | 非零构造器的入口别名 |
| `l_Lean_Level_mkData`、`l_Lean_Level_data___override` 及装箱入口 | 4 | 打包和读取缓存数据 |
| `l_Lean_Level_Data_{hash,depth,hasMVar,hasParam}`、`l_Lean_instBEqData` 及装箱入口 | 10 | 字段提取、完整 64 位数据比较 |

`zero` 为立即数 1，读取其计算字段得到常驻的 2221。非零对象的指针字段后紧跟 64 位计算字段，低 32 位是哈希，第 32、33 位分别记录元变量、参数，第 40 至 63 位是深度。构造器接管已有引用。若左右子项相同，调用者需提供两个引用。普通 `data` 借用输入，装箱入口消费输入。装箱标量和临时对象的心跳按固定发行版计数。

`max` 和 `imax` 直接构造语法树，保留两个子项、顺序和重复引用。此处没有执行层级正规化、宇宙约束求解、判定语义等价或实现带简化的 `mkLevelMax'` 和 `mkLevelIMax'`。

## 复现

在仓库根目录运行以下命令。

```sh
make test-level-construct
make test-level-construct-oracle LEAN=/path/to/lean-4.19.0-linux/bin/lean
```

第一项仅使用 GNU Binutils 和独立汇编对象。它核对共享子树、对象头、精确哈希、原生和装箱数据、深度边界，并构建 65,536 个连续的 `succ`，检查 196,607 次心跳以及释放后存活块数为零。

第二项只把 [C 对照程序](level-construct-oracle.c) 用于验证。相同驱动分别链接官方共享库和汇编入口，后者仍借用官方分配器、名字构造器、引用管理和心跳计数。逐字节比较 2,998 行结果与 5 条诊断，包括普通、多线程标记和常驻对象、数字和字符串名字、同一子项的两个引用、计算字段、指针身份、计数及深度溢出。接近 24 位上限的案例直接修改合法对象的深度字段，无需分配一千多万个节点。

## 错误处理边界

深度最大为 16,777,215。超限时仿照发行版关闭回溯且未启用遇错中止时的行为，写出一行诊断并使用默认数据 0。独立实现通过 Linux `write(2)` 输出到标准错误，尚未接入 Lean 自定义错误流、回溯、静默模式或中止策略。构造器要求调用者遵守固定版本 ABI，不直接校验外部字节流。
