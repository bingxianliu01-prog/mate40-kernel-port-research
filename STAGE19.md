# 第十九阶段 · MAS 栈保护 ABI 与最终链接

2026-11-30。完整链接暂停。上一轮唯一报告的 LLD 未定义符号是 `__stack_chk_guard`，本轮已通过继承对象、实际 Kbuild 参数和两次独立编译确认根因。MAS 发布树中的生成汇编使用全局 canary，当前 ARM64 内核为普通 C 对象生成每任务 canary 访问。检索范围内未找到匹配的原始 C 源码或可验证的每任务 ABI 构建输入。 [上轮完整日志](out/stage18/run.fq3ydg/results/vmlinux.log) · [本轮来宾完整日志](out/stage19/abi-audit.kNQig2/guest-serial.log)

## 1. MAS 实际构建输入

- 固定候选基线 `170c9e979789b1078c1ecdf3816a1766334998fd` 的 block Kbuild 在 `CONFIG_MAS_BLK=y` 时加入 `mas_blk_dump.o`。当前输入为 `mas_blk_dump.S`。汇编包含一条指向厂商发布 CI 树中 `mas_blk_dump.c` 的 `.file` 记录，实际对象的 `.comment` 标记 Android Clang `12.0.7`、`r416183b1`。同目录的 `mas_blk_dump_interface.c` 仅包装 `mas_blk_panic_notify`，缺少 dump 核心实现。更换汇编器版本无法改变已经写进 `.S` 的访问序列。 [固定树及构建规则](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/tree/170c9e979789b1078c1ecdf3816a1766334998fd/platform_source/basicplatform/block) · [实际对象编译器标记](out/stage19/abi-audit.kNQig2/results/mas-blk-dump.comment.txt)
- 继承的 `mas_blk_dump.o` 为 AArch64 ELF64 REL。`mas_blk_dump_request`、`mas_blk_dump_bio`、`mas_blk_dump_queue_status2` 和 `mas_blk_dump_lld_status` 各有 4 条全局 guard 重定位及 1 条 `__stack_chk_fail` 调用重定位。每个函数入口保存 guard，返回前重新读取并比较，失败路径调用已有的内核处理函数。合计 16 条 guard 重定位对应 4 个函数。 `kernel/panic.o` 已提供 `__stack_chk_fail`，`arch/arm64/kernel/process.c` 仅在非每任务模式下定义全局 guard。 [对象重定位](out/stage19/abi-audit.kNQig2/results/mas-blk-dump.relocations.txt) · [反汇编](out/stage19/abi-audit.kNQig2/results/mas-blk-dump.disassembly.txt) · [源码锚点](out/stage19/abi-source-references.txt)
- 候选配置为 `CONFIG_STACKPROTECTOR=y`、`CONFIG_STACKPROTECTOR_PER_TASK=y`、`CONFIG_STACKPROTECTOR_STRONG` 未启用。实际 ARM64 `process.o` 的 Kbuild 命令用 `-fstack-protector` 及 `sysreg/sp_el0` 参数。`2104` (`0x838`) 来自这次构建生成的 `TSK_STACK_CANARY`。`SP_EL0` 在内核态用于定位当前任务，fork 初始化每任务 canary，已有失败处理调用 `panic`。本机留存配置有 `STACKPROTECTOR_STRONG=y`，且没有字面 `STACKPROTECTOR_PER_TASK` 条目。这个配置差异尚不足以推定零售内核或其 MAS 对象的实际 guard ABI。 [实际参数](out/stage19/abi-audit.kNQig2/results/actual-guard-flags.txt) · [候选有效配置](out/stage18/run.fq3ydg/results/effective.config) · [既有真机配置摘录](out/stage19/phone-stack-config.txt)

## 2. 公开来源核验

