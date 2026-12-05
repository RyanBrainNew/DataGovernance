/* 澄源 · 医疗数据治理平台（演示原型）
 * 所有数据均为演示数据，不连接真实医院系统。
 */

const ICONS = {
  overview: '<rect x="3" y="3" width="7" height="7" rx="1.4"/><rect x="14" y="3" width="7" height="7" rx="1.4"/><rect x="3" y="14" width="7" height="7" rx="1.4"/><rect x="14" y="14" width="7" height="7" rx="1.4"/>',
  plug: '<path d="M9 3v5M15 3v5"/><path d="M7 8h10v3a5 5 0 0 1-10 0V8Z"/><path d="M12 16v5"/>',
  database: '<ellipse cx="12" cy="5.5" rx="7.5" ry="3"/><path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/><path d="M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/>',
  check: '<path d="M4 12.5 9 17l11-11"/><path d="M20 12a8 8 0 1 1-4.3-7.1"/>',
  mapping: '<path d="M4 7h11M12 4l3 3-3 3"/><path d="M20 17H9M12 14l-3 3 3 3"/>',
  shield: '<path d="M12 3 5 6v5c0 4.2 2.9 7.6 7 9 4.1-1.4 7-4.8 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
  layers: '<path d="m12 3 9 5-9 5-9-5 9-5Z"/><path d="m3 12 9 5 9-5"/><path d="m3 16 9 5 9-5"/>',
  stethoscope: '<path d="M6 4v5a4 4 0 0 0 8 0V4"/><path d="M10 13v2a5 5 0 0 0 10 0v-2"/><circle cx="20" cy="10" r="2"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  checkSmall: '<path d="m5 12 4 4L19 6"/>',
  warning: '<path d="M12 4 3 20h18L12 4Z"/><path d="M12 9v5M12 17h.01"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5"/><path d="M4 19h16"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.7-4L3 10"/><path d="M4 5v5h5"/><path d="M4 13a8 8 0 0 0 14.7 4L21 14"/><path d="M20 19v-5h-5"/>',
  arrow: '<path d="M4 12h15M14 7l5 5-5 5"/>',
  chevron: '<path d="m8 10 4 4 4-4"/>',
  filter: '<path d="M4 5h16M7 12h10M10 19h4"/>',
  help: '<circle cx="12" cy="12" r="9"/><path d="M9.8 9.3a2.4 2.4 0 1 1 3.4 2.2c-.8.4-1.2 1-1.2 1.8"/><path d="M12 16.7h.01"/>',
  bell: '<path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/>',
  menu: '<path d="M4 7h16M4 12h16M4 17h16"/>',
  spark: '<path d="m12 3 1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3Z"/><path d="m18 16 .7 2.3L21 19l-2.3.7L18 22l-.7-2.3L15 19l2.3-.7L18 16Z"/>',
  file: '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/>',
  user: '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
  lock: '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V8a4 4 0 0 1 8 0v2"/>',
  eye: '<path d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>',
  link: '<path d="M10 13a5 5 0 0 0 7 0l2-2a5 5 0 0 0-7-7l-1 1"/><path d="M14 11a5 5 0 0 0-7 0l-2 2a5 5 0 0 0 7 7l1-1"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  play: '<path d="m8 5 11 7-11 7V5Z"/>',
  settings: '<circle cx="12" cy="12" r="3"/><path d="M19 12a7 7 0 0 0-.1-1l2-1.5-2-3.4-2.3 1a7 7 0 0 0-1.7-1L14.5 3h-5l-.4 2.6a7 7 0 0 0-1.7 1l-2.3-1-2 3.4L5.1 11a7 7 0 0 0 0 2l-2 1.5 2 3.4 2.3-1a7 7 0 0 0 1.7 1l.4 2.6h5l.4-2.6a7 7 0 0 0 1.7-1l2.3 1 2-3.4-2-1.5a7 7 0 0 0 .1-1Z"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  book: '<path d="M4 5a3 3 0 0 1 3-2h5v18H7a3 3 0 0 1-3-3V5Z"/><path d="M20 5a3 3 0 0 0-3-2h-5v18h5a3 3 0 0 0 3-3V5Z"/>',
  sliders: '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
  external: '<path d="M14 4h6v6"/><path d="m20 4-9 9"/><path d="M18 14v5H5V6h5"/>',
  copy: '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/>',
  alertCircle: '<circle cx="12" cy="12" r="9"/><path d="M12 8v5M12 16h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  git: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M6 8.5v3A2.5 2.5 0 0 0 8.5 14H12M18 8.5v3a2.5 2.5 0 0 1-2.5 2.5H12"/>',
  building: '<path d="M4 21V5l8-2v18"/><path d="M12 8h8v13"/><path d="M7 8h2M7 12h2M7 16h2M15 12h2M15 16h2"/>',
  lockSmall: '<rect x="6" y="11" width="12" height="9" rx="2"/><path d="M9 11V9a3 3 0 0 1 6 0v2"/>',
  upload: '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 20h16"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
  activity: '<path d="M3 12h4l2-7 4 14 2-7h6"/>',
};

