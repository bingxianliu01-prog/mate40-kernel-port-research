# 第十七阶段｜ESPE 构建依赖与替代基线

**在当前有效配置下，原规则要求缺失的 `espe_entry_hook.o`，但实际编译的 ESPE 代码没有外部 hook 引用。** 在独立副本中采用 WenHao 固定提交的单行构建规则后，ESPE 的 11 个对象通过 Kbuild 归档和 AArch64 局部链接。结果支持将该条目视为当前配置中的构建规则遗留。原厂其他配置下的 hook 功能和 NOH-AN00 真机网络行为仍无法确认，实验改动保留在独立分支。 [原始构建失败](out/stage17/run.jKpMN3/results/original-espe.log) · [实验结果](out/stage17/run.jKpMN3/results/status.tsv)

## 固定源码对照

| 核查项 | HK416AAA 候选与 WenHao `11399ea` 的结果 |
| --- | --- |
| Linux 版本 | 两边均为 5.10.43。WenHao 的相关提交只修改 ESPE Makefile，把 `espe_entry_hook.o` 移出组合对象。 |
| ESPE 源码与接口 | ESPE 目录一级的 21 个文件中，除 Makefile 外的 20 个文件 Git blob 相同。它们包括 ESPE Kconfig、core、platform、IRQ、端口、描述符、reset 和 hook 头。HAL 子树 SHA 相同。 |
| ESPE `func/` | 六个文件的 blob 全相同。目录树 SHA 的差异来自两个 sysfs C 文件的执行位。两套规则都保留 sysfs，并按 modem 产品变量选择可选的 direct forwarding 与 XFRM 对象。 |
| 外层选择与导出 | `makefile_soc_modem.mk`、`bsp_espe.h` 和 `scripts/link-vmlinux.sh` 字节一致。ESPE 核心仍由 `CONFIG_BALONG_ESPE` 进入构建。 |
| hook 分支 | `CONFIG_BALONG_ESPE_FW` 存在时，头声明两个外部 hook。当前候选有效配置和捕获的真机配置均无该项；实际 Kbuild 预处理也选用了原头文件中已有的 `static inline` 实现。未加宏、空实现或头文件替代。 |

