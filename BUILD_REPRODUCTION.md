# 接续构建与证据核对

先阅读 [公开接续指南](PUBLIC_RESUME.md)，下载并解压首批 [接续材料](mate40-research-handoff.zip) 和本次 [复现证据包](mate40-reproduction-evidence.zip) 到同一个工作目录。证据包保留原始相对路径。SHA-256 清单可用 `shasum -a 256 -c REPRODUCTION_SHA256SUMS` 核对。

## 固定输入与应用顺序

- 候选基线固定为 HK416AAA 的 `170c9e979789b1078c1ecdf3816a1766334998fd`。Stage 10 按 `tools/stage13_expected_tree.sh` 的顺序采用上游补丁 0001、0003、0005、0013、0014、0017，随后重现脚本里的三处编译修复。
- 应用 Stage 11 的 HKIP、HMDFS 两份补丁，接着应用 Stage 12 的 `source-consistency`、`active-driver-paths`、`unlink-port-stubs`，再按文件名顺序应用 Stage 13 的两份修复及单独的 `verification/audio-ipc-headers.patch`。
- 接着应用 Stage 15 的 `01-ABI`、`02-implicit`、`03-prototype`、`04-unused`，再应用 `followup/cvdr-dead-chain.patch`，随后是 Stage 16 的 `declarations.patch`、Stage 17 的 `wenhao-espe-rule.patch`。最后一项是 Stage 18 的 `known-build-errors.patch`。
- 历史脚本的 `stage18` 模式输出的是 **Stage 18 应用本阶段补丁之前**的源码索引。Stage 18 构建脚本自己应用最后一份补丁。配置以 Stage 18 的 `effective.config` 为准，邮件草稿、真机完整配置和实验签名材料不属于公开构建输入。
- 实验环境为 ARM64 Linux、Clang/LLD 19.1.7。参考启动介质与构建盘需另行取得或重建。已有脚本引用历史路径，应按本地工作目录调整。

## 核对顺序

| 证据 | 用途 |
| --- | --- |
| [Stage 18 链接日志](stage18-final-link.log) | 对照最后一次构建错误及 42 条 section mismatch。 |
| [中间符号表](stage18-intermediate-vmlinux.symvers) | 核对 12,787 条内置导出及 ESPE 相关符号。此文件是中间产物，最终 Module.symvers 尚未生成。 |
| [Stage 18 候选配置](stage18-candidate.config) 与证据包配置差异 | 区分参考 defconfig、实际 Kbuild 配置与手机配置。差异仅保留符号名与状态，字符串参数值省略。 |
| [Stage 19](STAGE19.md) 与 [Stage 20](STAGE20.md) | 核对 MAS guard ABI、诊断依赖与 15 条运行期告警。 |

最后一次完整构建的 make 退出码为 2，唯一报告的 LLD 未定义符号是 `__stack_chk_guard`。上述证据用于定位及复核。公开资料目前未提供可核验的 MAS 替代输入，也未验证从一台全新机器端到端重现构建。

[固定社区基线](https://github.com/HK416AAA/HUAWEI_Kirin9000_Kernel/tree/170c9e979789b1078c1ecdf3816a1766334998fd)