| 范围 | 实测结果 |
| --- | --- |
| HK416AAA、WenHao 固定分支及导入提交、SkipM4、zfgysyuef | 五份目录均含同一汇编 Git blob `f5a7b80cc…` 和同一接口封装 `5c4bf1eb…`。在 HK 和 WenHao 的固定历史中，目标 `.S` 分别追溯到 `bf748b3d5` 和 `117738241`，对原 `.c` 精确路径的历史查询为空。 |
| `stuff233`、OpenHarmony Linux 5.10 | 固定提交或公开仓库的同一路径返回 404。`stuff233` 的原 `.c` 路径历史查询为空。 |
| Kirin 9000S `991c4dd5…` | 不同汇编 blob `433913620…`，已用原始内容重算 Git blob。它仍有 16 次全局 guard 文本引用与 4 次失败调用，且无 `SP_EL0` 访问。固定历史的目标 `.c` 路径为空。其栈保护 ABI 已排除作为当前输入的可能，无需编译移植。 |
| GitLab、Gitee 和中、英、俄网页检索 | `kirin9000` 的两个仓库 API 查询均返回空列表，精确 MAS 文件名及接口检索未发现可验证的匹配源码。 |
| 华为官方开源资源 | 复核了 `NOH-AN00 / NOH-AN01` 的 EMUI `11.0.0.150`（Linux `4.14.116`）归档已有的 136,074 行成员清单，目标 `.c`、`.S`、`.o` basename 均未出现。本轮在线目录请求只返回页面外壳，精确固件查询沿用第五阶段保存的证据。 |