证据能够支持当前有效配置的实验，仍不能排除其他产品配置或额外厂商构建输入。WenHao 公开提交没有提供 hook 的外部实现。 [WenHao 固定提交](https://github.com/WenHao2130-TeaHouse/android_kernel_huawei_kirin9000/commit/11399ea8aa8f58f7b3e5e672bc3e1acece3066fe) · [目录对照](out/stage17/espe-trees.tsv) · [func 对照](out/stage17/func-tree-diff.tsv) · [外层接口与构建文件](out/stage17/cross-source-checks.txt) · [固定版本取证记录](out/stage17/remote-status.tsv)

## 离线构建与符号证据

- 隔离分支 `codex/stage17-espe` 位于 `out/stage17/espe-experiment.git`，父提交是固定候选 `170c9e9`，差异只包含 WenHao 的一行 Kbuild 改动。实编译在 Stage 16 的写时复制子盘内进行，先核对 98,598 个来源 blob，再对原规则和实验规则使用同一个 ESPE 目录构建目标。候选源码仓库的 HEAD 与项目主分支未被更改。来宾无网络，1 vCPU，5 GiB RAM。 [独立分支记录](out/stage17/experiment-branch.txt) · [源码完整性](out/stage17/run.jKpMN3/results/source-integrity.log) · [运行脚本](tools/run_stage17_guest.sh)
- 原规则以 `make` 退出 **2**，明确报告 ESPE 缺少 hook 对象规则。替换成与 WenHao 固定提交字节相同的 Makefile 后，同一目标退出 **0**。归档保留 9 个核心对象及 2 个 sysfs 对象，包含平台生命周期、IRQ、端口、描述符和 reset。平台单对象与预处理目标均退出 0。配置 SHA-256 与 Stage 16 相同，ESPE、HKIP 和强制模块签名继续启用。 [原始日志](out/stage17/run.jKpMN3/results/original-espe.log) · [实验日志](out/stage17/run.jKpMN3/results/wenhao-espe.log) · [实际归档成员](out/stage17/run.jKpMN3/results/archive-members.txt) · [实际预处理分支](out/stage17/run.jKpMN3/results/hook-preprocessor.txt)
- `ld.lld -r --whole-archive` 退出 **0**，产物为 AArch64 ELF64 REL。逐个对象共有 122 个不同的未定义符号，其中 30 个由归档内其他对象解析。局部产物仍有 **92** 个归档外依赖，包括设备树包装函数、MAA、modem reset 回调注册及通用内核接口。最终产物保留 `espe_enable`、`espe_disable`、`bsp_espe_alloc_port`、`bsp_espe_config_td`、`bsp_espe_update_ipfw_entry`、`bsp_espe_set_usbproperty` 的真实定义。未定义及定义符号表中均无两个 hook 名称。 [局部链接状态](out/stage17/run.jKpMN3/results/espe-partial.exit) · [内部符号解析](out/stage17/symbol-resolution.txt) · [外部依赖全表](out/stage17/run.jKpMN3/results/espe-partial-undefined.txt) · [产物 ELF](out/stage17/run.jKpMN3/results/espe-partial.elf.txt)

当前证据覆盖所选编译分支和 ESPE 归档链接，不足以确认其他配置下外部 hook 的等价性。也没有验证完整内核的 92 个依赖能全部解析，或板级 DMA、基带、硬件转发和休眠恢复实际工作。因此本阶段停止在独立实验范围，未采纳主线补丁，也未运行完整内核、连接手机或制作刷机包。

## 两条路线的研发成本

| 路线 | 成本与证据 |
| --- | --- |
| 保持现有候选，在独立实验中复用单行规则 | 成本较低。已沿用现有配置、补丁和编译缓存，普通错误可以按对象独立复验。仍需盘点 ESPE 外部依赖、锁定产品配置和完成完整构建。只有明确证实 FW hook 在目标构建中未被选择，才有依据考虑把规则纳入主线。 |
| 整体切换到 WenHao `11399ea` | 成本较高。同版本、同 ESPE 核心代码及同链接脚本，尚无本轮整树构建证据。它公开的是 `merge_baltimore_defconfig` 文本，和真机同值 6,058 项、异值 40、仅真机 304、仅参考 49。其原始文本明确关闭模块签名、DM Verity 和 FS Verity，也未开启当前候选的 DMA-BUF Heaps，未列出当前 AccessToken 项。若采用，需要单独输出目录、迁入并审计所需补丁、重新生成有效配置，再验证签名及其他现有能力。 |

[WenHao 配置原文](https://github.com/WenHao2130-TeaHouse/android_kernel_huawei_kirin9000/blob/11399ea8aa8f58f7b3e5e672bc3e1acece3066fe/arch/arm64/configs/merge_baltimore_defconfig) · [配置全量差分](out/stage17/baseline-config-comparison.json) · [关键配置对照](out/stage17/config-focus.tsv)

剩余 24 个对象中，19 个主要是原型问题，3 个为隐式类型，另有 1 个声明不一致和 1 个名称解析。局部实验已除去当前配置的 ESPE 归档障碍，独立修复这些对象仍有价值。优先级可放在触控、无线和电源中可核对的声明问题；Virtual Voice Proxy 核对两套同名头文件，modem 声明问题沿实际调用契约验证。这一投入支持离线基线，不能替代板级数据和真机授权。暂缓整树切换；后续若采用本实验规则，先核对 92 个外部符号的提供者和带 FW hook 的产品变体，并保留模块签名及厂商验证。 


本页引用的公开复现文件见 [项目材料包](mate40-research-handoff.zip)。
