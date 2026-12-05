CREATE TABLE patient_master (
  patient_id TEXT PRIMARY KEY, empi_id TEXT, name TEXT, id_card TEXT, phone TEXT,
  gender TEXT, birth_date TEXT, address TEXT, created_at TEXT, updated_at TEXT
);
CREATE TABLE visit (
  visit_id TEXT PRIMARY KEY, patient_id TEXT, visit_type TEXT, admit_date TEXT,
  discharge_date TEXT, dept_code TEXT, dept_name TEXT, attending_doctor TEXT,
  diagnosis_code TEXT, diagnosis_name TEXT
);
CREATE TABLE progress_note (
  note_id TEXT PRIMARY KEY, visit_id TEXT, patient_id TEXT, record_time TEXT,
  record_type TEXT, chief_complaint TEXT, present_illness TEXT, past_history TEXT,
  physical_exam TEXT, diagnosis TEXT, treatment TEXT, doctor_name TEXT, dept_name TEXT
);
CREATE TABLE lab_result (
  report_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, item_code TEXT,
  item_name TEXT, result_value TEXT, unit TEXT, reference_range TEXT, report_time TEXT
);
CREATE TABLE hdr_diagnosis (
  patient_id TEXT, visit_id TEXT, diagnosis_type TEXT, diagnosis_code TEXT,
  diagnosis_name TEXT, admit_condition TEXT, diagnosis_order INTEGER, doctor_name TEXT
);
CREATE TABLE billing_settlement (
  settlement_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, drg_code TEXT,
  total_cost REAL, insurance_pay REAL, self_pay REAL, diagnosis_code TEXT,
  admit_date TEXT, discharge_date TEXT
);
CREATE TABLE billing_fee_detail (
  settlement_id TEXT, item_code TEXT, item_name TEXT, amount REAL
);
CREATE TABLE path_report (
  report_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, specimen TEXT,
  pathology_type TEXT, tumor_size TEXT, tnm TEXT, ihc TEXT, report_text TEXT, report_time TEXT
);
CREATE TABLE followup_visit (
  followup_id TEXT PRIMARY KEY, patient_id TEXT, planned_date TEXT, followup_date TEXT,
  ecog TEXT, recurrence TEXT, treatment TEXT, image_result TEXT,
  followup_status TEXT, lost_reason TEXT
);
CREATE TABLE surgery_anesthesia (
  surgery_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, operation_code TEXT,
  operation_name TEXT, operation_start TEXT, operation_end TEXT, anesthesia_type TEXT,
  asa_score TEXT, surgeon TEXT
);
CREATE TABLE drug_order (
  order_id TEXT PRIMARY KEY, patient_id TEXT, visit_id TEXT, drug_code TEXT,
  drug_name TEXT, generic_name TEXT, dose TEXT, dose_unit TEXT, route TEXT, start_time TEXT
);
CREATE TABLE hdr_homepage (
  visit_id TEXT PRIMARY KEY, patient_id TEXT, admit_date TEXT, discharge_date TEXT,
  length_of_stay INTEGER, age INTEGER, primary_diagnosis_code TEXT,
  primary_operation_code TEXT, total_cost REAL, discharge_disposition TEXT,
  death_flag TEXT, transfer_flag TEXT
);