这些结果只覆盖所列固定提交、目录、API 及公开归档。后续应优先核对新来源的固定版本、许可证、头文件、构建规则和实际目标 ABI。 [原始响应清单](out/stage19/remote-status.tsv) · [补充响应清单](out/stage19/extra-status.tsv) · [哈希及历史复核](out/stage19/provenance-check.log) · [WenHao 固定树](https://github.com/WenHao2130-TeaHouse/android_kernel_huawei_kirin9000/tree/11399ea8aa8f58f7b3e5e672bc3e1acece3066fe/platform_source/basicplatform/block) · [Kirin 9000S 固定树](https://github.com/HK416AAA/HUAWEI_Kirin9000S_Kernel/tree/991c4dd5c219f90fa0575086bf565c991b3ab2ee/platform_source/basicplatform/block) · [华为开源中心](https://consumer.huawei.com/en/opensource/) · [精确版本核验记录](STAGE5.md)

## 3. 离线兼容性实验和链接判定

使用 1 vCPU、5 GiB RAM、无网络的 ARM64 Linux 来宾。第十八阶段构建盘只读挂载，工具依赖从已有软件包缓存安装到来宾内存。使用 Clang 19.1.7 对同一探针编译两次，两个对象均保留 `-fstack-protector`。命令、完整日志、对象、反汇编、重定位和退出状态均保留。 [运行脚本](tools/run_stage19_abi_audit.sh) · [探针源码](lab/stage19/guard-probe.c) · [详细结果目录](out/stage19/abi-audit.kNQig2/results)

| 对象 | 编译退出码 | 实测 guard 访问及失败处理 |
| --- | ---: | --- |
| `global-reference.o` | 0 | AArch64 ELF64 REL，引用 `__stack_chk_guard` 和 `__stack_chk_fail`。 |
| `per-task.o` | 0 | AArch64 ELF64 REL，入口和返回前各读取 `SP_EL0 + 0x838`，比较失败跳到 `__stack_chk_fail`，无全局 guard 重定位。 |
| `mas_blk_dump.inherited.o` | 上轮继承 | AArch64 ELF64 REL，16 条全局 guard 重定位、4 条失败函数调用重定位。SHA-256 与继承的实际对象一致。 |

来宾、卸载和 QEMU 均返回 `0`。实验仅生成和检查对象，两个探针均无运行时或真机测试。有效 `.config` 的 SHA-256 为 `21602c7fe7c2e33f944a32cb9c5d4655105746b6398124313a543a34b05a3bc9`，与上一轮文件一致。厂商链接脚本也通过预期哈希检查。本阶段未变更候选内核源码。 [输入哈希](out/stage19/abi-audit.kNQig2/results/inherited-inputs.sha256) · [链接脚本检查](out/stage19/abi-audit.kNQig2/results/link-script-check.log) · [宿主复核](out/stage19/evidence-verification.log)

最佳候选路径是取得同版本 MAS C 源与其头文件、生成依赖和构建规则，再通过当前 Kbuild 生成每任务 guard 访问，核对功能符号、输入配置和失败路径。原厂提供的可审计构建输入也可纳入独立验证，但对象必须满足当前 `task_struct` 布局和完整函数语义。现有生成汇编缺少可供独立复核的原始实现或厂商构建规则。仅重写汇编访问序列时，四个函数的寄存器活跃性、入口和返回路径及诊断上下文均需独立审查。现有单函数探针不足以验证该方案。

因此结束本轮链接尝试。最后一次完整构建仍是第十八阶段约 22 秒结束、`make` 退出码 `2` 的运行。其 `vmlinux.symvers` 有 12,787 条记录，属于中间产物。`vmlinux`、`Image`、`System.map` 和 `Module.symvers` 均未取得。最终 ELF、关键组件的实际链接与模块 ABI 检查仍待完成。 [上轮退出状态](out/stage18/run.fq3ydg/results/vmlinux.make-exit) · [中间导出表](out/stage18/link-audit.YdiOPW/results/vmlinux.symvers)

## 4. 42 项 section mismatch 的生命周期审计

分类脚本按引用方向与源、目标符号逐条匹配上轮日志，保留原日志行号和重定位偏移。42 是诊断次数，同一函数对可以重复。当前 ARM64 链接脚本将 `.exit.text` 和初始化段放在 `__init_begin` 与 `__init_end` 范围内，`free_initmem()` 会解除这段映射。运行时风险取决于对应驱动或回调在回收后是否可达。 [逐条分类](out/stage19/section-mismatch.tsv) · [分类脚本](lab/stage19/classify_mismatches.py) · [源码检索记录](out/stage19/lifetime-source-references.txt) · [ARM64 链接脚本](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/blob/170c9e979789b1078c1ecdf3816a1766334998fd/arch/arm64/kernel/vmlinux.lds.S) · [ARM64 初始化内存回收](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/blob/170c9e979789b1078c1ecdf3816a1766334998fd/arch/arm64/mm/init.c)

| 分类 | 数量 | 运行时判断 |
| --- | ---: | --- |
| `.text` → `.init.text`，只发现早期调用链 | 27 | 25 条属于保留内存、CMA 和相关帮助函数，另两条来自页面分配器与 RDR 启动初始化。已检查调用和注册位置，优先核对 section 标注。 |
| `.text` → `.init.text`，持久 probe 调用启动帮助函数 | 6 | DPU 共享内存、CXD224x NFC、AR、IGS、BLE、相机。首次延迟绑定或再次绑定发生在 init 回收之后时，回调可能访问已回收的代码。 |
| `.data` → `.init.text`，长期保留的 `.probe` 指针 | 7 | 两个 OLED 驱动、媒体负载监控、PMIC 校准、timekeeper 和两个安全引擎驱动。运行期仍持有 `.probe`，存在同样的生命周期风险。 |
| `.data` → `.exit.text`，长期保留的 `.remove` 指针 | 2 | IGS 与 Swing Camera。对应移除回调如果在 init 内存回收后运行，可能访问已解除映射的代码。 |

15 项应优先审查回调和其依赖是否需要得到运行期保留，27 项需要确认仅在早期执行的假设。这些是静态风险判断，实际硬件绑定、解绑和回调时机尚未验证。完整链接日志另外有一条 `__perivolt_of_table` 放置警告，独立于 42 条 modpost 诊断。电压驱动使用该表执行匹配，后续取得最终 ELF 时应核对表的布局、范围和终止项。 [完整链接日志](out/stage18/run.fq3ydg/results/vmlinux.log) · [电压驱动源码](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/blob/170c9e979789b1078c1ecdf3816a1766334998fd/platform_source/basicplatform/drivers/clk/extreme/dvfs/plat-peri-dvfs-volt.c)

## 5. 复现及恢复条件

```sh
# 从项目根目录运行。使用之前通过哈希核验的 Stage 10 参考 Image 和 Stage 18 构建盘。
bash tools/run_stage19_abi_audit.sh <verified-reference-Image>
python3 lab/stage19/classify_mismatches.py out/stage18/run.fq3ydg/results/vmlinux.log
```

取得可验证的 MAS 输入后，先独立生成目标对象并核对符号、四处保护路径和编译配置，再使用原缓存进行一次有上限的增量链接。完整 ELF 拿到后再检查 ARM64 架构、有效配置、导出、关键组件与 section 布局。真机兼容性仍依赖已确认的板级资料、授权启动与恢复条件。本轮未连接手机。

[本阶段结果 ZIP](out/stage19/stage19-results.zip) · [文件 SHA-256](out/stage19/SHA256SUMS) · [ZIP SHA-256](out/stage19/stage19-results.zip.sha256)


本页引用的公开复现文件见 [项目材料包](mate40-research-handoff.zip)。
