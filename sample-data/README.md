# 医院数据治理体检 · 合成演示数据包

> 全部数据为合成数据，不含真实患者信息。姓名、身份证号、病历号、电话、地址均为示例，不可用于真实身份识别。

更接近医院现场导出方式的五系统仿真包见 `five-systems/README.md`：按 HIS、EMR、LIS、病案首页、医保分目录，包含 GBK、UTF-8 BOM、分号分隔、多 Sheet Excel、SQLite 和模拟 SFTP。

## 1. 这个数据包解决什么问题

没有医院数据源时，仍然可以验证：

- 连接器能不能连上；
- 元数据扫描能不能识别表/字段；
- 质量规则能不能命中已知问题；
- 体检报告能不能把问题讲清楚；
- 交付流程能不能在 2 周内跑完。

它不是真实医院数据库，也不代表任何厂商的真实表结构。它的作用是**用常见医院系统结构做“可控实验”**：问题已知、结果可验证。

## 2. 文件结构

```
sample-data/
  hospital_demo.db          SQLite 演示库，可直接作为只读数据源
  schema.sql                建表语句
  manifest.json             表清单、字段清单、预置问题清单
  validation_queries.sql    每个预置问题的验证 SQL
  csv/
    patient_master.csv      HIS 患者主索引
    visit.csv               HIS 就诊记录
    progress_note.csv       EMR 病程记录
    lab_result.csv          LIS 检验结果
    hdr_diagnosis.csv       病案首页诊断
    billing_settlement.csv  医保结算
    billing_fee_detail.csv  医保费用明细
    path_report.csv         病理报告
    followup_visit.csv      随访记录
    surgery_anesthesia.csv  手术麻醉
    drug_order.csv          医嘱用药
```

## 3. 怎么连接

### SQLite

```text
jdbc:sqlite:C:\path\to\sample-data\hospital_demo.db
```

只读连接串（示例）：

```text
jdbc:sqlite:file:C:\path\to\sample-data\hospital_demo.db?mode=ro
```

### CSV

把 `sample-data/csv/` 当作一个文件目录数据源，按文件名映射表名。CSV 使用 UTF-8 with BOM，Excel 可直接打开。

## 4. 表与业务含义

| 表 | 对应系统 | 业务含义 | 关键字段 |
| --- | --- | --- | --- |
| `patient_master` | HIS | 患者主索引 | `patient_id`, `empi_id`, `id_card`, `phone` |
| `visit` | HIS | 就诊记录 | `visit_id`, `admit_date`, `discharge_date`, `diagnosis_code` |
| `progress_note` | EMR | 病程记录/入院记录 | `chief_complaint`, `present_illness`, `past_history` |
| `lab_result` | LIS | 检验结果 | `item_code`, `result_value`, `unit`, `reference_range` |
| `hdr_diagnosis` | 病案首页 | 诊断 | `diagnosis_code`, `diagnosis_name`, `diagnosis_type` |
| `billing_settlement` | 医保结算 | 结算清单 | `drg_code`, `total_cost`, `insurance_pay` |
| `billing_fee_detail` | 医保结算 | 费用明细 | `settlement_id`, `amount` |
| `path_report` | 病理 | 病理报告 | `pathology_type`, `tnm`, `ihc`, `report_text` |
| `followup_visit` | 随访 | 随访记录 | `planned_date`, `followup_date`, `followup_status` |
| `surgery_anesthesia` | 手术麻醉 | 手术/麻醉记录 | `operation_start`, `operation_end` |
| `drug_order` | 药品 | 医嘱用药 | `drug_name`, `generic_name`, `dose_unit` |

> 表名和字段名是示意，不是厂商标准。真实项目必须做字段映射。

## 5. 预置的 10 类问题

| 编号 | 表 | 预置问题 | 期望命中的规则 |
| --- | --- | --- | --- |
| 1 | `patient_master` | P0001/P0002 同一身份证号 | 患者主索引重复 |
| 2 | `visit` | V00002 出院早于入院；V00003 出院日期为空 | 入院日期晚于出院日期 |
| 3 | `hdr_diagnosis` | 部分主要诊断编码为空 | 主要诊断编码缺失 |
| 4 | `hdr_diagnosis` | `C34` 编码过短 | ICD 编码格式异常 |
| 5 | `lab_result` | WBC/HGB/CREA 单位混用 | 检验单位不一致 |
| 6 | `path_report` | 部分 TNM 为空 | 病理 TNM 分期缺失 |
| 7 | `billing_settlement` + `billing_fee_detail` | 总费用与明细汇总不一致 | 医保总费用与明细不一致 |
| 8 | `followup_visit` | 随访日期为空、失访未标记 | 随访日期缺失/失访未标记 |
| 9 | `surgery_anesthesia` | 手术时间缺失或倒挂 | 手术记录时间空洞 |
| 10 | `drug_order` | 商品名/通用名混用，mg/g 混用 | 药品名称/剂量单位未归一 |

## 6. 建议的验证顺序

### 第一层：连接与元数据

- 能否连接 SQLite；
- 能否识别 12 张表；
- 能否识别每张表的字段、类型、行数；
- 能否生成资产目录。

### 第二层：规则命中

- 跑 `validation_queries.sql`，记录每个问题的“标准答案”；
- 跑产品规则，比较命中数、漏报数、误报数；
- 目标：10 类问题至少命中 8 类，误报不超过 2 条。

### 第三层：报告与交付

- 报告能否用业务语言解释问题；
- 能否给出责任人、优先级、整改建议；
- 客户能否在 30 分钟内看懂并指定下一步。

## 7. 局限

- 数据量小，不代表真实医院的性能和数据分布；
- 表结构是示意，不代表任何厂商；
- 没有 DICOM 影像、PDF 报告、HL7 消息；
- 不能替代真实医院的 POC。

它的价值是：**在没有医院数据之前，把产品逻辑、规则和报告先跑通。**
