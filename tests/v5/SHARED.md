# 第 106 阶段 · 在一次检查中复用已核验的声明

[汇编代码](../../lean4/cache-local.inc) · [Lean 源码](Shared.lean) · [逐项测试](shared.py)

`Shared.step9` 每层两次引用上一层定义。之前检查同一声明会重复展开相同的依赖，最后用完表达式访问次数。这次在同一个父声明的同一轮检查内保存已通过检查的结果，让 `Shared.depth9` 在相同限制内通过。第 106 和 107 阶段中，`Shared.depth10` 仍报告 `kernel-limit`。[第 108 阶段](INFERRED.md)增加了封闭表达式的推导结果复用，这一条也可以通过。

## 复用范围

- 每次进入声明的通用检查或按实际参数检查时，分别划出一段记录空间。离开时释放这一段内持有的所有引用，失败返回走同一路径。
- 先定位唯一的声明，检查引用链、循环和参数，再用模块视图、记录和源模块内的层级列表地址定位已有结果。表项只在创建它的那次父检查中可见。这保证了解码层级列表时的模块、参数赋值和引用深度相同。
- 如果有额外注入的参数，源列表不能唯一标识本次引用，跳过复用。父声明相同但所在检查不同也不能复用。例如 `together` 可分别在两个相反的宇宙参数顺序下执行。
- 对透明定义只保存已检查的主体。对定理只保存已核验的类型，随后仍为每个引用生成新的环境键。没有把失败、未验证的依赖、名字或散列当作证明。
- 全部活动层合计最多保留 256 项。空间满后继续按原流程检查。测试构建可以向 GNU as 传入 `--defsym LC_MAX=0` 禁用该表。[第 101 阶段的通用检查记录](RIGID.md)仍然单独使用，原有的 31 层引用边界不变。

## 从副本运行测试

使用固定版本 Lean 4.39（`d633083e56e123dccdbeb6ca4e392fa47ad54e5a`）的独立副本。以下示例在仓库根目录的 Windows 命令提示符运行。设置 `LEAN_COPY` 指向包含 `bin` 和 `lib` 的副本根目录，`CHECKER` 指向新编译的汇编检查器。

```bat
if not exist build\scratch mkdir build\scratch
python -B tests\v5\shared.py "%CHECKER%" --toolchain "%LEAN_COPY%" --scratch build\scratch --export build\Shared
python -B tests\v5\rigid.py "%CHECKER%" --toolchain "%LEAN_COPY%" --scratch build\scratch
"%CHECKER%" --explain build\Shared\Shared.olean Shared.depth10 Init.Prelude=build\Shared\Init\Prelude.olean
```

`--export` 需要未占用的目录。可再用 `--reference` 给出第 101 阶段检查器或关闭本次复用的构建。用 `--previous` 给出第 106 或 107 阶段检查器，或者设置 `KC_SLOTS=0` 的对照构建，应有 12 条通过，1 条受内核预算限制。当前版本 13 条都通过。测试逐次替换 16 个定义体或证明，核对具体诊断，再恢复原始分片。包括更改所处宇宙、直接或间接循环、证明类型不符和定义等价的正例。旧样例另外验证 18 个改动、31 层和 32 层的分界。

将导出目录复制到 Linux 后，可以直接用同一份原始分片复验。第 108 阶段整组通过，预期返回 0。

```sh
bin/lean-v5-check --explain Shared/Shared.olean Shared.depth10 Init.Prelude=Shared/Init/Prelude.olean
rc=0
bin/lean-v5-check --explain Shared/Shared.olean --all Init.Prelude=Shared/Init/Prelude.olean >tested.tsv || rc=$?
test "$rc" = 0 && cmp Shared/report.tsv tested.tsv
```

## 逐条比较

在 Windows 上按导入图检查 12,120 个模块，按模块名和定理名与第 101 阶段逐条配对。两次的标识和顺序相同。第 102 至 105 阶段没有改变这个检查器。

| 结果 | 第 101 阶段 | 第 106 阶段 |
| --- | ---: | ---: |
| 通过 | 12,418 | 12,738 |
| 其中 Mathlib | 7,523 | 7,682 |
| 暂不支持 | 573,386 | 573,066 |
| 拒绝 | 0 | 0 |

新增的 320 条中，Lean SDK 160 条、Mathlib 159 条、Batteries 1 条。原有通过项无退步。单独检查每个模块时仍只有 97 条通过。六个 Init 模块共 662 条，单独检查通过 87 条，带导入通过 317 条。这些结果相互重叠。

保留 `.olean`、`.olean.server` 和 `.olean.private`。从文件读取时可以只传所需根模块。用[顺序输入](PACKED_LIBRARY.md)复验时，所有输入仍按同一顺序校验和解码。完整导入图的判断流 SHA-256 为 `707831bb51a2eb9023892ef60231116080ebe87da7586ea1b973edba6fa5dea5`。完整上游内核的检查结果与这里的独立汇编结果分别记录。