function icon(name, size = 18) {
  const glyph = ICONS[name] || ICONS.info;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${glyph}</svg>`;
}

const HOSPITALS = [
  {
    id: "demo1",
    name: "鲁中医科大学附属医院",
    short: "鲁",
    meta: "三甲 · 2,200 床 · 演示环境",
  },
  {
    id: "demo2",
    name: "清河区人民医院",
    short: "清",
    meta: "二甲 · 800 床 · 演示环境",
  },
];

const NAV = [
  {
    label: "治理",
    items: [
      { route: "overview", label: "治理驾驶舱", icon: "overview" },
      { route: "sources", label: "数据接入", icon: "plug", count: "18" },
      { route: "catalog", label: "资产目录", icon: "database", count: "1,284" },
      { route: "quality", label: "质量管理", icon: "check", count: "37" },
      { route: "standards", label: "标准映射", icon: "mapping", count: "128" },
    ],
  },
  {
    label: "合规",
    items: [{ route: "compliance", label: "隐私合规", icon: "shield", count: "12" }],
  },
  {
    label: "应用",
    items: [
      { route: "datasets", label: "数据集工坊", icon: "layers", count: "37" },
      { route: "specialty", label: "专病工作台", icon: "stethoscope" },
    ],
  },
];

const ROUTE_META = {
  overview: { title: "治理驾驶舱", crumb: "治理驾驶舱" },
  sources: { title: "数据接入", crumb: "数据接入" },
  catalog: { title: "资产目录", crumb: "资产目录" },
  quality: { title: "质量管理", crumb: "质量管理" },
  standards: { title: "标准映射", crumb: "标准映射" },
  compliance: { title: "隐私合规", crumb: "隐私合规" },
  datasets: { title: "数据集工坊", crumb: "数据集工坊" },
  specialty: { title: "专病工作台", crumb: "专病工作台" },
};

const DATA = {
  qualityTrend: [77.8, 78.6, 79.1, 80.4, 80.1, 81.7, 82.6, 82.9, 84.2, 85.1, 85.8, 86.4],
  domainDist: [
    { name: "临床", value: 42, count: 539 },
    { name: "检验", value: 18, count: 231 },
    { name: "影像", value: 14, count: 180 },
    { name: "病案", value: 10, count: 128 },
    { name: "医保", value: 8, count: 103 },
    { name: "运营", value: 5, count: 64 },
    { name: "科研", value: 3, count: 39 },
  ],
  sources: [
    { id: "his", name: "HIS 医院信息系统", code: "HIS", type: "数据库", domain: "临床", mode: "只读账号 · 增量", last: "2 分钟前", tables: 186, fields: 4210, status: "正常", owner: "信息中心 · 张工", quality: 92, note: "Oracle 19c，只读视图，5 分钟增量。" },
    { id: "emr", name: "EMR 电子病历", code: "EMR", type: "数据库", domain: "临床", mode: "CDC · 实时", last: "30 秒前", tables: 142, fields: 3386, status: "正常", owner: "信息中心 · 李工", quality: 89, note: "SQL Server，CDC 捕获，含病程记录、入院记录、出院小结。" },
    { id: "lis", name: "LIS 检验系统", code: "LIS", type: "数据库", domain: "检验", mode: "定时 · 15 分钟", last: "8 分钟前", tables: 96, fields: 1980, status: "正常", owner: "检验科 · 周工", quality: 93, note: "Oracle，检验结果、参考区间、单位。" },
    { id: "pacs", name: "PACS 影像归档", code: "PACS", type: "影像", domain: "影像", mode: "DICOM · 文件", last: "12 分钟前", tables: 38, fields: 642, status: "正常", owner: "影像科 · 陈工", quality: 91, note: "DICOM 归档，检查索引与报告文本。" },
    { id: "hdr", name: "病案首页", code: "HDR", type: "文件", domain: "病案", mode: "SFTP · 每日", last: "今天 06:20", tables: 24, fields: 486, status: "正常", owner: "病案室 · 刘老师", quality: 96, note: "卫健委上报格式，含诊断、手术、费用。" },
    { id: "billing", name: "医保结算", code: "YB", type: "接口", domain: "医保", mode: "API · 每日", last: "今天 05:40", tables: 31, fields: 720, status: "延迟", owner: "医保办 · 赵老师", quality: 87, note: "医保结算清单，昨日接口延迟 42 分钟。" },
    { id: "path", name: "病理系统", code: "PATH", type: "文件", domain: "临床", mode: "文件 · 每小时", last: "36 分钟前", tables: 18, fields: 316, status: "正常", owner: "病理科 · 孙老师", quality: 84, note: "病理报告 PDF + 结构化字段。" },
    { id: "follow", name: "随访系统", code: "FU", type: "接口", domain: "科研", mode: "API · 每日", last: "今天 07:10", tables: 22, fields: 388, status: "正常", owner: "科研处 · 王老师", quality: 76, note: "专病随访表单，缺失率较高。" },
    { id: "anesthesia", name: "手术麻醉系统", code: "AIMS", type: "数据库", domain: "临床", mode: "只读账号 · 增量", last: "5 分钟前", tables: 46, fields: 914, status: "正常", owner: "麻醉科 · 何工", quality: 90, note: "手术记录、麻醉记录、术中事件。" },
    { id: "transfusion", name: "输血系统", code: "BLOOD", type: "数据库", domain: "临床", mode: "定时 · 1 小时", last: "28 分钟前", tables: 17, fields: 242, status: "正常", owner: "输血科 · 郑老师", quality: 88, note: "输血申请、配血、输注记录。" },
    { id: "pe", name: "体检系统", code: "PE", type: "接口", domain: "运营", mode: "API · 每日", last: "今天 04:50", tables: 29, fields: 612, status: "正常", owner: "体检中心 · 吴老师", quality: 85, note: "体检套餐、检查结果、总检建议。" },
    { id: "ecg", name: "心电系统", code: "ECG", type: "文件", domain: "影像", mode: "PDF · 每小时", last: "42 分钟前", tables: 12, fields: 186, status: "正常", owner: "心功能室 · 徐老师", quality: 82, note: "心电报告 PDF 与诊断结论。" },
    { id: "us", name: "超声系统", code: "US", type: "文件", domain: "影像", mode: "文件 · 每小时", last: "18 分钟前", tables: 14, fields: 228, status: "异常", owner: "超声科 · 高老师", quality: 79, note: "昨日 22:10 后未同步，待排查。" },
    { id: "endo", name: "内镜系统", code: "ENDO", type: "文件", domain: "影像", mode: "文件 · 每日", last: "今天 06:55", tables: 11, fields: 174, status: "正常", owner: "消化内科 · 马老师", quality: 83, note: "内镜报告与图像索引。" },
    { id: "drug", name: "药品系统", code: "DRUG", type: "数据库", domain: "临床", mode: "只读账号 · 每日", last: "今天 05:20", tables: 34, fields: 688, status: "正常", owner: "药剂科 · 罗老师", quality: 91, note: "药品目录、医嘱、发药记录。" },
    { id: "consumable", name: "耗材系统", code: "CONS", type: "数据库", domain: "运营", mode: "只读账号 · 每日", last: "今天 05:30", tables: 21, fields: 402, status: "正常", owner: "设备科 · 蒋工", quality: 86, note: "高值耗材、植入物、使用记录。" },
    { id: "nursing", name: "护理系统", code: "NUR", type: "数据库", domain: "临床", mode: "只读账号 · 增量", last: "6 分钟前", tables: 27, fields: 518, status: "正常", owner: "护理部 · 韩老师", quality: 87, note: "护理记录、生命体征、评估量表。" },
    { id: "integration", name: "集成平台", code: "ESB", type: "接口", domain: "临床", mode: "HL7 · 实时", last: "1 分钟前", tables: 45, fields: 982, status: "正常", owner: "信息中心 · 张工", quality: 94, note: "HL7 v2 消息，患者、就诊、医嘱事件。" },
  ],
  assets: [
    {
      id: "progress_note",
      name: "病程记录",
      code: "emr.progress_note",
      domain: "临床",
      type: "非结构化",
      fields: 12,
      sensitivity: "L3",
      quality: 82,
      owner: "病案室 · 刘老师",
      updated: "2026-12-04 07:42",
      freq: "实时",
      rows: "1,842,610",
      tags: ["长文本", "含敏感信息", "需结构化"],
      sample: "患者女，78 岁，因“反复胸闷 3 天”入院。入院后完善检查，行冠脉造影提示前降支中段狭窄约 80%，于 2026-11-18 行 PCI 术，植入支架 1 枚。术后恢复可，今日出院。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "98%"],
        ["visit_id", "就诊流水号", "varchar(64)", "L3", "100%"],
        ["record_type", "记录类型", "varchar(32)", "L2", "100%"],
        ["record_time", "记录时间", "datetime", "L2", "99.8%"],
        ["chief_complaint", "主诉", "text", "L3", "91%"],
        ["present_illness", "现病史", "text", "L3", "88%"],
        ["past_history", "既往史", "text", "L3", "84%"],
        ["physical_exam", "体格检查", "text", "L3", "81%"],
        ["diagnosis", "诊断", "text", "L3", "93%"],
        ["treatment", "治疗经过", "text", "L3", "79%"],
        ["doctor_name", "医师签名", "varchar(32)", "L4", "97%"],
        ["dept_name", "科室", "varchar(64)", "L2", "99%"],
      ],
      dims: [["完整性", 86], ["准确性", 79], ["一致性", 84], ["及时性", 96], ["唯一性", 91]],
      lineage: ["EMR 数据库", "ODS 贴源层", "病历结构化", "病程记录资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["病案室", "原文查看", "长期", "已授权"],
        ["科研处", "脱敏后使用", "2026-12-31", "审批中"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
    {
      id: "patient_master",
      name: "患者主索引",
      code: "his.patient_master",
      domain: "临床",
      type: "主数据",
      fields: 28,
      sensitivity: "L4",
      quality: 94,
      owner: "信息中心 · 张工",
      updated: "2026-12-04 08:12",
      freq: "实时",
      rows: "486,920",
      tags: ["主数据", "高敏", "跨系统关联"],
      sample: "患者主索引演示记录：院内 ID P0000001，姓名已脱敏，身份证号已哈希，联系电话已掩码。",
      fieldRows: [
        ["patient_id", "院内患者 ID", "varchar(64)", "L3", "100%"],
        ["empi_id", "EMPI 主索引", "varchar(64)", "L3", "99.9%"],
        ["name", "姓名", "varchar(64)", "L4", "99.8%"],
        ["id_card", "身份证号", "varchar(64)", "L4", "97.2%"],
        ["phone", "联系电话", "varchar(32)", "L4", "91.4%"],
        ["gender", "性别", "char(1)", "L2", "99.9%"],
        ["birth_date", "出生日期", "date", "L3", "98.6%"],
        ["address", "家庭住址", "text", "L4", "86.1%"],
      ],
      dims: [["完整性", 97], ["准确性", 95], ["一致性", 92], ["及时性", 99], ["唯一性", 88]],
      lineage: ["HIS", "EMPI 匹配", "主数据管理", "患者主索引资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["临床科室", "按就诊查看", "长期", "已授权"],
        ["科研处", "仅脱敏 ID", "2026-12-31", "已授权"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
    {
      id: "lab_result",
      name: "检验结果",
      code: "lis.lab_result",
      domain: "检验",
      type: "结构化",
      fields: 36,
      sensitivity: "L3",
      quality: 88,
      owner: "检验科 · 周工",
      updated: "2026-12-04 08:05",
      freq: "15 分钟",
      rows: "28,640,118",
      tags: ["结构化", "参考区间", "单位不一"],
      sample: "检验结果演示记录：白细胞计数 6.8 ×10^9/L，参考区间 3.5–9.5；血红蛋白 128 g/L，参考区间 115–150。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["visit_id", "就诊流水号", "varchar(64)", "L3", "99.9%"],
        ["report_id", "报告号", "varchar(64)", "L2", "100%"],
        ["item_code", "检验项目代码", "varchar(32)", "L2", "98.4%"],
        ["item_name", "检验项目名称", "varchar(128)", "L2", "99.1%"],
        ["result_value", "结果值", "varchar(128)", "L3", "97.8%"],
        ["unit", "单位", "varchar(32)", "L2", "94.2%"],
        ["reference_range", "参考区间", "varchar(128)", "L2", "91.6%"],
      ],
      dims: [["完整性", 95], ["准确性", 91], ["一致性", 83], ["及时性", 94], ["唯一性", 97]],
      lineage: ["LIS", "ODS 贴源层", "检验标准化", "检验结果资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["临床科室", "按就诊查看", "长期", "已授权"],
        ["科研处", "脱敏后使用", "2026-12-31", "已授权"],
        ["第三方合作方", "聚合结果", "2026-12-31", "审批中"],
      ],
    },
    {
      id: "pacs_index",
      name: "影像检查索引",
      code: "pacs.study_index",
      domain: "影像",
      type: "影像",
      fields: 22,
      sensitivity: "L3",
      quality: 91,
      owner: "影像科 · 陈工",
      updated: "2026-12-04 07:58",
      freq: "12 分钟",
      rows: "1,286,402",
      tags: ["DICOM", "检查索引", "报告关联"],
      sample: "影像检查索引演示记录：胸部 CT 平扫，检查号 CT000001，报告结论“右肺上叶结节，建议随访”。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["study_uid", "检查 UID", "varchar(128)", "L2", "100%"],
        ["modality", "检查模态", "varchar(16)", "L2", "99.9%"],
        ["body_part", "检查部位", "varchar(64)", "L2", "96.8%"],
        ["study_date", "检查日期", "date", "L2", "99.6%"],
        ["report_text", "报告文本", "text", "L3", "88.4%"],
        ["report_doctor", "报告医师", "varchar(32)", "L4", "97.1%"],
        ["image_count", "图像数量", "int", "L1", "100%"],
      ],
      dims: [["完整性", 96], ["准确性", 93], ["一致性", 89], ["及时性", 92], ["唯一性", 95]],
      lineage: ["PACS", "DICOM 索引", "报告关联", "影像检查索引资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["影像科", "原文查看", "长期", "已授权"],
        ["科研处", "脱敏影像索引", "2026-12-31", "已授权"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
    {
      id: "discharge",
      name: "出院小结",
      code: "emr.discharge_summary",
      domain: "临床",
      type: "非结构化",
      fields: 16,
      sensitivity: "L3",
      quality: 79,
      owner: "病案室 · 刘老师",
      updated: "2026-12-04 07:20",
      freq: "实时",
      rows: "642,180",
      tags: ["长文本", "出院转归", "需结构化"],
      sample: "出院小结演示记录：患者因“发现肺部结节 1 月”入院，行胸腔镜肺叶切除术，术后病理提示浸润性腺癌，恢复良好，今日出院。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["admit_date", "入院日期", "date", "L2", "99.2%"],
        ["discharge_date", "出院日期", "date", "L2", "99.1%"],
        ["admission_diagnosis", "入院诊断", "text", "L3", "93.4%"],
        ["discharge_diagnosis", "出院诊断", "text", "L3", "92.8%"],
        ["operation_name", "手术名称", "text", "L3", "86.5%"],
        ["pathology", "病理结果", "text", "L3", "81.2%"],
        ["discharge_status", "离院方式", "varchar(32)", "L2", "97.6%"],
      ],
      dims: [["完整性", 82], ["准确性", 77], ["一致性", 80], ["及时性", 88], ["唯一性", 93]],
      lineage: ["EMR", "ODS 贴源层", "出院小结结构化", "出院小结资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["病案室", "原文查看", "长期", "已授权"],
        ["科研处", "脱敏后使用", "2026-12-31", "已授权"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
    {
      id: "hdr_diagnosis",
      name: "病案首页诊断",
      code: "hdr.diagnosis",
      domain: "病案",
      type: "结构化",
      fields: 18,
      sensitivity: "L2",
      quality: 96,
      owner: "病案室 · 刘老师",
      updated: "2026-12-04 06:30",
      freq: "每日",
      rows: "486,920",
      tags: ["ICD-10", "上报口径", "高质量"],
      sample: "病案首页诊断演示记录：主要诊断 C34.900 肺恶性肿瘤，其他诊断 I10.x00 高血压病。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["visit_id", "就诊流水号", "varchar(64)", "L3", "99.9%"],
        ["diagnosis_type", "诊断类型", "varchar(16)", "L2", "99.7%"],
        ["diagnosis_code", "ICD-10 编码", "varchar(16)", "L2", "96.4%"],
        ["diagnosis_name", "诊断名称", "varchar(256)", "L2", "98.1%"],
        ["admit_condition", "入院病情", "varchar(16)", "L2", "94.3%"],
        ["diagnosis_order", "诊断顺序", "int", "L1", "100%"],
        ["doctor_name", "医师签名", "varchar(32)", "L4", "97.8%"],
      ],
      dims: [["完整性", 98], ["准确性", 97], ["一致性", 96], ["及时性", 94], ["唯一性", 99]],
      lineage: ["病案首页", "ODS 贴源层", "ICD 标准化", "病案首页诊断资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["病案室", "原文查看", "长期", "已授权"],
        ["医保办", "聚合分析", "长期", "已授权"],
        ["科研处", "脱敏后使用", "2026-12-31", "已授权"],
      ],
    },
    {
      id: "settlement",
      name: "医保结算清单",
      code: "billing.settlement",
      domain: "医保",
      type: "结构化",
      fields: 42,
      sensitivity: "L3",
      quality: 87,
      owner: "医保办 · 赵老师",
      updated: "2026-12-04 05:40",
      freq: "每日",
      rows: "1,024,360",
      tags: ["DRG", "费用", "接口延迟"],
      sample: "医保结算演示记录：DRG 组 MA39006，总费用 34,654 元，医保支付 21,860 元，个人自付 12,794 元。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["settlement_id", "结算流水号", "varchar(64)", "L2", "100%"],
        ["drg_code", "DRG 组代码", "varchar(32)", "L2", "93.8%"],
        ["total_cost", "总费用", "decimal(14,2)", "L3", "99.2%"],
        ["insurance_pay", "医保支付", "decimal(14,2)", "L3", "98.7%"],
        ["self_pay", "个人自付", "decimal(14,2)", "L3", "98.9%"],
        ["admit_date", "入院日期", "date", "L2", "99.1%"],
        ["discharge_date", "出院日期", "date", "L2", "99.0%"],
      ],
      dims: [["完整性", 94], ["准确性", 89], ["一致性", 85], ["及时性", 76], ["唯一性", 97]],
      lineage: ["医保结算", "ODS 贴源层", "DRG 标准化", "医保结算清单资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["医保办", "明细查看", "长期", "已授权"],
        ["运营管理部", "聚合分析", "长期", "已授权"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
    {
      id: "path_report",
      name: "病理报告",
      code: "path.report",
      domain: "临床",
      type: "非结构化",
      fields: 14,
      sensitivity: "L3",
      quality: 84,
      owner: "病理科 · 孙老师",
      updated: "2026-12-04 07:06",
      freq: "每小时",
      rows: "218,406",
      tags: ["PDF", "TNM 分期", "免疫组化"],
      sample: "病理报告演示记录：右肺上叶浸润性腺癌，腺泡型为主，肿瘤大小 2.6 cm，胸膜未见侵犯，淋巴结 0/12 阳性，TNM 分期 pT1cN0M0。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["report_id", "病理报告号", "varchar(64)", "L2", "100%"],
        ["specimen", "标本部位", "varchar(128)", "L2", "96.2%"],
        ["pathology_type", "病理类型", "varchar(128)", "L3", "91.8%"],
        ["tumor_size", "肿瘤大小", "varchar(64)", "L3", "88.4%"],
        ["tnm", "TNM 分期", "varchar(32)", "L3", "82.6%"],
        ["ihc", "免疫组化", "text", "L3", "79.1%"],
        ["report_text", "报告原文", "text", "L3", "97.4%"],
      ],
      dims: [["完整性", 88], ["准确性", 86], ["一致性", 81], ["及时性", 84], ["唯一性", 96]],
      lineage: ["病理系统", "PDF 解析", "TNM 抽取", "病理报告资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["病理科", "原文查看", "长期", "已授权"],
        ["科研处", "脱敏后使用", "2026-12-31", "审批中"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
    {
      id: "drug_order",
      name: "医嘱用药",
      code: "drug.order",
      domain: "临床",
      type: "结构化",
      fields: 26,
      sensitivity: "L3",
      quality: 90,
      owner: "药剂科 · 罗老师",
      updated: "2026-12-04 08:01",
      freq: "实时",
      rows: "36,482,910",
      tags: ["医嘱", "药品编码", "剂量单位"],
      sample: "医嘱用药演示记录：注射用培美曲塞 500 mg/m²，静脉滴注，第 1 天，21 天周期。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["order_id", "医嘱号", "varchar(64)", "L2", "100%"],
        ["drug_code", "药品编码", "varchar(32)", "L2", "95.6%"],
        ["drug_name", "药品名称", "varchar(128)", "L2", "96.8%"],
        ["dose", "剂量", "decimal(10,2)", "L3", "93.2%"],
        ["dose_unit", "剂量单位", "varchar(16)", "L2", "91.4%"],
        ["route", "给药途径", "varchar(32)", "L2", "94.9%"],
        ["start_time", "开始时间", "datetime", "L2", "98.7%"],
      ],
      dims: [["完整性", 94], ["准确性", 91], ["一致性", 87], ["及时性", 96], ["唯一性", 98]],
      lineage: ["药品系统", "ODS 贴源层", "药品归一", "医嘱用药资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["药剂科", "明细查看", "长期", "已授权"],
        ["科研处", "脱敏后使用", "2026-12-31", "已授权"],
        ["第三方合作方", "聚合结果", "2026-12-31", "审批中"],
      ],
    },
    {
      id: "followup",
      name: "专病随访记录",
      code: "followup.visit",
      domain: "科研",
      type: "结构化",
      fields: 32,
      sensitivity: "L3",
      quality: 76,
      owner: "科研处 · 王老师",
      updated: "2026-12-04 07:10",
      freq: "每日",
      rows: "86,420",
      tags: ["随访", "缺失率高", "专病"],
      sample: "随访记录演示记录：术后 3 个月随访，ECOG 1 分，无复发征象，继续定期复查。",
      fieldRows: [
        ["patient_id", "患者主索引", "varchar(64)", "L4", "100%"],
        ["followup_id", "随访号", "varchar(64)", "L2", "100%"],
        ["followup_date", "随访日期", "date", "L2", "96.4%"],
        ["ecog", "ECOG 评分", "varchar(8)", "L3", "78.2%"],
        ["recurrence", "复发情况", "varchar(32)", "L3", "71.8%"],
        ["treatment", "后续治疗", "text", "L3", "68.4%"],
        ["image_result", "影像复查", "text", "L3", "62.1%"],
        ["lost_reason", "失访原因", "varchar(128)", "L2", "54.6%"],
      ],
      dims: [["完整性", 68], ["准确性", 79], ["一致性", 74], ["及时性", 82], ["唯一性", 91]],
      lineage: ["随访系统", "ODS 贴源层", "随访标准化", "专病随访记录资产"],
      permissions: [
        ["信息中心", "元数据查看", "长期", "已授权"],
        ["科研处", "明细查看", "长期", "已授权"],
        ["临床科室", "按项目查看", "2026-12-31", "已授权"],
        ["第三方合作方", "禁止访问", "-", "未授权"],
      ],
    },
  ],
  rules: [
    { id: "r1", name: "患者主索引重复", object: "his.patient_master", dimension: "唯一性", pass: 79.2, issues: 1284, trend: "-2.1%", status: "未通过", severity: "高", owner: "信息中心 · 张工", root: "EMPI 匹配阈值过宽，历史档案与新建档案未合并。", suggestion: "先冻结自动合并，改为人工复核；对姓名+出生日期+身份证后四位建立候选队列。", samples: ["P000128 / P004921：姓名、出生日期一致，身份证号不同", "P001873 / P006120：同一手机号，姓名同音不同字", "P003410 / P003411：重复建档，就诊记录分散"] },
    { id: "r2", name: "入院日期晚于出院日期", object: "emr.discharge_summary", dimension: "有效性", pass: 99.8, issues: 12, trend: "+0.3%", status: "未通过", severity: "中", owner: "病案室 · 刘老师", root: "手工录入日期，缺少前后置校验。", suggestion: "在采集端增加日期逻辑校验，异常记录退回病案室。", samples: ["P002104：入院 2026-11-20，出院 2026-11-18", "P004821：入院 2026-10-08，出院 2026-10-01"] },
    { id: "r3", name: "主要诊断编码缺失", object: "hdr.diagnosis", dimension: "完整性", pass: 92.1, issues: 486, trend: "-0.8%", status: "未通过", severity: "高", owner: "病案室 · 刘老师", root: "部分出院未归档，病案首页尚未编码。", suggestion: "按出院日期生成待办，超过 7 天未编码自动提醒。", samples: ["P001920：出院 2026-11-28，主要诊断为空", "P003782：出院 2026-11-30，编码状态为“待编”"] },
    { id: "r4", name: "检验单位不一致", object: "lis.lab_result", dimension: "一致性", pass: 87.4, issues: 233, trend: "+1.2%", status: "未通过", severity: "中", owner: "检验科 · 周工", root: "不同厂商设备使用不同单位，未做 UCUM 归一。", suggestion: "建立项目-单位映射表，历史数据按报告版本回刷。", samples: ["白细胞计数：10^9/L 与 /uL 混用", "血红蛋白：g/L 与 g/dL 混用", "肌酐：umol/L 与 mg/dL 混用"] },
    { id: "r5", name: "身份证号未脱敏", object: "his.patient_master", dimension: "合规", pass: 100, issues: 0, trend: "0%", status: "通过", severity: "低", owner: "信息中心 · 张工", root: "已启用统一脱敏策略。", suggestion: "保持策略，新增数据源接入时自动继承。", samples: [] },
    { id: "r6", name: "手术记录时间空洞", object: "anesthesia.operation", dimension: "及时性", pass: 95.3, issues: 74, trend: "-0.4%", status: "未通过", severity: "中", owner: "麻醉科 · 何工", root: "手术开始/结束时间未回写，部分依赖护理记录补录。", suggestion: "从麻醉系统事件表抽取时间，缺失时以护理记录兜底并标记来源。", samples: ["P000882：手术开始时间缺失", "P002913：手术结束时间早于开始时间"] },
    { id: "r7", name: "药品名称未归一", object: "drug.order", dimension: "一致性", pass: 81.6, issues: 642, trend: "+0.6%", status: "未通过", severity: "高", owner: "药剂科 · 罗老师", root: "院内商品名、通用名、医保名并存，缺少统一药品主数据。", suggestion: "以通用名+规格+剂型建立主数据，商品名做别名映射。", samples: ["阿托伐他汀钙片 / 立普妥 / 阿托伐他汀", "注射用培美曲塞 / 培美曲塞二钠"] },
    { id: "r8", name: "病理 TNM 分期缺失", object: "path.report", dimension: "完整性", pass: 88.9, issues: 318, trend: "-1.1%", status: "未通过", severity: "高", owner: "病理科 · 孙老师", root: "部分报告为自由文本，未按结构化模板书写。", suggestion: "上线结构化病理模板；对历史报告用 LLM 抽取 + 人工复核。", samples: ["P001428：报告提到“未见淋巴结转移”，未写 N 分期", "P003920：TNM 字段为空，原文有 pT2aN0M0"] },
  ],
  mappings: [
    { id: "m1", type: "诊断编码", source: "2型糖尿病", system: "HIS 诊断字典", target: "E11.900", name: "2型糖尿病，未特指", confidence: 0.98, status: "已确认", evidence: "院内诊断名称与 ICD-10 国临版 2.0 完全匹配。" },
    { id: "m2", type: "诊断编码", source: "T2DM", system: "EMR 诊断文本", target: "E11.900", name: "2型糖尿病，未特指", confidence: 0.96, status: "待确认", evidence: "缩写词，结合上下文“糖尿病史 10 年”推荐。" },
    { id: "m3", type: "诊断编码", source: "高血压病", system: "HIS 诊断字典", target: "I10.x00", name: "原发性高血压", confidence: 0.94, status: "已确认", evidence: "院内诊断名称与 ICD-10 国临版 2.0 匹配。" },
    { id: "m4", type: "诊断编码", source: "肺腺癌", system: "病理报告", target: "C34.900", name: "肺恶性肿瘤，未特指", confidence: 0.91, status: "待确认", evidence: "病理报告“浸润性腺癌”，需结合部位编码。" },
    { id: "m5", type: "手术编码", source: "冠脉支架植入术", system: "手术麻醉系统", target: "36.0600", name: "冠状动脉药物洗脱支架置入", confidence: 0.89, status: "待确认", evidence: "手术记录含“PCI、DES”，推荐 36.06。" },
    { id: "m6", type: "手术编码", source: "胸腔镜肺叶切除术", system: "手术麻醉系统", target: "32.4100", name: "胸腔镜下肺叶切除术", confidence: 0.93, status: "已确认", evidence: "手术名称与 ICD-9-CM-3 匹配。" },
    { id: "m7", type: "检验项目", source: "白细胞计数", system: "LIS 项目字典", target: "LOINC 26464-8", name: "Leukocytes [#/volume] in Blood", confidence: 0.97, status: "已确认", evidence: "项目名称、单位、标本类型匹配。" },
    { id: "m8", type: "检验项目", source: "Hb", system: "LIS 项目字典", target: "LOINC 718-7", name: "Hemoglobin [Mass/volume] in Blood", confidence: 0.95, status: "待确认", evidence: "缩写，结合单位 g/L 推荐。" },
    { id: "m9", type: "药品", source: "立普妥", system: "药品系统", target: "国药准字 H20051408", name: "阿托伐他汀钙片", confidence: 0.92, status: "待确认", evidence: "商品名映射到通用名，需确认规格。" },
  ],
  sensitiveFields: [
    { field: "姓名", asset: "患者主索引", level: "L4", method: "保留姓氏", count: "486,920", status: "已启用" },
    { field: "身份证号", asset: "患者主索引", level: "L4", method: "SHA-256 哈希", count: "472,816", status: "已启用" },
    { field: "手机号", asset: "患者主索引", level: "L4", method: "中间四位掩码", count: "441,208", status: "已启用" },
    { field: "家庭住址", asset: "患者主索引", level: "L4", method: "泛化到区县", count: "419,604", status: "已启用" },
    { field: "病历号", asset: "病程记录", level: "L3", method: "一致性假名", count: "1,842,610", status: "已启用" },
    { field: "基因突变", asset: "病理报告", level: "L4", method: "访问审批", count: "18,420", status: "审批中" },
    { field: "病理图像", asset: "病理报告", level: "L4", method: "像素级脱敏", count: "62,480", status: "未启用" },
    { field: "手术记录", asset: "手术麻醉", level: "L3", method: "按角色授权", count: "88,216", status: "已启用" },
  ],
  datasets: [
    { id: "d1", name: "肺癌围手术期治疗数据集", version: "v1.0.0", cases: 986, vars: 1842, quality: 91.2, status: "已发布", updated: "2026-12-01", coverage: "2019-01 至 2026-10", sources: 6 },
    { id: "d2", name: "脑卒中溶栓队列", version: "v0.9.2", cases: 1204, vars: 642, quality: 88.7, status: "内测", updated: "2026-11-26", coverage: "2020-06 至 2026-09", sources: 4 },
    { id: "d3", name: "2型糖尿病随访数据集", version: "v1.2.0", cases: 3842, vars: 516, quality: 90.4, status: "已发布", updated: "2026-11-18", coverage: "2018-01 至 2026-08", sources: 5 },
    { id: "d4", name: "医保 DRG 病种成本数据集", version: "v0.8.0", cases: 8216, vars: 328, quality: 85.1, status: "草稿", updated: "2026-11-10", coverage: "2022-01 至 2026-10", sources: 3 },
  ],
  cohort: {
    stages: [
      { label: "筛查人群", value: 12486, width: 100 },
      { label: "病理确诊", value: 3842, width: 78 },
      { label: "接受治疗", value: 2916, width: 60 },
      { label: "完成随访", value: 1204, width: 42 },
      { label: "分析就绪", value: 986, width: 32 },
    ],
    variables: [
      { name: "病理类型", source: "病理报告", method: "LLM 抽取", completeness: 96, confidence: 0.94 },
      { name: "TNM 分期", source: "病理报告", method: "LLM 抽取", completeness: 88, confidence: 0.91 },
      { name: "EGFR 突变", source: "基因报告", method: "规则解析", completeness: 82, confidence: 0.97 },
      { name: "ALK 融合", source: "基因报告", method: "规则解析", completeness: 76, confidence: 0.96 },
      { name: "手术方式", source: "手术麻醉", method: "结构化字段", completeness: 98, confidence: 1.0 },
      { name: "辅助治疗", source: "医嘱用药", method: "规则归一", completeness: 91, confidence: 0.95 },
      { name: "无进展生存期", source: "随访 + 影像", method: "派生计算", completeness: 73, confidence: 0.88 },
      { name: "总生存期", source: "随访 + 病案", method: "派生计算", completeness: 69, confidence: 0.86 },
    ],
  },
};

const state = {
  route: "overview",
  hospitalId: "demo1",
  sourceTab: "全部",
  catalogSearch: "",
  catalogDomain: "全部",
  catalogSensitivity: "全部",
  qualityTab: "全部",
  standardTab: "诊断编码",
  selectedAssetId: null,
  assetTab: "fields",
  selectedRuleId: null,
  selectedMappingId: "m2",
  mask: { name: true, id: true, phone: true, address: true, date: false, mrn: true },
  datasetStep: 2,
  datasetPublished: false,
  cohortRunning: false,
  cohortDone: false,
  modal: null,
  drawer: null,
  menuOpen: false,
  commandQuery: "",
  wizardStep: 1,
  wizardType: "database",
  connectionTested: false,
  toastTimer: null,
};

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function fmt(value) {
  return Number(value).toLocaleString("zh-CN");
}

function pct(value) {
  return `${Number(value).toFixed(1)}%`;
}

function badge(text, variant = "quiet") {
  return `<span class="badge badge-${variant}">${esc(text)}</span>`;
}

function statusBadge(status) {
  const map = {
    正常: "green",
    已发布: "green",
    已确认: "green",
    已启用: "green",
    通过: "green",
    延迟: "amber",
    审批中: "amber",
    内测: "blue",
    草稿: "quiet",
    异常: "red",
    未通过: "red",
    未启用: "quiet",
    待确认: "amber",
  };
  return badge(status, map[status] || "quiet");
}

function sensitivityBadge(level) {
  const map = { L1: "quiet", L2: "blue", L3: "amber", L4: "red" };
  return badge(level, map[level] || "quiet");
}

function progressBar(value, warn = false) {
  return `<div class="progress"><div class="progress-track${warn ? " is-warn" : ""}"><span style="width:${Math.min(100, Number(value))}%"></span></div><span class="progress-value">${Number(value).toFixed(1)}%</span></div>`;
}

function lineChart(values, labels, label) {
  const width = 560;
  const height = 176;
  const padX = 28;
  const padTop = 18;
  const padBottom = 26;
  const min = Math.min(...values) - 2;
  const max = Math.max(...values) + 2;
  const points = values.map((value, index) => {
    const x = padX + (index * (width - padX * 2)) / (values.length - 1);
    const y = height - padBottom - ((value - min) / (max - min)) * (height - padTop - padBottom);
    return [x, y];
  });
  const line = points.map((point, index) => `${index ? "L" : "M"}${point[0].toFixed(1)} ${point[1].toFixed(1)}`).join(" ");
  const area = `${line} L${points.at(-1)[0].toFixed(1)} ${height - padBottom} L${points[0][0].toFixed(1)} ${height - padBottom} Z`;
  const grid = [0, 1, 2, 3].map((index) => {
    const y = padTop + (index * (height - padTop - padBottom)) / 3;
    return `<line x1="${padX}" y1="${y}" x2="${width - padX}" y2="${y}" stroke="var(--line)" stroke-width="1"/>`;
  }).join("");
  const xLabels = labels.map((text, index) => {
    const x = padX + (index * (width - padX * 2)) / (labels.length - 1);
    return `<text x="${x}" y="${height - 6}" text-anchor="middle" fill="var(--ink-4)" font-size="9" font-family="var(--font-sans)">${esc(text)}</text>`;
  }).join("");
  return `<svg class="sparkline" viewBox="0 0 ${width} ${height}" role="img" aria-label="${esc(label)}">
    ${grid}
    <path d="${area}" fill="var(--brand-soft)"/>
    <path d="${line}" fill="none" stroke="var(--brand)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
    <circle cx="${points.at(-1)[0].toFixed(1)}" cy="${points.at(-1)[1].toFixed(1)}" r="4" fill="var(--surface)" stroke="var(--brand)" stroke-width="2"/>
    ${xLabels}
  </svg>`;
}

function ring(score) {
  const radius = 44;
  const circumference = 2 * Math.PI * radius;
  const offset = circumference - (score / 100) * circumference;
  return `<svg class="ring-svg" viewBox="0 0 112 112" role="img" aria-label="质量得分 ${score}">
    <circle cx="56" cy="56" r="${radius}" fill="none" stroke="var(--paper-deep)" stroke-width="9"/>
    <circle cx="56" cy="56" r="${radius}" fill="none" stroke="var(--brand)" stroke-width="9" stroke-linecap="round" stroke-dasharray="${circumference}" stroke-dashoffset="${offset}" transform="rotate(-90 56 56)"/>
    <text x="56" y="54" text-anchor="middle" fill="var(--ink)" font-size="24" font-weight="700" font-family="var(--font-sans)">${score}</text>
    <text x="56" y="70" text-anchor="middle" fill="var(--ink-3)" font-size="9" font-family="var(--font-sans)">综合得分</text>
  </svg>`;
}

function pageHead(title, sub, actions = "") {
  return `<div class="page-head"><div><h1 class="page-title">${esc(title)}</h1><p class="page-sub">${sub}</p></div><div class="page-actions">${actions}</div></div>`;
}

function renderOverview() {
  const stages = [
    { label: "接入系统", value: "18", unit: "个", width: 100, route: "sources", status: "已完成" },
    { label: "数据资产", value: "1,284", unit: "张表", width: 100, route: "catalog", status: "已盘点" },
    { label: "标准映射", value: "86", unit: "%", width: 86, route: "standards", status: "待确认 128" },
    { label: "质量得分", value: "86.4", unit: "分", width: 86, route: "quality", status: "问题 37" },
    { label: "合规分级", value: "94", unit: "%", width: 94, route: "compliance", status: "待处理 12" },
    { label: "可服务数据集", value: "37", unit: "个", width: 74, route: "datasets", status: "覆盖 9 专病" },
  ];
  const pending = DATA.rules.filter((rule) => rule.status === "未通过").slice(0, 5);
  const topIssues = [
    { name: "患者主索引重复", asset: "his.patient_master", owner: "张工", due: "今天", level: "高" },
    { name: "主要诊断编码缺失", asset: "hdr.diagnosis", owner: "刘老师", due: "明天", level: "高" },
    { name: "药品名称未归一", asset: "drug.order", owner: "罗老师", due: "12-06", level: "高" },
    { name: "检验单位不一致", asset: "lis.lab_result", owner: "周工", due: "12-07", level: "中" },
    { name: "病理 TNM 分期缺失", asset: "path.report", owner: "孙老师", due: "12-08", level: "高" },
  ];

  return `
    ${pageHead(
      "治理驾驶舱",
      "从 18 个业务系统到 37 个可服务数据资产 · 数据截止 2026-12-04 08:30",
      `<button class="btn btn-secondary" data-action="generate-governance-report">${icon("file", 15)}生成治理周报</button>
       <button class="btn btn-primary" data-action="open-new-task">${icon("plus", 15)}新建治理任务</button>`
    )}

    <div class="pipeline" aria-label="治理流水线">
      ${stages.map((stage, index) => `
        <button class="pipe-stage ${index === 3 ? "is-current" : ""}" data-route="${stage.route}" aria-label="${stage.label} ${stage.value}${stage.unit}">
          <div class="pipe-label">${stage.label}</div>
          <div class="pipe-value">${stage.value}<small>${stage.unit}</small></div>
          <div class="pipe-bar"><span style="width:${stage.width}%"></span></div>
          <div class="stat-foot">${esc(stage.status)}</div>
        </button>
      `).join("")}
    </div>

    <div class="stat-grid" style="margin-top:14px">
      <div class="stat">
        <div class="stat-label">数据资产</div>
        <div class="stat-value">1,284<small>张表</small></div>
        <div class="stat-foot"><span class="delta-up">+36</span><span>本月新增</span></div>
      </div>
      <div class="stat">
        <div class="stat-label">质量得分</div>
        <div class="stat-value">86.4<small>分</small></div>
        <div class="stat-foot"><span class="delta-up">+3.2</span><span>较上月</span></div>
      </div>
      <div class="stat">
        <div class="stat-label">待治理问题</div>
        <div class="stat-value">37<small>项</small></div>
        <div class="stat-foot"><span style="color:var(--red)">高 6</span><span>·</span><span>中 18</span><span>·</span><span>低 13</span></div>
      </div>
      <div class="stat">
        <div class="stat-label">已服务数据集</div>
        <div class="stat-value">37<small>个</small></div>
        <div class="stat-foot"><span>覆盖 9 个专病</span><span>·</span><span>本月调用 1,842 次</span></div>
      </div>
    </div>

    <div class="grid-2" style="margin-top:14px">
      <div class="stack">
        <section class="card">
          <div class="card-head">
            <h2 class="card-title">治理待办</h2>
            <button class="btn btn-ghost btn-sm" data-route="quality">查看全部 ${icon("arrow", 13)}</button>
          </div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>问题</th><th>对象</th><th>责任人</th><th>截止</th><th>等级</th><th></th></tr></thead>
              <tbody>
                ${topIssues.map((issue, index) => {
                  const rule = pending[index];
                  return `<tr class="row-click" data-action="open-rule" data-id="${rule ? rule.id : ""}">
                    <td><span class="cell-strong">${esc(issue.name)}</span></td>
                    <td><span class="cell-sub">${esc(issue.asset)}</span></td>
                    <td>${esc(issue.owner)}</td>
                    <td>${esc(issue.due)}</td>
                    <td>${badge(issue.level, issue.level === "高" ? "red" : "amber")}</td>
                    <td style="text-align:right;color:var(--ink-3)">${icon("chevron", 14)}</td>
                  </tr>`;
                }).join("")}
              </tbody>
            </table>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <h2 class="card-title">资产域分布</h2>
            <span class="card-meta">1,284 张表</span>
          </div>
          <div class="card-body">
            <div class="bar-list">
              ${DATA.domainDist.map((item) => `
                <div class="bar-row">
                  <span class="bar-name">${esc(item.name)}</span>
                  <div class="bar-track"><div class="bar-fill" style="width:${item.value * 2.1}%"></div></div>
                  <span class="bar-value">${item.value}% · ${item.count}</span>
                </div>
              `).join("")}
            </div>
          </div>
        </section>
      </div>

      <div class="stack">
        <section class="card">
          <div class="card-head">
            <h2 class="card-title">质量趋势</h2>
            <span class="card-meta">近 12 周</span>
          </div>
          <div class="card-body">
            ${lineChart(DATA.qualityTrend, ["9/15", "10/06", "10/27", "11/17", "12/01", "12/04"], "近 12 周质量得分趋势")}
            <div class="inline-note" style="margin-top:8px">${icon("spark", 14)}质量提升主要来自患者主索引去重和检验单位归一；病理 TNM 抽取仍是最大短板。</div>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <h2 class="card-title">数据源健康</h2>
            <button class="btn btn-ghost btn-sm" data-route="sources">全部 ${icon("arrow", 13)}</button>
          </div>
          <div class="card-body">
            <div class="source-health">
              ${DATA.sources.slice(0, 5).map((source) => `
                <div class="source-health-row">
                  <span class="name">${esc(source.name)}</span>
                  <span class="meta">${esc(source.last)}</span>
                  <span class="state">${source.status === "正常" ? badge("正常", "green") : source.status === "延迟" ? badge("延迟", "amber") : badge("异常", "red")}</span>
                </div>
              `).join("")}
            </div>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <h2 class="card-title">最近发布</h2>
            <button class="btn btn-ghost btn-sm" data-route="datasets">数据集 ${icon("arrow", 13)}</button>
          </div>
          <div class="card-body">
            <div class="issue-list">
              ${DATA.datasets.slice(0, 3).map((dataset) => `
                <div class="issue-item">
                  <div class="issue-main">
                    <div class="issue-title">${esc(dataset.name)}</div>
                    <div class="issue-sub">${esc(dataset.version)} · ${fmt(dataset.cases)} 例 · ${fmt(dataset.vars)} 变量</div>
                  </div>
                  ${statusBadge(dataset.status)}
                </div>
              `).join("")}
            </div>
          </div>
        </section>
      </div>
    </div>
  `;
}

function renderSources() {
  const tabs = ["全部", "数据库", "接口", "文件", "影像"];
  const filtered = DATA.sources.filter((source) => state.sourceTab === "全部" || source.type === state.sourceTab);
  const normal = DATA.sources.filter((source) => source.status === "正常").length;
  return `
    ${pageHead(
      "数据接入",
      "统一管理数据库、接口、文件和影像归档；演示环境不发起真实连接。",
      `<button class="btn btn-secondary" data-action="toast" data-message="采集日志已导出（演示）">${icon("download", 15)}导出采集日志</button>
       <button class="btn btn-primary" data-action="open-source-wizard">${icon("plus", 15)}新增数据源</button>`
    )}

    <div class="stat-grid">
      <div class="stat"><div class="stat-label">数据源</div><div class="stat-value">${DATA.sources.length}<small>个</small></div><div class="stat-foot"><span class="delta-up">${normal}</span><span>个正常</span></div></div>
      <div class="stat"><div class="stat-label">采集任务</div><div class="stat-value">42<small>个</small></div><div class="stat-foot"><span>运行中 38</span><span>·</span><span>暂停 4</span></div></div>
      <div class="stat"><div class="stat-label">今日同步</div><div class="stat-value">1.2<small>GB</small></div><div class="stat-foot"><span>较昨日</span><span class="delta-up">+8.4%</span></div></div>
      <div class="stat"><div class="stat-label">元数据覆盖率</div><div class="stat-value">96.8<small>%</small></div><div class="stat-foot"><span>缺失 41 个字段</span></div></div>
    </div>

    <section class="card" style="margin-top:14px">
      <div class="tabs" role="tablist" aria-label="数据源类型">
        ${tabs.map((tab) => `<button class="tab ${state.sourceTab === tab ? "is-active" : ""}" role="tab" aria-selected="${state.sourceTab === tab}" data-action="source-tab" data-value="${tab}">${tab}</button>`).join("")}
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>数据源</th><th>类型</th><th>业务域</th><th>采集方式</th><th>最近同步</th><th>资产</th><th>质量</th><th>状态</th><th>负责人</th></tr></thead>
          <tbody>
            ${filtered.map((source) => `
              <tr class="row-click" data-action="open-source" data-id="${source.id}">
                <td><span class="cell-strong">${esc(source.name)}</span><div class="cell-sub">${esc(source.code)}</div></td>
                <td>${esc(source.type)}</td>
                <td>${esc(source.domain)}</td>
                <td>${esc(source.mode)}</td>
                <td>${esc(source.last)}</td>
                <td class="num-cell">${fmt(source.tables)} 表</td>
                <td>${progressBar(source.quality, source.quality < 85)}</td>
                <td>${statusBadge(source.status)}</td>
                <td>${esc(source.owner)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </section>

    <div class="inline-note" style="margin-top:12px">${icon("info", 14)}原型中的接入向导只做交互演示：支持只读数据库、医院接口、文件目录、影像归档四种方式，纯软件部署，不依赖专用硬件。真实项目需先完成医院授权、安全评估和最小必要论证。</div>
  `;
}

function filteredAssets() {
  const query = state.catalogSearch.trim().toLowerCase();
  return DATA.assets.filter((asset) => {
    const matchesQuery = !query || `${asset.name} ${asset.code} ${asset.domain} ${asset.owner}`.toLowerCase().includes(query);
    const matchesDomain = state.catalogDomain === "全部" || asset.domain === state.catalogDomain;
    const matchesSensitivity = state.catalogSensitivity === "全部" || asset.sensitivity === state.catalogSensitivity;
    return matchesQuery && matchesDomain && matchesSensitivity;
  });
}

function catalogRows() {
  const assets = filteredAssets();
  if (!assets.length) {
    return `<tr><td colspan="8"><div class="empty-state">没有匹配的资产。试试清空筛选条件，或换一个关键词。</div></td></tr>`;
  }
  return assets.map((asset) => `
    <tr class="row-click" data-action="open-asset" data-id="${asset.id}">
      <td><span class="cell-strong">${esc(asset.name)}</span><div class="cell-sub">${esc(asset.code)}</div></td>
      <td>${esc(asset.domain)}</td>
      <td>${badge(asset.type, asset.type === "非结构化" ? "amber" : asset.type === "主数据" ? "brand" : "quiet")}</td>
      <td class="num-cell">${fmt(asset.fields)}</td>
      <td>${sensitivityBadge(asset.sensitivity)}</td>
      <td>${progressBar(asset.quality, asset.quality < 85)}</td>
      <td>${esc(asset.owner)}</td>
      <td>${esc(asset.updated.slice(5, 16))}</td>
    </tr>
  `).join("");
}

function renderCatalog() {
  const assets = filteredAssets();
  return `
    ${pageHead(
      "资产目录",
      "用业务语言管理每一张表、每一个字段：谁负责、什么级别、质量如何、可以给谁用。",
      `<button class="btn btn-secondary" data-action="toast" data-message="资产清单已导出（演示）">${icon("download", 15)}导出资产清单</button>
       <button class="btn btn-primary" data-action="open-source-wizard">${icon("plus", 15)}新增资产</button>`
    )}

    <section class="card">
      <div class="filter-row">
        <input class="input input-search" type="search" placeholder="搜索资产名称、技术名、责任人" value="${esc(state.catalogSearch)}" data-input="catalog-search" aria-label="搜索资产">
        <select class="select" data-change="catalog-domain" aria-label="按业务域筛选">
          ${["全部", "临床", "检验", "影像", "病案", "医保", "运营", "科研"].map((domain) => `<option ${state.catalogDomain === domain ? "selected" : ""}>${domain}</option>`).join("")}
        </select>
        <select class="select" data-change="catalog-sensitivity" aria-label="按敏感级别筛选">
          ${["全部", "L1", "L2", "L3", "L4"].map((level) => `<option ${state.catalogSensitivity === level ? "selected" : ""}>${level}</option>`).join("")}
        </select>
        <span class="card-meta" id="catalogCount">共 1,284 个资产 · 当前展示 ${assets.length} 个</span>
        <button class="btn btn-ghost btn-sm" data-action="reset-catalog">${icon("refresh", 13)}重置</button>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>业务名称 / 技术名</th><th>业务域</th><th>类型</th><th>字段数</th><th>敏感级别</th><th>质量分</th><th>责任人</th><th>更新时间</th></tr></thead>
          <tbody id="catalogRows">${catalogRows()}</tbody>
        </table>
      </div>
    </section>

    <div class="grid-2-even" style="margin-top:14px">
      <section class="card">
        <div class="card-head"><h2 class="card-title">目录健康度</h2><span class="card-meta">治理运营指标</span></div>
        <div class="card-body">
          <div class="bar-list">
            <div class="bar-row"><span class="bar-name">有责任人</span><div class="bar-track"><div class="bar-fill" style="width:92%"></div></div><span class="bar-value">92%</span></div>
            <div class="bar-row"><span class="bar-name">有分类分级</span><div class="bar-track"><div class="bar-fill" style="width:94%"></div></div><span class="bar-value">94%</span></div>
            <div class="bar-row"><span class="bar-name">有质量评分</span><div class="bar-track"><div class="bar-fill" style="width:86%"></div></div><span class="bar-value">86%</span></div>
            <div class="bar-row"><span class="bar-name">有数据字典</span><div class="bar-track"><div class="bar-fill" style="width:71%"></div></div><span class="bar-value">71%</span></div>
          </div>
        </div>
      </section>
      <section class="card">
        <div class="card-head"><h2 class="card-title">待补充元数据</h2><button class="btn btn-ghost btn-sm" data-route="quality">去治理 ${icon("arrow", 13)}</button></div>
        <div class="card-body">
          <div class="issue-list">
            <div class="issue-item"><div class="issue-main"><div class="issue-title">41 个字段缺少业务含义</div><div class="issue-sub">主要集中在 PACS 和心电系统</div></div>${badge("高", "red")}</div>
            <div class="issue-item"><div class="issue-main"><div class="issue-title">18 张表缺少责任人</div><div class="issue-sub">随访系统、体检系统</div></div>${badge("中", "amber")}</div>
            <div class="issue-item"><div class="issue-main"><div class="issue-title">6 个字段敏感级别待确认</div><div class="issue-sub">基因、病理图像相关</div></div>${badge("高", "red")}</div>
          </div>
        </div>
      </section>
    </div>
  `;
}

function renderQuality() {
  const tabs = ["全部", "高风险", "未通过"];
  const rules = DATA.rules.filter((rule) => {
    if (state.qualityTab === "高风险") return rule.severity === "高";
    if (state.qualityTab === "未通过") return rule.status === "未通过";
    return true;
  });
  const dims = [
    ["完整性", 91.2],
    ["准确性", 84.6],
    ["一致性", 88.1],
    ["及时性", 93.4],
    ["唯一性", 79.2],
    ["有效性", 86.8],
  ];
  return `
    ${pageHead(
      "质量管理",
      "用规则发现、用任务整改、用复核关闭。质量分不是装饰，是数据集发布的门禁。",
      `<button class="btn btn-secondary" data-action="toast" data-message="已打开规则库（演示）">${icon("sliders", 15)}规则库</button>
       <button class="btn btn-primary" data-action="generate-quality-report">${icon("file", 15)}生成质量报告</button>`
    )}

    <div class="grid-2">
      <section class="card">
        <div class="card-head"><h2 class="card-title">综合质量得分</h2><span class="card-meta">2026-12-04 · 1,284 个资产</span></div>
        <div class="card-body">
          <div class="score-ring">
            ${ring(86.4)}
            <div class="dimension-list">
              ${dims.map(([label, value]) => `
                <div class="dimension-row">
                  <span>${label}</span>
                  <div class="progress-track ${value < 80 ? "is-danger" : value < 87 ? "is-warn" : ""}"><span style="width:${value}%"></span></div>
                  <span>${value.toFixed(1)}</span>
                </div>
              `).join("")}
            </div>
          </div>
          <div class="inline-note" style="margin-top:14px">${icon("alertCircle", 14)}<span>唯一性是最弱项：患者主索引重复 1,284 条，直接影响专病队列的患者去重和随访归因。</span></div>
        </div>
      </section>
      <section class="card">
        <div class="card-head"><h2 class="card-title">治理闭环</h2><span class="card-meta">本周</span></div>
        <div class="card-body">
          <div class="bar-list">
            <div class="bar-row"><span class="bar-name">新发现问题</span><div class="bar-track"><div class="bar-fill" style="width:100%;background:var(--red)"></div></div><span class="bar-value">58</span></div>
            <div class="bar-row"><span class="bar-name">已分派</span><div class="bar-track"><div class="bar-fill" style="width:84%"></div></div><span class="bar-value">49</span></div>
            <div class="bar-row"><span class="bar-name">已整改</span><div class="bar-track"><div class="bar-fill" style="width:62%"></div></div><span class="bar-value">36</span></div>
            <div class="bar-row"><span class="bar-name">已复核</span><div class="bar-track"><div class="bar-fill" style="width:48%"></div></div><span class="bar-value">28</span></div>
            <div class="bar-row"><span class="bar-name">已关闭</span><div class="bar-track"><div class="bar-fill" style="width:43%"></div></div><span class="bar-value">25</span></div>
          </div>
          <div class="stat-grid" style="grid-template-columns:repeat(2,minmax(0,1fr));margin-top:14px">
            <div class="stat" style="padding:11px 12px"><div class="stat-label">平均整改时长</div><div class="stat-value" style="font-size:20px">3.8<small>天</small></div></div>
            <div class="stat" style="padding:11px 12px"><div class="stat-label">按期关闭率</div><div class="stat-value" style="font-size:20px">81<small>%</small></div></div>
          </div>
        </div>
      </section>
    </div>

    <section class="card" style="margin-top:14px">
      <div class="tabs" role="tablist" aria-label="质量规则筛选">
        ${tabs.map((tab) => `<button class="tab ${state.qualityTab === tab ? "is-active" : ""}" role="tab" aria-selected="${state.qualityTab === tab}" data-action="quality-tab" data-value="${tab}">${tab}</button>`).join("")}
        <span class="card-meta" style="margin-left:auto;align-self:center">共 ${rules.length} 条规则</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>规则</th><th>对象</th><th>维度</th><th>通过率</th><th>问题数</th><th>趋势</th><th>等级</th><th>状态</th><th>责任人</th></tr></thead>
          <tbody>
            ${rules.map((rule) => `
              <tr class="row-click" data-action="open-rule" data-id="${rule.id}">
                <td><span class="cell-strong">${esc(rule.name)}</span></td>
                <td><span class="cell-sub">${esc(rule.object)}</span></td>
                <td>${esc(rule.dimension)}</td>
                <td>${progressBar(rule.pass, rule.pass < 85)}</td>
                <td class="num-cell">${fmt(rule.issues)}</td>
                <td><span class="${rule.trend.startsWith("+") ? "delta-up" : "delta-down"}">${esc(rule.trend)}</span></td>
                <td>${badge(rule.severity, rule.severity === "高" ? "red" : rule.severity === "中" ? "amber" : "quiet")}</td>
                <td>${statusBadge(rule.status)}</td>
                <td>${esc(rule.owner)}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </section>
  `;
}

function renderStandards() {
  const tabs = ["诊断编码", "手术编码", "检验项目", "药品"];
  const rows = DATA.mappings.filter((mapping) => mapping.type === state.standardTab);
  const selected = DATA.mappings.find((mapping) => mapping.id === state.selectedMappingId) || rows[0] || DATA.mappings[0];
  return `
    ${pageHead(
      "标准映射",
      "把院内“方言”翻译成国家标准：ICD-10、ICD-9-CM-3、LOINC、医保编码。AI 只给建议，人来确认。",
      `<button class="btn btn-secondary" data-action="toast" data-message="标准集导入向导已打开（演示）">${icon("upload", 15)}导入标准集</button>
       <button class="btn btn-primary" data-action="toast" data-message="已启动 AI 批量映射（演示）">${icon("spark", 15)}AI 批量映射</button>`
    )}

    <div class="stat-grid">
      <div class="stat"><div class="stat-label">已映射</div><div class="stat-value">4,286<small>条</small></div><div class="stat-foot"><span>覆盖 6 类标准</span></div></div>
      <div class="stat"><div class="stat-label">待确认</div><div class="stat-value">128<small>条</small></div><div class="stat-foot"><span class="delta-down">较昨日 -12</span></div></div>
      <div class="stat"><div class="stat-label">AI 建议采纳率</div><div class="stat-value">91<small>%</small></div><div class="stat-foot"><span>近 30 天</span></div></div>
      <div class="stat"><div class="stat-label">标准版本</div><div class="stat-value" style="font-size:20px">2026.1</div><div class="stat-foot"><span>ICD-10 国临版 2.0</span></div></div>
    </div>

    <div class="grid-2" style="margin-top:14px">
      <section class="card">
        <div class="tabs" role="tablist" aria-label="标准类型">
          ${tabs.map((tab) => `<button class="tab ${state.standardTab === tab ? "is-active" : ""}" role="tab" aria-selected="${state.standardTab === tab}" data-action="standard-tab" data-value="${tab}">${tab}</button>`).join("")}
        </div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>源系统值</th><th>标准编码</th><th>标准名称</th><th>置信度</th><th>状态</th><th></th></tr></thead>
            <tbody>
              ${rows.map((mapping) => `
                <tr class="row-click ${selected && selected.id === mapping.id ? "is-selected" : ""}" data-action="select-mapping" data-id="${mapping.id}">
                  <td><span class="cell-strong">${esc(mapping.source)}</span><div class="cell-sub">${esc(mapping.system)}</div></td>
                  <td><span class="cell-strong">${esc(mapping.target)}</span></td>
                  <td>${esc(mapping.name)}</td>
                  <td><span class="confidence">${(mapping.confidence * 100).toFixed(0)}%<span class="confidence-bar"><span style="width:${mapping.confidence * 100}%"></span></span></span></td>
                  <td>${statusBadge(mapping.status)}</td>
                  <td style="text-align:right">${mapping.status === "待确认" ? `<button class="btn btn-primary btn-sm" data-action="confirm-mapping" data-id="${mapping.id}">确认</button>` : `<span style="color:var(--ink-4)">${icon("checkSmall", 14)}</span>`}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </section>

      <section class="card">
        <div class="card-head"><h2 class="card-title">映射详情</h2><span class="card-meta">AI 建议 + 人工确认</span></div>
        <div class="card-body">
          ${selected ? `
            <div class="kv-grid">
              <div class="kv"><span>源值</span><span>${esc(selected.source)}</span></div>
              <div class="kv"><span>来源系统</span><span>${esc(selected.system)}</span></div>
              <div class="kv"><span>标准编码</span><span>${esc(selected.target)}</span></div>
              <div class="kv"><span>置信度</span><span>${(selected.confidence * 100).toFixed(0)}%</span></div>
            </div>
            <div class="sample-note" style="margin-top:12px"><strong>推荐依据</strong><br>${esc(selected.evidence)}</div>
            <div class="inline-note" style="margin-top:12px">${icon("info", 14)}确认后会写入映射表，并进入版本记录。后续同源值自动复用该映射，不再重复询问。</div>
            <div style="display:flex;gap:8px;margin-top:14px">
              <button class="btn btn-primary" data-action="confirm-mapping" data-id="${selected.id}" ${selected.status === "已确认" ? "disabled" : ""}>${selected.status === "已确认" ? "已确认" : "确认映射"}</button>
              <button class="btn btn-secondary" data-action="toast" data-message="已标记为“需人工复核”（演示）">标记复核</button>
            </div>
          ` : `<div class="empty-state">选择左侧一条映射查看详情。</div>`}
        </div>
      </section>
    </div>

    <div class="grid-2-even" style="margin-top:14px">
      <section class="card">
        <div class="card-head"><h2 class="card-title">标准覆盖率</h2><span class="card-meta">按字段数</span></div>
        <div class="card-body">
          <div class="bar-list">
            <div class="bar-row"><span class="bar-name">诊断编码</span><div class="bar-track"><div class="bar-fill" style="width:92%"></div></div><span class="bar-value">92%</span></div>
            <div class="bar-row"><span class="bar-name">手术编码</span><div class="bar-track"><div class="bar-fill" style="width:84%"></div></div><span class="bar-value">84%</span></div>
            <div class="bar-row"><span class="bar-name">检验项目</span><div class="bar-track"><div class="bar-fill" style="width:78%"></div></div><span class="bar-value">78%</span></div>
            <div class="bar-row"><span class="bar-name">药品</span><div class="bar-track"><div class="bar-fill" style="width:71%"></div></div><span class="bar-value">71%</span></div>
          </div>
        </div>
      </section>
      <section class="card">
        <div class="card-head"><h2 class="card-title">最近映射变更</h2><span class="card-meta">可追溯</span></div>
        <div class="table-wrap">
          <table>
            <thead><tr><th>时间</th><th>源值</th><th>变更</th><th>操作人</th></tr></thead>
            <tbody>
              <tr><td>12-04 07:12</td><td>T2DM</td><td>新增候选 E11.900</td><td>王晓宁</td></tr>
              <tr><td>12-03 16:40</td><td>肺腺癌</td><td>确认 C34.900</td><td>刘老师</td></tr>
              <tr><td>12-03 14:08</td><td>Hb</td><td>确认 LOINC 718-7</td><td>周工</td></tr>
            </tbody>
          </table>
        </div>
      </section>
    </div>
  `;
}

function maskedValue(field, value) {
  if (!state.mask[field]) return value;
  const map = {
    name: "张*",
    id: "1101**********4821",
    phone: "138****6621",
    address: "北京市海淀区",
    date: "2026-11-18",
    mrn: "MRN-7F2A91",
  };
  return map[field] || value;
}

function switchButton(field, label, desc) {
  const on = state.mask[field];
  return `<button class="switch-row" role="switch" aria-checked="${on}" data-action="toggle-mask" data-field="${field}">
    <span class="switch-copy"><span class="switch-title">${label}</span><span class="switch-desc">${desc}</span></span>
    <span class="switch ${on ? "is-on" : ""}" aria-hidden="true"><span></span></span>
  </button>`;
}

function renderCompliance() {
  const levels = [
    ["L1 公开", 12, "154"],
    ["L2 内部", 34, "437"],
    ["L3 敏感", 42, "539"],
    ["L4 高敏", 12, "154"],
  ];
  return `
    ${pageHead(
      "隐私合规",
      "分类分级、敏感识别、脱敏、授权、审计。合规不是附录，是数据能不能被使用的前置条件。",
      `<button class="btn btn-secondary" data-action="toast" data-message="合规报告已生成（演示）">${icon("download", 15)}导出合规报告</button>
       <button class="btn btn-primary" data-action="toast" data-message="脱敏策略编辑器已打开（演示）">${icon("plus", 15)}新建脱敏策略</button>`
    )}

    <div class="stat-grid">
      <div class="stat"><div class="stat-label">已分级资产</div><div class="stat-value">94<small>%</small></div><div class="stat-foot"><span>1,207 / 1,284</span></div></div>
      <div class="stat"><div class="stat-label">敏感字段</div><div class="stat-value">2,416<small>个</small></div><div class="stat-foot"><span>L4 高敏 286 个</span></div></div>
      <div class="stat"><div class="stat-label">已启用脱敏</div><div class="stat-value">92<small>%</small></div><div class="stat-foot"><span>待处理 12 项</span></div></div>
      <div class="stat"><div class="stat-label">本月访问审计</div><div class="stat-value">18,420<small>次</small></div><div class="stat-foot"><span class="delta-up">0 异常</span></div></div>
    </div>

    <div class="grid-2" style="margin-top:14px">
      <div class="stack">
        <section class="card">
          <div class="card-head"><h2 class="card-title">分类分级分布</h2><span class="card-meta">按资产数</span></div>
          <div class="card-body">
            <div class="bar-list">
              ${levels.map(([label, value, count]) => `
                <div class="bar-row">
                  <span class="bar-name">${label}</span>
                  <div class="bar-track"><div class="bar-fill" style="width:${value * 2.1}%;background:${value > 40 ? "var(--amber)" : value > 30 ? "var(--brand-mid)" : "var(--brand)"}"></div></div>
                  <span class="bar-value">${value}% · ${count}</span>
                </div>
              `).join("")}
            </div>
            <div class="inline-note is-warn" style="margin-top:14px">${icon("warning", 14)}L4 高敏资产里，基因数据和病理图像尚未全部启用像素级脱敏，建议优先处理。</div>
          </div>
        </section>

        <section class="card">
          <div class="card-head"><h2 class="card-title">敏感字段识别</h2><button class="btn btn-ghost btn-sm" data-action="toast" data-message="已重新扫描敏感字段（演示）">${icon("refresh", 13)}重新扫描</button></div>
          <div class="table-wrap">
            <table>
              <thead><tr><th>字段</th><th>所属资产</th><th>级别</th><th>脱敏方式</th><th>数量</th><th>状态</th></tr></thead>
              <tbody>
                ${DATA.sensitiveFields.map((field) => `
                  <tr>
                    <td><span class="cell-strong">${esc(field.field)}</span></td>
                    <td>${esc(field.asset)}</td>
                    <td>${sensitivityBadge(field.level)}</td>
                    <td>${esc(field.method)}</td>
                    <td class="num-cell">${esc(field.count)}</td>
                    <td>${statusBadge(field.status)}</td>
                  </tr>
                `).join("")}
              </tbody>
            </table>
          </div>
        </section>
      </div>

      <div class="stack">
        <section class="card">
          <div class="card-head"><h2 class="card-title">脱敏策略</h2><span class="card-meta">策略组：科研导出</span></div>
          <div class="card-body">
            <div class="switch-list">
              ${switchButton("name", "姓名", "保留姓氏，名字掩码")}
              ${switchButton("id", "身份证号", "SHA-256 哈希，不可逆")}
              ${switchButton("phone", "手机号", "中间四位掩码")}
              ${switchButton("address", "家庭住址", "泛化到区县")}
              ${switchButton("date", "日期", "保留绝对日期，适用于回顾性研究")}
              ${switchButton("mrn", "病历号", "一致性假名，跨表可关联")}
            </div>
          </div>
        </section>

        <section class="card">
          <div class="card-head"><h2 class="card-title">脱敏预览</h2><span class="card-meta">演示记录</span></div>
          <div class="card-body">
            <div class="sample-note">姓名：<mark>${esc(maskedValue("name", "张某某"))}</mark>
身份证号：<mark>${esc(maskedValue("id", "110105198806124821"))}</mark>
手机号：<mark>${esc(maskedValue("phone", "13812346621"))}</mark>
住址：<mark>${esc(maskedValue("address", "北京市海淀区中关村大街 27 号"))}</mark>
病历号：<mark>${esc(maskedValue("mrn", "MRN-2026-004821"))}</mark>
入院日期：<mark>${esc(maskedValue("date", "2026-11-18"))}</mark></div>
            <div class="inline-note" style="margin-top:12px">${icon("lock", 14)}导出时会再次执行策略校验；未通过合规门禁的数据集不允许离开院内网络。</div>
          </div>
        </section>
      </div>
    </div>

    <section class="card" style="margin-top:14px">
      <div class="card-head"><h2 class="card-title">最近访问审计</h2><button class="btn btn-ghost btn-sm" data-action="toast" data-message="审计日志已导出（演示）">${icon("download", 13)}导出日志</button></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>时间</th><th>访问者</th><th>角色</th><th>访问对象</th><th>用途</th><th>结果</th></tr></thead>
          <tbody>
            <tr><td>2026-12-04 08:12</td><td>王晓宁</td><td>数据治理专员</td><td>his.patient_master</td><td>质量核查</td><td>${badge("允许", "green")}</td></tr>
            <tr><td>2026-12-04 07:58</td><td>李医生</td><td>呼吸内科</td><td>肺癌围手术期数据集 v1.0</td><td>课题分析</td><td>${badge("允许", "green")}</td></tr>
            <tr><td>2026-12-04 07:42</td><td>外部合作方 A</td><td>第三方</td><td>病理报告</td><td>模型训练</td><td>${badge("拒绝", "red")}</td></tr>
            <tr><td>2026-12-04 07:20</td><td>赵老师</td><td>医保办</td><td>billing.settlement</td><td>DRG 分析</td><td>${badge("允许", "green")}</td></tr>
          </tbody>
        </table>
      </div>
    </section>
  `;
}

function datasetStepContent() {
  if (state.datasetStep === 1) {
    return `
      <div class="card-head"><h2 class="card-title">1 · 选择资产</h2><span class="card-meta">已选 6 个资产</span></div>
      <div class="card-body">
        <div class="inline-note">${icon("info", 14)}数据集只使用已登记、有责任人、已分级、通过质量门禁的资产。未登记的表不能直接进入数据集。</div>
        <div class="table-wrap" style="margin-top:12px">
          <table>
            <thead><tr><th style="width:34px"></th><th>资产</th><th>域</th><th>敏感级别</th><th>质量分</th><th>最近更新</th></tr></thead>
            <tbody>
              ${DATA.assets.slice(0, 8).map((asset, index) => `
                <tr>
                  <td><input type="checkbox" ${index < 6 ? "checked" : ""} aria-label="选择 ${esc(asset.name)}"></td>
                  <td><span class="cell-strong">${esc(asset.name)}</span><div class="cell-sub">${esc(asset.code)}</div></td>
                  <td>${esc(asset.domain)}</td>
                  <td>${sensitivityBadge(asset.sensitivity)}</td>
                  <td>${progressBar(asset.quality, asset.quality < 85)}</td>
                  <td>${esc(asset.updated.slice(5, 16))}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      </div>
    `;
  }
  if (state.datasetStep === 2) {
    return `
      <div class="card-head"><h2 class="card-title">2 · 定义队列</h2><span class="card-meta">肺癌围手术期</span></div>
      <div class="card-body">
        <div class="funnel">
          ${DATA.cohort.stages.map((stage) => `
            <div class="funnel-row">
              <span class="funnel-label">${stage.label}</span>
              <div class="funnel-track"><span style="width:${stage.width}%"></span></div>
              <span class="funnel-value">${fmt(stage.value)}</span>
            </div>
          `).join("")}
        </div>
        <div class="filter-row" style="margin:14px -16px -16px;border-bottom:0;border-top:1px solid var(--line)">
          <span class="card-meta">纳排条件</span>
          ${badge("年龄 ≥ 18", "brand")}
          ${badge("病理确诊肺癌", "brand")}
          ${badge("2019-01 至 2026-10", "brand")}
          ${badge("至少 1 次手术", "brand")}
          ${badge("排除复发后二次手术", "quiet")}
          <button class="btn btn-ghost btn-sm" data-action="toast" data-message="纳排条件编辑器已打开（演示）">${icon("sliders", 13)}编辑条件</button>
        </div>
        <div class="kv-grid" style="margin-top:14px">
          <div class="kv"><span>时间窗</span><span>2019-01 至 2026-10</span></div>
          <div class="kv"><span>去重规则</span><span>患者主索引 + 首次手术</span></div>
          <div class="kv"><span>随访窗口</span><span>术后 3 / 6 / 12 / 24 个月</span></div>
          <div class="kv"><span>排除标准</span><span>复发后二次手术、外院治疗</span></div>
        </div>
      </div>
    `;
  }
  if (state.datasetStep === 3) {
    return `
      <div class="card-head"><h2 class="card-title">3 · 变量与标签</h2><span class="card-meta">1,842 个变量 · 8 个核心变量组</span></div>
      <div class="card-body">
        <div class="table-wrap">
          <table class="variable-table">
            <thead><tr><th>变量</th><th>来源</th><th>抽取方式</th><th>完整度</th><th>置信度</th><th>状态</th></tr></thead>
            <tbody>
              ${DATA.cohort.variables.map((variable) => `
                <tr>
                  <td><span class="cell-strong">${esc(variable.name)}</span></td>
                  <td>${esc(variable.source)}</td>
                  <td>${badge(variable.method, variable.method.includes("LLM") ? "brand" : "quiet")}</td>
                  <td>${progressBar(variable.completeness, variable.completeness < 80)}</td>
                  <td><span class="confidence">${(variable.confidence * 100).toFixed(0)}%<span class="confidence-bar"><span style="width:${variable.confidence * 100}%"></span></span></span></td>
                  <td>${variable.completeness >= 80 ? badge("可用", "green") : badge("待补全", "amber")}</td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
        <div class="inline-note" style="margin-top:12px">${icon("link", 14)}每个变量都能回到原文位置、抽取规则和置信度。低置信度变量进入人工复核队列，不直接进入数据集。</div>
      </div>
    `;
  }
  if (state.datasetStep === 4) {
    return `
      <div class="card-head"><h2 class="card-title">4 · 质量与合规门禁</h2><span class="card-meta">发布前必须通过</span></div>
      <div class="card-body">
        <div class="check-list">
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">数据集完整度 ≥ 85%</div><div class="check-desc">当前 91.2%，通过。缺失主要集中在 PFS/OS 随访终点。</div></div>${badge("通过", "green")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">患者主索引已去重</div><div class="check-desc">986 例患者均通过 EMPI 复核，重复率 0.0%。</div></div>${badge("通过", "green")}</div>
          <div class="check-item"><span class="check-icon is-warn">${icon("warning", 12)}</span><div class="check-main"><div class="check-title">病理 TNM 分期完整度 ≥ 90%</div><div class="check-desc">当前 88.9%，318 条缺失。建议先补全或标记为“未分期”。</div></div>${badge("警告", "amber")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">脱敏策略已执行</div><div class="check-desc">姓名、身份证、手机号、地址、病历号均已按“科研导出”策略处理。</div></div>${badge("通过", "green")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">数据使用授权已登记</div><div class="check-desc">课题“肺癌围手术期免疫治疗真实世界研究”已获伦理审批。</div></div>${badge("通过", "green")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">数据字典已生成</div><div class="check-desc">1,842 个变量均包含类型、值域、单位、来源和缺失率。</div></div>${badge("通过", "green")}</div>
        </div>
        <div class="inline-note is-warn" style="margin-top:12px">${icon("warning", 14)}有 1 项警告。可以带警告发布，但必须在数据说明书中标注“TNM 分期缺失 11.1%”，并限制用于分期相关结论。</div>
      </div>
    `;
  }
  return `
    <div class="card-head"><h2 class="card-title">5 · 发布版本</h2><span class="card-meta">${state.datasetPublished ? "已发布" : "待发布"}</span></div>
    <div class="card-body">
      <div class="form-grid">
        <div class="field"><label for="dataset-version">版本号</label><input class="input" id="dataset-version" value="v1.0.0"></div>
        <div class="field"><label for="dataset-name">数据集名称</label><input class="input" id="dataset-name" value="肺癌围手术期治疗数据集"></div>
        <div class="field is-full"><label for="dataset-desc">版本说明</label><input class="input" id="dataset-desc" value="新增 2026 年 1–10 月病例；补全 EGFR/ALK 基因检测结果；修复 42 条随访日期异常。"></div>
        <div class="field is-full"><label for="dataset-scope">使用范围</label><select class="select" id="dataset-scope"><option>院内科研（默认）</option><option>多中心联合研究（需审批）</option><option>AI 模型训练（需单独授权）</option></select></div>
      </div>
      <div class="check-list" style="margin-top:14px">
        <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">自动生成数据说明书</div><div class="check-desc">包含来源、范围、伦理、脱敏、质量、已知限制。</div></div></div>
        <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">写入版本记录和血缘</div><div class="check-desc">可追溯到本次使用的 6 个资产和 1,842 个变量。</div></div></div>
        <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">通知数据使用方</div><div class="check-desc">已订阅该数据集的 3 个课题组将收到更新通知。</div></div></div>
      </div>
      <div style="display:flex;gap:8px;margin-top:16px">
        <button class="btn btn-primary" data-action="open-publish">${state.datasetPublished ? "发布新版本" : "发布 v1.0.0"}</button>
        <button class="btn btn-secondary" data-action="toast" data-message="草稿已保存（演示）">保存草稿</button>
      </div>
    </div>
  `;
}

function renderDatasets() {
  const steps = [
    ["1", "选择资产", "6 个资产"],
    ["2", "定义队列", "986 例"],
    ["3", "变量与标签", "1,842 变量"],
    ["4", "质量与合规", "1 项警告"],
    ["5", "发布版本", state.datasetPublished ? "已发布" : "待发布"],
  ];
  return `
    ${pageHead(
      "数据集工坊",
      "把治理结果封装成可服务的数据集：有队列、有变量、有质量门禁、有合规门禁、有版本、有说明书。",
      `<button class="btn btn-secondary" data-action="toast" data-message="数据集模板已打开（演示）">${icon("book", 15)}数据集模板</button>
       <button class="btn btn-primary" data-action="toast" data-message="新建数据集向导已打开（演示）">${icon("plus", 15)}新建数据集</button>`
    )}

    <div class="dataset-layout">
      <section class="card" style="align-self:start">
        <div class="card-head"><h2 class="card-title">构建流程</h2></div>
        <div class="card-body">
          <div class="step-rail">
            ${steps.map(([index, title, desc], i) => `
              <button class="step-item ${state.datasetStep === Number(index) ? "is-active" : ""} ${state.datasetStep > Number(index) ? "is-done" : ""}" data-action="dataset-step" data-step="${index}">
                <span class="step-index">${state.datasetStep > Number(index) ? icon("checkSmall", 11) : index}</span>
                <span><span class="step-title">${title}</span><span class="step-desc">${desc}</span></span>
              </button>
            `).join("")}
          </div>
          <div class="inline-note" style="margin-top:12px">${icon("shield", 14)}质量门禁和合规门禁未通过时，发布按钮不可用。</div>
        </div>
      </section>

      <div class="stack">
        <section class="card" id="datasetStep">
          ${datasetStepContent()}
        </section>
        <section class="card">
          <div class="card-head"><h2 class="card-title">数据说明书预览</h2><span class="card-meta">随版本自动生成</span></div>
          <div class="card-body">
            <div class="kv-grid">
              <div class="kv"><span>数据来源</span><span>EMR / 病理 / 手术麻醉 / 随访 / 基因 / 病案</span></div>
              <div class="kv"><span>伦理批件</span><span>2026-KY-042</span></div>
              <div class="kv"><span>脱敏策略</span><span>科研导出 v2.1</span></div>
              <div class="kv"><span>已知限制</span><span>TNM 缺失 11.1%；PFS 随访不完整</span></div>
            </div>
            <div class="inline-note" style="margin-top:12px">${icon("book", 14)}数据说明书会写明数据范围、变量定义、缺失率、提取方法、伦理依据和使用限制。没有说明书的版本不能对外服务。</div>
          </div>
        </section>
      </div>

      <aside class="dataset-summary">
        <section class="card">
          <div class="card-body">
            <h2 class="dataset-title">肺癌围手术期<br>治疗数据集</h2>
            <div class="dataset-meta">
              ${badge("v1.0.0", "brand")}
              ${state.datasetPublished ? badge("已发布", "green") : badge("待发布", "amber")}
              ${badge("脱敏", "quiet")}
            </div>
            <div class="dataset-stats">
              <div class="dataset-stat"><div class="label">病例数</div><div class="value">986</div></div>
              <div class="dataset-stat"><div class="label">变量数</div><div class="value">1,842</div></div>
              <div class="dataset-stat"><div class="label">质量分</div><div class="value">91.2</div></div>
              <div class="dataset-stat"><div class="label">来源系统</div><div class="value">6</div></div>
            </div>
            <div style="margin-top:14px">
              <div class="kv"><span>时间范围</span><span>2019-01 至 2026-10</span></div>
              <div class="kv"><span>合规状态</span><span>已脱敏 · 已授权</span></div>
              <div class="kv"><span>数据说明书</span><span style="color:var(--brand)">查看</span></div>
              <div class="kv"><span>最新版本</span><span>2026-12-01</span></div>
            </div>
            <div style="display:flex;gap:8px;margin-top:14px">
              <button class="btn btn-primary" style="flex:1" data-action="open-publish">${state.datasetPublished ? "发布新版本" : "发布"}</button>
              <button class="btn btn-secondary" data-action="toast" data-message="数据集申请链接已复制（演示）">${icon("link", 14)}</button>
            </div>
          </div>
        </section>
        <section class="card" style="margin-top:12px">
          <div class="card-head"><h2 class="card-title">版本记录</h2></div>
          <div class="card-body">
            <div class="issue-list">
              <div class="issue-item"><div class="issue-main"><div class="issue-title">v1.0.0</div><div class="issue-sub">2026-12-01 · 986 例</div></div>${badge("当前", "green")}</div>
              <div class="issue-item"><div class="issue-main"><div class="issue-title">v0.9.2</div><div class="issue-sub">2026-11-18 · 942 例</div></div>${badge("历史", "quiet")}</div>
              <div class="issue-item"><div class="issue-main"><div class="issue-title">v0.9.0</div><div class="issue-sub">2026-10-26 · 918 例</div></div>${badge("历史", "quiet")}</div>
            </div>
          </div>
        </section>
      </aside>
    </div>
  `;
}

function renderSpecialty() {
  const stages = DATA.cohort.stages;
  return `
    ${pageHead(
      "专病工作台 · 肺癌",
      "从一个专病出发，把资产、质量、变量和队列串成可验收的临床科研产出。",
      `<select class="select" aria-label="切换专病"><option>肺癌</option><option>脑卒中</option><option>2型糖尿病</option></select>
       <button class="btn btn-primary" data-action="run-cohort" ${state.cohortRunning ? "disabled" : ""}>${icon("play", 15)}${state.cohortRunning ? "抽取中…" : "运行 AI 抽取"}</button>`
    )}

    <div class="stat-grid">
      <div class="stat"><div class="stat-label">筛查人群</div><div class="stat-value">12,486<small>例</small></div><div class="stat-foot"><span>2019-01 至 2026-10</span></div></div>
      <div class="stat"><div class="stat-label">病理确诊</div><div class="stat-value">3,842<small>例</small></div><div class="stat-foot"><span>确诊率 30.8%</span></div></div>
      <div class="stat"><div class="stat-label">分析就绪</div><div class="stat-value">986<small>例</small></div><div class="stat-foot"><span class="delta-up">+42</span><span>本次新增</span></div></div>
      <div class="stat"><div class="stat-label">变量完整度</div><div class="stat-value">73<small>%</small></div><div class="stat-foot"><span>PFS/OS 仍是短板</span></div></div>
    </div>

    <div class="grid-2" style="margin-top:14px">
      <section class="card">
        <div class="card-head"><h2 class="card-title">队列漏斗</h2><span class="card-meta">纳排条件：年龄 ≥ 18 · 病理确诊 · 至少 1 次手术</span></div>
        <div class="card-body">
          <div class="funnel">
            ${stages.map((stage) => `
              <div class="funnel-row">
                <span class="funnel-label">${stage.label}</span>
                <div class="funnel-track"><span style="width:${stage.width}%"></span></div>
                <span class="funnel-value">${fmt(stage.value)}</span>
              </div>
            `).join("")}
          </div>
          <div class="inline-note" style="margin-top:12px">${icon("info", 14)}从 12,486 例筛查人群到 986 例分析就绪，流失主要发生在随访和基因检测完整性。治理重点应放在随访系统和基因报告解析。</div>
        </div>
      </section>
      <section class="card">
        <div class="card-head"><h2 class="card-title">变量抽取</h2><span class="card-meta">${state.cohortDone ? "本次抽取完成" : "最近一次 2026-12-04 07:30"}</span></div>
        <div class="card-body">
          <div class="bar-list">
            ${DATA.cohort.variables.slice(0, 6).map((variable) => `
              <div class="bar-row">
                <span class="bar-name">${esc(variable.name)}</span>
                <div class="bar-track"><div class="bar-fill" style="width:${variable.completeness}%"></div></div>
                <span class="bar-value">${variable.completeness}%</span>
              </div>
            `).join("")}
          </div>
          <div style="margin-top:14px">
            <button class="btn btn-secondary" data-action="toast" data-message="已打开变量证据链（演示）">${icon("link", 14)}查看证据链</button>
          </div>
        </div>
      </section>
    </div>

    <section class="card" style="margin-top:14px">
      <div class="card-head"><h2 class="card-title">核心变量与抽取证据</h2><span class="card-meta">低置信度变量进入人工复核</span></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>变量</th><th>来源</th><th>抽取方式</th><th>完整度</th><th>置信度</th><th>复核状态</th></tr></thead>
          <tbody>
            ${DATA.cohort.variables.map((variable) => `
              <tr>
                <td><span class="cell-strong">${esc(variable.name)}</span></td>
                <td>${esc(variable.source)}</td>
                <td>${badge(variable.method, variable.method.includes("LLM") ? "brand" : "quiet")}</td>
                <td>${progressBar(variable.completeness, variable.completeness < 80)}</td>
                <td><span class="confidence">${(variable.confidence * 100).toFixed(0)}%<span class="confidence-bar"><span style="width:${variable.confidence * 100}%"></span></span></span></td>
                <td>${variable.completeness >= 80 && variable.confidence >= 0.9 ? badge("自动通过", "green") : badge("待复核", "amber")}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      </div>
    </section>
  `;
}

function assetTabContent(asset) {
  if (state.assetTab === "sample") {
    return `<div class="sample-note">${esc(asset.sample)}</div>
      <div class="inline-note" style="margin-top:12px">${icon("shield", 14)}演示样例已脱敏。真实环境中，原文查看受角色、目的和授权范围控制。</div>`;
  }
  if (state.assetTab === "quality") {
    return `<div class="bar-list">${asset.dims.map(([label, value]) => `
      <div class="bar-row">
        <span class="bar-name">${label}</span>
        <div class="bar-track"><div class="bar-fill" style="width:${value}%"></div></div>
        <span class="bar-value">${value}</span>
      </div>
    `).join("")}</div>
    <div class="inline-note" style="margin-top:12px">${icon("info", 14)}质量分由 6 个维度加权计算。低于 80 分的资产不能直接进入已发布数据集。</div>`;
  }
  if (state.assetTab === "lineage") {
    return `<div class="lineage">${asset.lineage.map((node, index) => `
      <div class="lineage-node ${index === 0 ? "is-source" : ""} ${index === asset.lineage.length - 1 ? "is-target" : ""}">
        <strong>${esc(node)}</strong>
        <span>${index === 0 ? "源系统" : index === asset.lineage.length - 1 ? "资产" : "加工"}</span>
      </div>
    `).join("")}</div>
    <div class="inline-note" style="margin-top:14px">${icon("git", 14)}血缘用于影响分析：如果上游字段变更，可以定位到受影响的指标、数据集和下游应用。</div>`;
  }
  if (state.assetTab === "permissions") {
    return `<div class="table-wrap"><table>
      <thead><tr><th>角色</th><th>权限</th><th>有效期</th><th>状态</th></tr></thead>
      <tbody>${asset.permissions.map(([role, scope, until, status]) => `
        <tr><td class="cell-strong">${esc(role)}</td><td>${esc(scope)}</td><td>${esc(until)}</td><td>${statusBadge(status)}</td></tr>
      `).join("")}</tbody>
    </table></div>
    <div class="inline-note" style="margin-top:12px">${icon("lock", 14)}权限按“角色 + 目的 + 字段 + 时间”授权，所有访问写入审计日志。</div>`;
  }
  return `<div class="table-wrap"><table>
    <thead><tr><th>字段</th><th>业务含义</th><th>类型</th><th>敏感级别</th><th>完整度</th></tr></thead>
    <tbody>${asset.fieldRows.map(([name, label, type, sensitivity, completeness]) => `
      <tr><td><span class="cell-strong">${esc(name)}</span></td><td>${esc(label)}</td><td><span class="cell-sub" style="margin:0">${esc(type)}</span></td><td>${sensitivityBadge(sensitivity)}</td><td class="num-cell">${esc(completeness)}</td></tr>
    `).join("")}</tbody>
  </table></div>`;
}

function renderAssetDrawer(asset) {
  const tabs = [
    ["fields", "字段信息"],
    ["sample", "数据样例"],
    ["quality", "质量概况"],
    ["lineage", "血缘"],
    ["permissions", "权限与审计"],
  ];
  return `
    <div class="drawer-overlay" data-action="close-drawer"></div>
    <aside class="drawer" role="dialog" aria-modal="true" aria-label="${esc(asset.name)} 资产详情">
      <div class="drawer-head">
        <div>
          <h2 class="drawer-title">${esc(asset.name)}</h2>
          <div class="drawer-sub">${esc(asset.code)}</div>
          <div class="dataset-meta">${asset.tags.map((tag) => badge(tag, tag.includes("敏感") ? "amber" : "quiet")).join("")}</div>
        </div>
        <button class="icon-btn" data-action="close-drawer" aria-label="关闭">${icon("close", 18)}</button>
      </div>
      <div class="drawer-body">
        <div class="kv-grid">
          <div class="kv"><span>责任人</span><span>${esc(asset.owner)}</span></div>
          <div class="kv"><span>质量分</span><span>${asset.quality}</span></div>
          <div class="kv"><span>敏感级别</span><span>${asset.sensitivity}</span></div>
          <div class="kv"><span>更新频率</span><span>${esc(asset.freq)}</span></div>
          <div class="kv"><span>字段数</span><span>${fmt(asset.fields)}</span></div>
          <div class="kv"><span>数据量</span><span>${esc(asset.rows)} 行</span></div>
        </div>
        <div class="tabs" style="margin:16px -22px 0;padding:0 22px">
          ${tabs.map(([key, label]) => `<button class="tab ${state.assetTab === key ? "is-active" : ""}" data-action="asset-tab" data-value="${key}">${label}</button>`).join("")}
        </div>
        <div style="padding-top:16px">${assetTabContent(asset)}</div>
      </div>
      <div class="drawer-foot">
        <button class="btn btn-secondary" data-action="toast" data-message="已发起治理任务（演示）">${icon("check", 14)}发起治理任务</button>
        <button class="btn btn-secondary" data-action="toast" data-message="已加入数据集草稿（演示）">${icon("layers", 14)}加入数据集</button>
        <button class="btn btn-primary" data-action="toast" data-message="资产详情已复制（演示）">${icon("copy", 14)}复制引用</button>
      </div>
    </aside>
  `;
}

function renderRuleDrawer(rule) {
  return `
    <div class="drawer-overlay" data-action="close-drawer"></div>
    <aside class="drawer" role="dialog" aria-modal="true" aria-label="${esc(rule.name)} 规则详情">
      <div class="drawer-head">
        <div>
          <h2 class="drawer-title">${esc(rule.name)}</h2>
          <div class="drawer-sub">${esc(rule.object)} · ${esc(rule.dimension)}</div>
          <div class="dataset-meta">${badge(rule.severity, rule.severity === "高" ? "red" : "amber")}${statusBadge(rule.status)}${badge(`通过率 ${rule.pass}%`, "quiet")}</div>
        </div>
        <button class="icon-btn" data-action="close-drawer" aria-label="关闭">${icon("close", 18)}</button>
      </div>
      <div class="drawer-body">
        <div class="kv-grid">
          <div class="kv"><span>问题数</span><span>${fmt(rule.issues)}</span></div>
          <div class="kv"><span>责任人</span><span>${esc(rule.owner)}</span></div>
          <div class="kv"><span>趋势</span><span class="${rule.trend.startsWith("+") ? "delta-up" : "delta-down"}">${esc(rule.trend)}</span></div>
          <div class="kv"><span>最近运行</span><span>2026-12-04 08:00</span></div>
        </div>
        <div class="card" style="margin-top:16px">
          <div class="card-head"><h3 class="card-title">根因判断</h3></div>
          <div class="card-body"><p style="margin:0;color:var(--ink-2);font-size:12px;line-height:1.8">${esc(rule.root)}</p></div>
        </div>
        <div class="card" style="margin-top:12px">
          <div class="card-head"><h3 class="card-title">整改建议</h3></div>
          <div class="card-body"><p style="margin:0;color:var(--ink-2);font-size:12px;line-height:1.8">${esc(rule.suggestion)}</p></div>
        </div>
        <div class="card" style="margin-top:12px">
          <div class="card-head"><h3 class="card-title">问题样例</h3><span class="card-meta">已脱敏</span></div>
          <div class="card-body">
            ${rule.samples.length ? `<div class="check-list">${rule.samples.map((sample) => `<div class="check-item"><span class="check-icon is-warn">${icon("alertCircle", 12)}</span><div class="check-main"><div class="check-title">${esc(sample)}</div></div></div>`).join("")}</div>` : `<div class="empty-state">当前规则未发现异常记录。</div>`}
          </div>
        </div>
      </div>
      <div class="drawer-foot">
        <button class="btn btn-secondary" data-action="toast" data-message="已重新运行规则（演示）">${icon("refresh", 14)}重新运行</button>
        <button class="btn btn-primary" data-action="toast" data-message="整改任务已创建并分派给责任人（演示）">${icon("check", 14)}创建整改任务</button>
      </div>
    </aside>
  `;
}

function renderSourceDrawer(source) {
  return `
    <div class="drawer-overlay" data-action="close-drawer"></div>
    <aside class="drawer" role="dialog" aria-modal="true" aria-label="${esc(source.name)} 数据源详情">
      <div class="drawer-head">
        <div>
          <h2 class="drawer-title">${esc(source.name)}</h2>
          <div class="drawer-sub">${esc(source.code)} · ${esc(source.type)}</div>
          <div class="dataset-meta">${statusBadge(source.status)}${badge(source.domain, "quiet")}${badge(source.mode, "brand")}</div>
        </div>
        <button class="icon-btn" data-action="close-drawer" aria-label="关闭">${icon("close", 18)}</button>
      </div>
      <div class="drawer-body">
        <div class="kv-grid">
          <div class="kv"><span>资产</span><span>${fmt(source.tables)} 表 / ${fmt(source.fields)} 字段</span></div>
          <div class="kv"><span>最近同步</span><span>${esc(source.last)}</span></div>
          <div class="kv"><span>质量分</span><span>${source.quality}</span></div>
          <div class="kv"><span>负责人</span><span>${esc(source.owner)}</span></div>
        </div>
        <div class="sample-note" style="margin-top:14px">${esc(source.note)}</div>
        <div class="card" style="margin-top:14px">
          <div class="card-head"><h3 class="card-title">采集任务</h3><span class="card-meta">3 个</span></div>
          <div class="card-body">
            <div class="check-list">
              <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">元数据扫描</div><div class="check-desc">每日 02:00 · 最近成功 2026-12-04 02:14</div></div>${badge("成功", "green")}</div>
              <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">增量采集</div><div class="check-desc">每 5 分钟 · 最近成功 ${esc(source.last)}</div></div>${badge("成功", "green")}</div>
              <div class="check-item"><span class="check-icon is-warn">${icon("warning", 12)}</span><div class="check-main"><div class="check-title">质量抽样</div><div class="check-desc">每日 06:00 · 最近一次 2026-12-04 06:12</div></div>${badge("有告警", "amber")}</div>
            </div>
          </div>
        </div>
      </div>
      <div class="drawer-foot">
        <button class="btn btn-secondary" data-action="toast" data-message="已触发立即同步（演示）">${icon("refresh", 14)}立即同步</button>
        <button class="btn btn-primary" data-action="source-to-catalog" data-id="${source.id}">${icon("database", 14)}查看资产</button>
      </div>
    </aside>
  `;
}

function renderDrawer() {
  const root = document.getElementById("drawerRoot");
  if (!state.drawer) {
    root.innerHTML = "";
    return;
  }
  if (state.drawer.type === "asset") {
    const asset = DATA.assets.find((item) => item.id === state.drawer.id);
    root.innerHTML = asset ? renderAssetDrawer(asset) : "";
    return;
  }
  if (state.drawer.type === "rule") {
    const rule = DATA.rules.find((item) => item.id === state.drawer.id);
    root.innerHTML = rule ? renderRuleDrawer(rule) : "";
    return;
  }
  if (state.drawer.type === "source") {
    const source = DATA.sources.find((item) => item.id === state.drawer.id);
    root.innerHTML = source ? renderSourceDrawer(source) : "";
  }
}

function commandItems() {
  const query = state.commandQuery.trim().toLowerCase();
  const assets = DATA.assets.filter((asset) => !query || `${asset.name} ${asset.code} ${asset.domain}`.toLowerCase().includes(query)).slice(0, 4);
  const routes = Object.entries(ROUTE_META).filter(([, meta]) => !query || meta.title.toLowerCase().includes(query)).slice(0, 4);
  return { assets, routes };
}

function commandList() {
  const { assets, routes } = commandItems();
  if (!assets.length && !routes.length) {
    return `<div class="empty-state">没有匹配结果。试试“病程记录”“患者主索引”或“质量”。</div>`;
  }
  return `
    ${assets.length ? `<div class="card-meta" style="padding:6px 10px 3px">资产</div>` : ""}
    ${assets.map((asset) => `<button class="command-item" data-action="command-asset" data-id="${asset.id}">
      ${icon("database", 16)}
      <span class="command-item-main"><span class="command-item-title">${esc(asset.name)}</span><span class="command-item-sub">${esc(asset.code)} · ${esc(asset.domain)} · 质量 ${asset.quality}</span></span>
      <span class="badge badge-quiet">${asset.sensitivity}</span>
    </button>`).join("")}
    ${routes.length ? `<div class="card-meta" style="padding:10px 10px 3px">页面</div>` : ""}
    ${routes.map(([route, meta]) => `<button class="command-item" data-action="command-route" data-route="${route}">
      ${icon(NAV.flatMap((group) => group.items).find((item) => item.route === route)?.icon || "overview", 16)}
      <span class="command-item-main"><span class="command-item-title">${esc(meta.title)}</span><span class="command-item-sub">${esc(meta.crumb)}</span></span>
    </button>`).join("")}
  `;
}

function sourceWizard() {
  const step = state.wizardStep;
  const steps = ["接入方式", "连接配置", "探测结果"];
  const body = step === 1 ? `
    <div class="wizard-steps">${steps.map((label, index) => `<div class="wizard-step ${step === index + 1 ? "is-active" : ""} ${step > index + 1 ? "is-done" : ""}"><span class="wizard-num">${step > index + 1 ? icon("checkSmall", 10) : index + 1}</span><span>${label}</span></div>`).join("")}</div>
    <p style="margin:0 0 12px;color:var(--ink-2);font-size:12px">先选择接入方式。不同方式的授权要求、数据范围和实施成本不同。</p>
    <div class="choice-grid">
      ${[
        ["database", "数据库只读", "只读账号/视图，不写入业务库。适合 HIS、LIS、EMR 等核心系统。", "database"],
        ["api", "医院接口", "HL7 v2 / FHIR / REST，适合集成平台已具备接口的场景。", "plug"],
        ["file", "文件目录", "SFTP/共享目录，适合病案首页、报表、PDF 等批量文件。", "file"],
        ["dicom", "影像归档", "DICOM 检查索引与报告，适合 PACS/影像平台。", "layers"],
      ].map(([value, title, desc, iconName]) => `
        <button class="choice ${state.wizardType === value ? "is-selected" : ""}" data-action="wizard-type" data-value="${value}">
          ${icon(iconName, 20)}
          <span><span class="choice-title">${title}</span><span class="choice-desc">${desc}</span></span>
        </button>
      `).join("")}
    </div>
    <div class="inline-note" style="margin-top:14px">${icon("shield", 14)}演示环境不发起真实连接。真实项目需先完成医院授权、安全评估、最小必要论证和数据处理协议。</div>
  ` : step === 2 ? `
    <div class="wizard-steps">${steps.map((label, index) => `<div class="wizard-step ${step === index + 1 ? "is-active" : ""} ${step > index + 1 ? "is-done" : ""}"><span class="wizard-num">${step > index + 1 ? icon("checkSmall", 10) : index + 1}</span><span>${label}</span></div>`).join("")}</div>
    <div class="form-grid">
      <div class="field"><label>数据源名称</label><input class="input" value="HIS 生产库（只读）"></div>
      <div class="field"><label>数据库类型</label><select class="select"><option>SQL Server</option><option>Oracle</option><option>MySQL</option><option>PostgreSQL</option><option>达梦 DM8</option></select></div>
      <div class="field"><label>主机地址</label><input class="input" value="10.20.30.41"></div>
      <div class="field"><label>端口</label><input class="input" value="1433"></div>
      <div class="field"><label>数据库 / Schema</label><input class="input" value="HISDB / dbo"></div>
      <div class="field"><label>只读账号</label><input class="input" value="gov_readonly"></div>
      <div class="field is-full"><label>采集范围</label><input class="input" value="患者、就诊、诊断、手术、费用（仅元数据与抽样）"></div>
      <div class="field is-full"><label>凭据</label><input class="input" type="password" value="demo-password"></div>
    </div>
    <div style="display:flex;align-items:center;gap:10px;margin-top:14px">
      <button class="btn btn-secondary" data-action="test-connection">${icon("plug", 14)}测试连接</button>
      ${state.connectionTested ? `<span class="badge badge-green">${icon("checkSmall", 11)}连接成功 · 延迟 18ms</span>` : `<span class="card-meta">尚未测试连接</span>`}
    </div>
    <div class="inline-note" style="margin-top:14px">${icon("lock", 14)}系统只保存加密后的连接凭据，并在采集完成后自动回收临时权限。所有连接行为写入审计日志。</div>
  ` : `
    <div class="wizard-steps">${steps.map((label, index) => `<div class="wizard-step ${step === index + 1 ? "is-active" : ""} ${step > index + 1 ? "is-done" : ""}"><span class="wizard-num">${step > index + 1 ? icon("checkSmall", 10) : index + 1}</span><span>${label}</span></div>`).join("")}</div>
    <div class="probe-result">
      <div class="probe-check">${icon("check", 42)}</div>
      <div>
        <h3 style="margin:0 0 6px;font-size:15px">探测完成：发现 86 张表、1,942 个字段</h3>
        <p style="margin:0 0 12px;color:var(--ink-3);font-size:11px">已自动识别主键、更新时间、枚举分布和敏感字段。建议先纳入 12 张核心表做首次治理。</p>
        <div class="kv-grid">
          <div class="kv"><span>核心表</span><span>12 张</span></div>
          <div class="kv"><span>敏感字段</span><span>12 个</span></div>
          <div class="kv"><span>高价值资产</span><span>8 个</span></div>
          <div class="kv"><span>预计首次扫描</span><span>12 分钟</span></div>
        </div>
      </div>
    </div>
    <div class="card" style="margin-top:14px"><div class="card-head"><h3 class="card-title">建议优先纳入</h3><span class="card-meta">按业务价值 / 敏感级别排序</span></div><div class="card-body">
      <div class="check-list">
        <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">患者主索引</div><div class="check-desc">主数据 · L4 · 立即纳入</div></div>${badge("高价值", "brand")}</div>
        <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">就诊与诊断</div><div class="check-desc">临床 · L3 · 立即纳入</div></div>${badge("高价值", "brand")}</div>
        <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">手术与费用</div><div class="check-desc">临床 / 运营 · L3 · 首批纳入</div></div>${badge("建议", "amber")}</div>
      </div>
    </div></div>
  `;
  return `<section class="modal is-wide" role="dialog" aria-modal="true" aria-label="新增数据源">
    <div class="modal-head"><div><h2 class="modal-title">新增数据源</h2><div class="modal-sub">演示向导 · 不发起真实连接</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
    <div class="modal-body">${body}</div>
    <div class="modal-foot">
      <span class="left">第 ${step} / 3 步</span>
      ${step > 1 ? `<button class="btn btn-secondary" data-action="wizard-back">上一步</button>` : ""}
      ${step < 3 ? `<button class="btn btn-primary" data-action="wizard-next">下一步</button>` : `<button class="btn btn-primary" data-action="wizard-finish">完成接入</button>`}
    </div>
  </section>`;
}

function renderModal() {
  const root = document.getElementById("modalRoot");
  if (!state.modal) {
    root.innerHTML = "";
    return;
  }
  const type = state.modal.type;
  let content = "";

  if (type === "source-wizard") {
    content = sourceWizard();
  } else if (type === "hospital") {
    content = `<section class="modal" role="dialog" aria-modal="true" aria-label="切换医院">
      <div class="modal-head"><div><h2 class="modal-title">切换演示医院</h2><div class="modal-sub">不同医院的资产、质量和合规模板可以独立配置</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
      <div class="modal-body"><div class="choice-grid">
        ${HOSPITALS.map((hospital) => `<button class="choice ${state.hospitalId === hospital.id ? "is-selected" : ""}" data-action="select-hospital" data-id="${hospital.id}">
          <span class="hospital-avatar" style="background:var(--brand)">${hospital.short}</span>
          <span><span class="choice-title">${esc(hospital.name)}</span><span class="choice-desc">${esc(hospital.meta)}</span></span>
        </button>`).join("")}
      </div></div>
      <div class="modal-foot"><span class="left">演示环境 · 数据不互通</span><button class="btn btn-secondary" data-action="close-modal">取消</button></div>
    </section>`;
  } else if (type === "help") {
    content = `<section class="modal" role="dialog" aria-modal="true" aria-label="原型说明">
      <div class="modal-head"><div><h2 class="modal-title">这是一个方向原型</h2><div class="modal-sub">不是成品，也不是真实医院系统</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
      <div class="modal-body">
        <p style="margin:0 0 12px;color:var(--ink-2);font-size:12px;line-height:1.9">这个原型用来验证一个判断：<strong>高质量数据集不是起点，数据治理才是。</strong> 因此首页不是数据集市场，而是治理驾驶舱；核心动作不是“生成数据集”，而是“发现—评估—定责—整改—复核”。</p>
        <div class="check-list">
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">所有数据均为演示数据</div><div class="check-desc">医院、患者、医生、指标、金额均为虚构，不涉及真实病例。</div></div></div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">交互可点击，但不会写入后端</div><div class="check-desc">刷新页面后状态重置。</div></div></div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">复刻的是业务闭环，不是界面素材</div><div class="check-desc">界面、文案、图标和代码均为原创，不使用竞品图片。</div></div></div>
        </div>
      </div>
      <div class="modal-foot"><button class="btn btn-primary" data-action="close-modal">知道了</button></div>
    </section>`;
  } else if (type === "command") {
    content = `<section class="modal command" role="dialog" aria-modal="true" aria-label="全局搜索">
      <div class="modal-head" style="padding-bottom:0;border-bottom:0"><div><h2 class="modal-title">全局搜索</h2><div class="modal-sub">搜索资产、页面或动作</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
      <input class="command-input" id="commandInput" placeholder="输入资产名称、技术名或页面…" value="${esc(state.commandQuery)}" data-input="command-query" autofocus>
      <div class="command-list" id="commandList">${commandList()}</div>
      <div class="modal-foot"><span class="left">Esc 关闭 · Enter 选择第一项</span><button class="btn btn-secondary" data-action="close-modal">关闭</button></div>
    </section>`;
  } else if (type === "quality-report" || type === "governance-report") {
    const isGovernance = type === "governance-report";
    content = `<section class="modal is-wide" role="dialog" aria-modal="true" aria-label="${isGovernance ? "治理周报" : "质量报告"}">
      <div class="modal-head"><div><h2 class="modal-title">${isGovernance ? "治理周报" : "数据质量报告"}</h2><div class="modal-sub">鲁中医科大学附属医院 · 2026-12-04 · 演示数据</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
      <div class="modal-body">
        <div class="card" style="box-shadow:none">
          <div class="card-body">
            <div style="display:flex;justify-content:space-between;gap:20px;align-items:flex-start">
              <div><div class="card-meta">${isGovernance ? "治理周期：2026-11-27 至 2026-12-04" : "评估范围：1,284 个资产 / 26,730 个字段"}</div><h3 style="margin:8px 0 4px;font-size:22px">${isGovernance ? "本周治理运行报告" : "全院数据质量评估报告"}</h3><p style="margin:0;color:var(--ink-3);font-size:11px">生成时间 2026-12-04 08:30 · 版本 v1.0</p></div>
              <div style="text-align:right"><div class="stat-value" style="font-size:34px">86.4</div><div class="card-meta">综合质量得分</div></div>
            </div>
            <div class="kv-grid" style="margin-top:18px">
              <div class="kv"><span>资产总数</span><span>1,284</span></div>
              <div class="kv"><span>字段总数</span><span>26,730</span></div>
              <div class="kv"><span>待治理问题</span><span>37</span></div>
              <div class="kv"><span>本周关闭</span><span>25</span></div>
            </div>
          </div>
        </div>
        <h3 style="margin:18px 0 10px;font-size:13px">Top 3 问题</h3>
        <div class="check-list">
          ${DATA.rules.filter((rule) => rule.issues > 0).sort((a, b) => b.issues - a.issues).slice(0, 3).map((rule) => `<div class="check-item"><span class="check-icon is-warn">${icon("warning", 12)}</span><div class="check-main"><div class="check-title">${esc(rule.name)}</div><div class="check-desc">${fmt(rule.issues)} 条 · ${esc(rule.owner)} · 建议：${esc(rule.suggestion)}</div></div>${badge(rule.severity, "red")}</div>`).join("")}
        </div>
        <div class="inline-note" style="margin-top:14px">${icon("info", 14)}本报告为演示内容。真实报告应包含数据范围、方法、规则版本、采样说明、限制与复核人。</div>
      </div>
      <div class="modal-foot"><span class="left">PDF / Word 导出为演示动作</span><button class="btn btn-secondary" data-action="close-modal">关闭</button><button class="btn btn-primary" data-action="toast" data-message="报告已导出（演示）">${icon("download", 14)}下载报告</button></div>
    </section>`;
  } else if (type === "publish") {
    content = `<section class="modal" role="dialog" aria-modal="true" aria-label="发布数据集">
      <div class="modal-head"><div><h2 class="modal-title">发布数据集 v1.0.0</h2><div class="modal-sub">发布前请确认质量、合规和授权状态</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
      <div class="modal-body">
        <div class="check-list">
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">质量门禁</div><div class="check-desc">综合质量 91.2，1 项警告（TNM 缺失 11.1%）</div></div>${badge("通过", "green")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">合规门禁</div><div class="check-desc">脱敏策略已执行，访问授权已登记</div></div>${badge("通过", "green")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">数据说明书</div><div class="check-desc">将自动生成并随版本归档</div></div>${badge("自动", "blue")}</div>
          <div class="check-item"><span class="check-icon">${icon("checkSmall", 12)}</span><div class="check-main"><div class="check-title">使用范围</div><div class="check-desc">院内科研 · 仅限已审批课题</div></div>${badge("院内", "quiet")}</div>
        </div>
        <div class="inline-note is-warn" style="margin-top:14px">${icon("warning", 14)}发布后仍可在新版本中修正。已发布版本不可覆盖，确保研究可复现。</div>
      </div>
      <div class="modal-foot"><span class="left">发布操作会写入审计日志</span><button class="btn btn-secondary" data-action="close-modal">取消</button><button class="btn btn-primary" data-action="confirm-publish">确认发布</button></div>
    </section>`;
  } else if (type === "new-task") {
    content = `<section class="modal" role="dialog" aria-modal="true" aria-label="新建治理任务">
      <div class="modal-head"><div><h2 class="modal-title">新建治理任务</h2><div class="modal-sub">把问题变成有责任人、有截止时间、有复核的动作</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
      <div class="modal-body"><div class="form-grid">
        <div class="field is-full"><label>关联资产</label><select class="select">${DATA.assets.slice(0, 6).map((asset) => `<option>${esc(asset.name)} · ${esc(asset.code)}</option>`).join("")}</select></div>
        <div class="field is-full"><label>问题描述</label><input class="input" value="患者主索引存在重复，需人工复核并合并"></div>
        <div class="field"><label>责任人</label><select class="select"><option>信息中心 · 张工</option><option>病案室 · 刘老师</option><option>检验科 · 周工</option></select></div>
        <div class="field"><label>截止日期</label><input class="input" type="date" value="2026-12-06"></div>
        <div class="field"><label>优先级</label><select class="select"><option>高</option><option>中</option><option>低</option></select></div>
        <div class="field"><label>复跑规则</label><select class="select"><option>患者主索引重复</option><option>主要诊断编码缺失</option><option>检验单位不一致</option></select></div>
      </div></div>
      <div class="modal-foot"><button class="btn btn-secondary" data-action="close-modal">取消</button><button class="btn btn-primary" data-action="create-task">创建任务</button></div>
    </section>`;
  }

  root.innerHTML = `<div class="modal-overlay" data-action="close-modal"></div>${content}`;
  const input = document.getElementById("commandInput");
  if (input) {
    input.focus();
    input.setSelectionRange(input.value.length, input.value.length);
  }
}

function currentRoute() {
  const route = window.location.hash.replace(/^#\/?/, "").split("?")[0];
  return ROUTE_META[route] ? route : "overview";
}

function navigate(route, options = {}) {
  state.route = ROUTE_META[route] ? route : "overview";
  state.drawer = options.drawer || null;
  state.modal = options.modal || null;
  state.menuOpen = false;
  if (window.location.hash !== `#/${state.route}`) {
    window.location.hash = `#/${state.route}`;
  } else {
    render();
  }
  window.scrollTo({ top: 0, behavior: "auto" });
}

function navHtml() {
  return NAV.map((group) => `
    <div class="nav-group">
      <div class="nav-label">${group.label}</div>
      ${group.items.map((item) => `
        <button class="nav-item ${state.route === item.route ? "is-active" : ""}" data-route="${item.route}" ${state.route === item.route ? 'aria-current="page"' : ""}>
          ${icon(item.icon, 18)}
          <span>${item.label}</span>
          ${item.count ? `<span class="nav-count">${item.count}</span>` : ""}
        </button>
      `).join("")}
    </div>
  `).join("");
}

function renderChrome() {
  document.getElementById("sideNav").innerHTML = navHtml();
  document.getElementById("breadcrumb").innerHTML = `<span>数据治理</span><span>/</span><strong>${esc(ROUTE_META[state.route].crumb)}</strong>`;
  const hospital = HOSPITALS.find((item) => item.id === state.hospitalId) || HOSPITALS[0];
  document.querySelector(".hospital-name").textContent = hospital.name;
  document.querySelector(".hospital-meta").textContent = hospital.meta;
  document.querySelector(".hospital-avatar").textContent = hospital.short;
  document.getElementById("sidebar").classList.toggle("is-open", state.menuOpen);
}

function renderView() {
  const view = document.getElementById("view");
  if (state.route === "overview") view.innerHTML = renderOverview();
  else if (state.route === "sources") view.innerHTML = renderSources();
  else if (state.route === "catalog") view.innerHTML = renderCatalog();
  else if (state.route === "quality") view.innerHTML = renderQuality();
  else if (state.route === "standards") view.innerHTML = renderStandards();
  else if (state.route === "compliance") view.innerHTML = renderCompliance();
  else if (state.route === "datasets") view.innerHTML = renderDatasets();
  else if (state.route === "specialty") view.innerHTML = renderSpecialty();
  document.title = `${ROUTE_META[state.route].title} · 澄源`;
}

function render() {
  state.route = currentRoute();
  renderChrome();
  renderView();
  renderDrawer();
  renderModal();
}

function showToast(message) {
  const root = document.getElementById("toastRoot");
  root.innerHTML = `<div class="toast">${icon("checkSmall", 16)}<span>${esc(message)}</span></div>`;
  window.clearTimeout(state.toastTimer);
  state.toastTimer = window.setTimeout(() => {
    root.innerHTML = "";
  }, 3200);
}

function openAsset(id) {
  state.selectedAssetId = id;
  state.assetTab = "fields";
  if (state.route !== "catalog") {
    navigate("catalog", { drawer: { type: "asset", id } });
  } else {
    state.drawer = { type: "asset", id };
    renderDrawer();
  }
}

function updateCatalogRows() {
  const rows = document.getElementById("catalogRows");
  const count = document.getElementById("catalogCount");
  if (rows) rows.innerHTML = catalogRows();
  if (count) count.textContent = `共 1,284 个资产 · 当前展示 ${filteredAssets().length} 个`;
}

function handleAction(action, element) {
  const id = element.dataset.id;
  switch (action) {
    case "toggle-menu":
      state.menuOpen = !state.menuOpen;
      renderChrome();
      break;
    case "open-hospital":
      state.modal = { type: "hospital" };
      renderModal();
      break;
    case "select-hospital": {
      state.hospitalId = id;
      state.modal = null;
      renderChrome();
      renderModal();
      showToast(`已切换到 ${HOSPITALS.find((item) => item.id === id)?.name || "演示医院"}`);
      break;
    }
    case "show-help":
      state.modal = { type: "help" };
      renderModal();
      break;
    case "open-command":
      state.commandQuery = "";
      state.modal = { type: "command" };
      renderModal();
      break;
    case "close-modal":
      state.modal = null;
      renderModal();
      break;
    case "close-drawer":
      state.drawer = null;
      renderDrawer();
      break;
    case "open-source-wizard":
      state.wizardStep = 1;
      state.wizardType = "database";
      state.connectionTested = false;
      state.modal = { type: "source-wizard" };
      renderModal();
      break;
    case "wizard-type":
      state.wizardType = element.dataset.value;
      renderModal();
      break;
    case "wizard-next":
      if (state.wizardStep === 2 && !state.connectionTested) {
        showToast("请先测试连接（演示）");
        break;
      }
      state.wizardStep = Math.min(3, state.wizardStep + 1);
      renderModal();
      break;
    case "wizard-back":
      state.wizardStep = Math.max(1, state.wizardStep - 1);
      renderModal();
      break;
    case "test-connection":
      state.connectionTested = true;
      renderModal();
      showToast("连接成功，延迟 18ms（演示）");
      break;
    case "wizard-finish":
      state.modal = null;
      renderModal();
      showToast("已创建接入任务，预计 12 分钟完成元数据扫描（演示）");
      break;
    case "source-tab":
      state.sourceTab = element.dataset.value;
      renderView();
      break;
    case "open-source":
      state.drawer = { type: "source", id };
      renderDrawer();
      break;
    case "source-to-catalog":
      state.drawer = null;
      navigate("catalog");
      break;
    case "open-asset":
      openAsset(id);
      break;
    case "asset-tab":
      state.assetTab = element.dataset.value;
      renderDrawer();
      break;
    case "reset-catalog":
      state.catalogSearch = "";
      state.catalogDomain = "全部";
      state.catalogSensitivity = "全部";
      renderView();
      break;
    case "open-rule":
      state.drawer = { type: "rule", id };
      renderDrawer();
      break;
    case "quality-tab":
      state.qualityTab = element.dataset.value;
      renderView();
      break;
    case "generate-quality-report":
      state.modal = { type: "quality-report" };
      renderModal();
      break;
    case "generate-governance-report":
      state.modal = { type: "governance-report" };
      renderModal();
      break;
    case "open-new-task":
      state.modal = { type: "new-task" };
      renderModal();
      break;
    case "create-task":
      state.modal = null;
      renderModal();
      showToast("治理任务已创建，已通知责任人（演示）");
      break;
    case "standard-tab":
      state.standardTab = element.dataset.value;
      const first = DATA.mappings.find((mapping) => mapping.type === state.standardTab);
      if (first) state.selectedMappingId = first.id;
      renderView();
      break;
    case "select-mapping":
      state.selectedMappingId = id;
      renderView();
      break;
    case "confirm-mapping": {
      const mapping = DATA.mappings.find((item) => item.id === id);
      if (mapping && mapping.status !== "已确认") {
        mapping.status = "已确认";
        showToast(`已确认：${mapping.source} → ${mapping.target}`);
        renderView();
      }
      break;
    }
    case "toggle-mask":
      state.mask[element.dataset.field] = !state.mask[element.dataset.field];
      renderView();
      break;
    case "dataset-step":
      state.datasetStep = Number(element.dataset.step);
      renderView();
      break;
    case "open-publish":
      state.modal = { type: "publish" };
      renderModal();
      break;
    case "confirm-publish":
      state.datasetPublished = true;
      state.modal = null;
      renderModal();
      renderView();
      showToast("数据集 v1.0.0 已发布，数据说明书已生成（演示）");
      break;
    case "run-cohort":
      if (state.cohortRunning) break;
      state.cohortRunning = true;
      renderView();
      window.setTimeout(() => {
        state.cohortRunning = false;
        state.cohortDone = true;
        renderView();
        showToast("AI 抽取完成：新增 42 例分析就绪病例（演示）");
      }, 1600);
      break;
    case "command-asset":
      state.modal = null;
      openAsset(id);
      break;
    case "command-route":
      state.modal = null;
      navigate(element.dataset.route);
      break;
    case "toast":
      showToast(element.dataset.message || "已执行（演示）");
      break;
    default:
      break;
  }
}

document.addEventListener("click", (event) => {
  const actionElement = event.target.closest("[data-action]");
  if (actionElement) {
    event.preventDefault();
    handleAction(actionElement.dataset.action, actionElement);
    return;
  }
  const routeElement = event.target.closest("[data-route]");
  if (routeElement) {
    event.preventDefault();
    navigate(routeElement.dataset.route);
  }
});

document.addEventListener("input", (event) => {
  if (event.target.matches('[data-input="catalog-search"]')) {
    state.catalogSearch = event.target.value;
    updateCatalogRows();
  }
  if (event.target.matches('[data-input="command-query"]')) {
    state.commandQuery = event.target.value;
    const list = document.getElementById("commandList");
    if (list) list.innerHTML = commandList();
  }
});

document.addEventListener("change", (event) => {
  if (event.target.matches('[data-change="catalog-domain"]')) {
    state.catalogDomain = event.target.value;
    updateCatalogRows();
  }
  if (event.target.matches('[data-change="catalog-sensitivity"]')) {
    state.catalogSensitivity = event.target.value;
    updateCatalogRows();
  }
});

document.addEventListener("keydown", (event) => {
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
    event.preventDefault();
    state.commandQuery = "";
    state.modal = { type: "command" };
    renderModal();
    return;
  }
  if (event.key === "Escape") {
    if (state.modal) {
      state.modal = null;
      renderModal();
    } else if (state.drawer) {
      state.drawer = null;
      renderDrawer();
    } else if (state.menuOpen) {
      state.menuOpen = false;
      renderChrome();
    }
  }
  if (event.key === "Enter" && event.target.matches('[data-input="command-query"]')) {
    const first = document.querySelector(".command-item");
    if (first) first.click();
  }
});

window.addEventListener("hashchange", () => {
  const route = currentRoute();
  if (route !== state.route) {
    state.route = route;
    state.drawer = null;
    state.modal = null;
  }
  render();
});

render();
