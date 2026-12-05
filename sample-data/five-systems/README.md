# 医院五系统数据治理仿真包

> 全部为合成数据，不含真实患者信息。厂商名称仅用于接入讨论，需现场核实。

## 目录

```text
five-systems/
  HIS/                患者主索引、住院/门诊就诊
  EMR/                病程记录、病历诊断
  LIS/                检验结果、项目字典
  HDR/                病案首页、诊断、手术麻醉、多 Sheet Excel
  INSURANCE/          医保结算、费用明细
  sftp/               模拟按系统/月份分目录的 SFTP 导出
  docs/               接入勘察表、向医院要什么数据
  manifest.json       文件、表、编码、预置问题清单
  validation_queries.sql
  hospital_five_system.db
```

## 覆盖的数据形态

- UTF-8、UTF-8 with BOM、GBK/GB18030；
- 逗号分隔、分号分隔；
- 单文件 CSV、目录、多 Sheet Excel；
- SQLite 只读库；
- 模拟 SFTP 目录。

## 预置问题

`manifest.json` 的 `expected_issues` 列出了 17 个可控问题，包含证据文件、记录键、字段和期望规则 ID。运行 `validation_queries.sql` 可得到标准答案。

## 建议验证顺序

1. 把 `five-systems/HIS/data`、`EMR/data` 等分别登记为目录数据源，确认预览和字段脱敏。
2. 把 `hospital_five_system.db` 登记为 SQLite 数据源，确认 12 张表。
3. 对确认后的资产执行扫描，比较命中规则和 `expected_issues`。
4. 用 `docs/医院数据接入勘察表.xlsx` 和 `docs/向医院要什么数据.md` 做客户沟通。

## 重要限制

- 表结构是常见业务对象的示意，不代表任何厂商真实库表。
- 不包含 HL7/FHIR/DICOM、影像、PDF 报告和真实病历原文。
- 不能替代医院现场的字段字典核对、审批和 POC。
