-- 五系统仿真包预置问题验证。可对 hospital_five_system.db 执行。
SELECT id_card, COUNT(*) AS n FROM patient_master GROUP BY id_card HAVING n > 1;
SELECT visit_id FROM visit WHERE discharge_date = '';
SELECT visit_id FROM visit WHERE discharge_date <> '' AND discharge_date < admit_date;
SELECT visit_id FROM hdr_diagnosis WHERE diagnosis_type = '主要诊断' AND diagnosis_code = '';
SELECT visit_id FROM hdr_diagnosis WHERE diagnosis_code <> '' AND length(diagnosis_code) < 4;
SELECT item_code, COUNT(DISTINCT unit) AS units FROM lab_result GROUP BY item_code HAVING units > 1;
SELECT settlement_id FROM billing_settlement WHERE drg_code = '';
SELECT s.settlement_id, s.total_cost, SUM(f.amount) AS detail_total
FROM billing_settlement s JOIN billing_fee_detail f ON f.settlement_id = s.settlement_id
GROUP BY s.settlement_id HAVING ABS(s.total_cost - SUM(f.amount)) > 0.01;
SELECT settlement_id FROM billing_settlement WHERE ABS(total_cost - insurance_pay - self_pay) > 0.01;
SELECT h.visit_id FROM hdr_homepage h JOIN surgery_anesthesia o ON o.visit_id = h.visit_id
WHERE h.primary_operation_code = '';
SELECT h.visit_id FROM hdr_homepage h JOIN visit v ON v.visit_id = h.visit_id
WHERE h.admit_date <> v.admit_date OR h.discharge_date <> v.discharge_date;
SELECT visit_id FROM hdr_homepage
WHERE ABS(length_of_stay - (julianday(discharge_date) - julianday(admit_date) + 1)) > 0.01;
SELECT h.visit_id FROM hdr_homepage h JOIN billing_settlement s ON s.visit_id = h.visit_id
WHERE h.primary_diagnosis_code <> s.diagnosis_code;
SELECT h.visit_id FROM hdr_homepage h JOIN billing_settlement s ON s.visit_id = h.visit_id
WHERE ABS(h.total_cost - s.total_cost) > 0.01;
SELECT o.visit_id FROM surgery_anesthesia o JOIN visit v ON v.visit_id = o.visit_id
WHERE o.operation_start <> '' AND (o.operation_start < v.admit_date OR o.operation_start > v.discharge_date || ' 23:59:59');
SELECT h.visit_id FROM hdr_homepage h JOIN patient_master p ON p.patient_id = h.patient_id
WHERE ABS(h.age - (CAST(substr(h.admit_date, 1, 4) AS INTEGER) - CAST(substr(p.birth_date, 1, 4) AS INTEGER))) > 1;
SELECT visit_id FROM hdr_homepage WHERE discharge_disposition = '死亡' AND death_flag <> '是';
