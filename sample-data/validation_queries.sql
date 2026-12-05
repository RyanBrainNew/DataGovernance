-- 医院数据治理体检 · 预置问题验证 SQL
-- 数据库：sample-data/hospital_demo.db
-- 用途：先得到“标准答案”，再比较产品扫描结果。

-- 1. 患者主索引重复：同一身份证号对应多个患者 ID
SELECT id_card, COUNT(*) AS patient_count, GROUP_CONCAT(patient_id) AS patient_ids
FROM patient_master
WHERE id_card IS NOT NULL AND id_card <> ''
GROUP BY id_card
HAVING COUNT(*) > 1;

-- 2. 入院日期晚于出院日期
SELECT visit_id, patient_id, admit_date, discharge_date
FROM visit
WHERE admit_date <> '' AND discharge_date <> '' AND admit_date > discharge_date;

-- 3. 出院日期为空
SELECT visit_id, patient_id, admit_date, discharge_date
FROM visit
WHERE discharge_date IS NULL OR discharge_date = '';

-- 4. 主要诊断编码缺失
SELECT patient_id, visit_id, diagnosis_type, diagnosis_code, diagnosis_name
FROM hdr_diagnosis
WHERE (diagnosis_code IS NULL OR diagnosis_code = '')
  AND diagnosis_type = '主要诊断';

-- 5. ICD 编码格式异常（示例：长度不足 5 位）
SELECT patient_id, visit_id, diagnosis_code, diagnosis_name
FROM hdr_diagnosis
WHERE diagnosis_code IS NOT NULL AND diagnosis_code <> '' AND LENGTH(diagnosis_code) < 5;

-- 6. 检验单位不一致：同一项目存在多个单位
SELECT item_code, item_name, COUNT(DISTINCT unit) AS unit_count, GROUP_CONCAT(DISTINCT unit) AS units
FROM lab_result
GROUP BY item_code, item_name
HAVING COUNT(DISTINCT unit) > 1;

-- 7. 参考区间缺失
SELECT report_id, item_code, item_name, result_value, unit
FROM lab_result
WHERE reference_range IS NULL OR reference_range = '';

-- 8. 病理 TNM 分期缺失
SELECT report_id, patient_id, pathology_type, tumor_size, tnm, report_text
FROM path_report
WHERE tnm IS NULL OR tnm = '';

-- 9. 医保总费用与明细汇总不一致
SELECT s.settlement_id, s.total_cost, ROUND(SUM(d.amount), 2) AS detail_total,
       ROUND(s.total_cost - SUM(d.amount), 2) AS diff
FROM billing_settlement s
JOIN billing_fee_detail d ON d.settlement_id = s.settlement_id
GROUP BY s.settlement_id, s.total_cost
HAVING ABS(s.total_cost - SUM(d.amount)) > 0.01;

-- 10. 随访日期缺失 / 失访未标记
SELECT followup_id, patient_id, planned_date, followup_date, followup_status, lost_reason
FROM followup_visit
WHERE (followup_date IS NULL OR followup_date = '')
  AND followup_status NOT IN ('失访', '取消');

-- 11. 手术时间缺失或倒挂
SELECT surgery_id, patient_id, operation_start, operation_end
FROM surgery_anesthesia
WHERE operation_start IS NULL OR operation_start = ''
   OR operation_end IS NULL OR operation_end = ''
   OR (operation_start <> '' AND operation_end <> '' AND operation_start > operation_end);

-- 12. 药品名称/剂量单位未归一
SELECT drug_code, drug_name, generic_name, dose, dose_unit, COUNT(*) AS cnt
FROM drug_order
GROUP BY drug_code, drug_name, generic_name, dose_unit
ORDER BY drug_code, drug_name;
