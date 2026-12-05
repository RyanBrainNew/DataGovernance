/* 澄源 · 医院数据治理体检（交付版演示）
 * 所有医院、患者、指标、金额均为合成演示数据，不连接真实系统。
 */

const ICONS = {
  database: '<ellipse cx="12" cy="5.5" rx="7.5" ry="3"/><path d="M4.5 5.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/><path d="M4.5 11.5v6c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-6"/>',
  file: '<path d="M6 3h8l4 4v14H6V3Z"/><path d="M14 3v4h4"/><path d="M9 12h6M9 16h6"/>',
  plug: '<path d="M9 3v5M15 3v5"/><path d="M7 8h10v3a5 5 0 0 1-10 0V8Z"/><path d="M12 16v5"/>',
  check: '<path d="M4 12.5 9 17l11-11"/><path d="M20 12a8 8 0 1 1-4.3-7.1"/>',
  checkSmall: '<path d="m5 12 4 4L19 6"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  search: '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
  arrow: '<path d="M4 12h15M14 7l5 5-5 5"/>',
  download: '<path d="M12 3v12M7 10l5 5 5-5"/><path d="M4 19h16"/>',
  refresh: '<path d="M20 11a8 8 0 0 0-14.7-4L3 10"/><path d="M4 5v5h5"/><path d="M4 13a8 8 0 0 0 14.7 4L21 14"/><path d="M20 19v-5h-5"/>',
  play: '<path d="m8 5 11 7-11 7V5Z"/>',
  shield: '<path d="M12 3 5 6v5c0 4.2 2.9 7.6 7 9 4.1-1.4 7-4.8 7-9V6l-7-3Z"/><path d="m9 12 2 2 4-4"/>',
  lock: '<rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V8a4 4 0 0 1 8 0v2"/>',
  warning: '<path d="M12 4 3 20h18L12 4Z"/><path d="M12 9v5M12 17h.01"/>',
  info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
  book: '<path d="M4 5a3 3 0 0 1 3-2h5v18H7a3 3 0 0 1-3-3V5Z"/><path d="M20 5a3 3 0 0 0-3-2h-5v18h5a3 3 0 0 0 3-3V5Z"/>',
  spark: '<path d="m12 3 1.5 5.5L19 10l-5.5 1.5L12 17l-1.5-5.5L5 10l5.5-1.5L12 3Z"/><path d="m18 16 .7 2.3L21 19l-2.3.7L18 22l-.7-2.3L15 19l2.3-.7L18 16Z"/>',
  chart: '<path d="M4 20V10M10 20V4M16 20v-7M22 20H2"/>',
  building: '<path d="M4 21V5l8-2v18"/><path d="M12 8h8v13"/><path d="M7 8h2M7 12h2M7 16h2M15 12h2M15 16h2"/>',
  git: '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M6 8.5v3A2.5 2.5 0 0 0 8.5 14H12M18 8.5v3a2.5 2.5 0 0 1-2.5 2.5H12"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  target: '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3"/>',
  external: '<path d="M14 4h6v6"/><path d="m20 4-9 9"/><path d="M18 14v5H5V6h5"/>',
};

function icon(name, size = 18) {
  const glyph = ICONS[name] || ICONS.info;
  return `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${glyph}</svg>`;
}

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

const STAGES = [
  { id: 1, title: "项目启动", desc: "范围、数据请求、干系人", day: "Day 1–2" },
  { id: 2, title: "数据接入", desc: "系统地图、连接方式、授权", day: "Day 3–4" },
  { id: 3, title: "自动扫描", desc: "元数据、质量、敏感字段", day: "Day 4–6" },
  { id: 4, title: "问题分析", desc: "证据、影响、整改建议", day: "Day 6–8" },
  { id: 5, title: "报告交付", desc: "汇报版、验收、路线图", day: "Day 8–10" },
];

const SOURCES = [
  {
    id: "his",
    name: "HIS 医院信息系统",
    code: "HIS",
    domain: "临床",
    vendors: "东华医为、卫宁健康、创业慧康、东软等",
    access: "只读账号 / 视图",
    status: "已接入",
    owner: "信息中心 · 张工",
    tables: 186,
    keyData: "患者主索引、挂号、就诊、医嘱、收费、住院",
    typicalTables: ["PATIENT_MASTER", "VISIT", "ORDERS", "BILLING"],
    sensitive: "姓名、身份证号、手机号、家庭住址",
    validation: ["患者主索引重复", "就诊时间空洞", "费用与医嘱不一致"],
    note: "不同厂商表结构差异很大，优先通过只读账号或视图接入。",
  },
  {
    id: "emr",
    name: "EMR 电子病历",
    code: "EMR",
    domain: "临床",
    vendors: "东华、卫宁、嘉和、曼荼罗等",
    access: "数据库 / 视图 / 文档导出",
    status: "已接入",
    owner: "信息中心 · 李工",
    tables: 142,
    keyData: "入院记录、病程记录、出院小结、手术记录、会诊记录",
    typicalTables: ["INPATIENT_RECORD", "PROGRESS_NOTE", "DISCHARGE_SUMMARY", "OPERATION_RECORD"],
    sensitive: "病历全文、医师签名、诊断信息",
    validation: ["文本结构不完整", "诊断编码缺失", "手术记录时间空洞"],
    note: "长文本为主，先做结构化，不要一开始做复杂临床 NLP。",
  },
  {
    id: "lis",
    name: "LIS 检验系统",
    code: "LIS",
    domain: "检验",
    vendors: "瑞美、杏和、中联、科华等",
    access: "数据库 / HL7 / ASTM",
    status: "已接入",
    owner: "检验科 · 周工",
    tables: 96,
    keyData: "检验申请、标本、结果、参考区间、仪器",
    typicalTables: ["LAB_ORDER", "LAB_RESULT", "REFERENCE_RANGE"],
    sensitive: "患者标识、检验结果",
    validation: ["单位不一致", "参考区间缺失", "项目编码未归一"],
    note: "检验数据相对结构化，是体检包最容易出成果的域。",
  },
  {
    id: "pacs",
    name: "PACS / RIS 影像",
    code: "PACS",
    domain: "影像",
    vendors: "蓝网、岱嘉、联影、GE、西门子等",
    access: "DICOM / 数据库 / 报告导出",
    status: "需审批",
    owner: "影像科 · 陈工",
    tables: 38,
    keyData: "检查申请、检查报告、DICOM 索引",
    typicalTables: ["STUDY", "SERIES", "IMAGING_REPORT"],
    sensitive: "影像、报告、患者标识",
    validation: ["检查号关联缺失", "报告文本未结构化"],
    note: "第一阶段只接检查索引和报告文本，不碰像素级影像。",
  },
  {
    id: "hdr",
    name: "病案首页",
    code: "HDR",
    domain: "病案",
    vendors: "病案系统厂商 / 卫健委上报接口",
    access: "文件 / 接口",
    status: "已接入",
    owner: "病案室 · 刘老师",
    tables: 24,
    keyData: "诊断、手术、费用、质量指标",
    typicalTables: ["HDR_DIAGNOSIS", "HDR_OPERATION", "HDR_FEE"],
    sensitive: "患者标识、诊断、费用",
    validation: ["主要诊断缺失", "ICD 编码错误", "手术编码缺失"],
    note: "通常有现成上报文件，是体检包最快接入的高价值数据。",
  },
  {
    id: "billing",
    name: "医保结算",
    code: "YB",
    domain: "医保",
    vendors: "医保局接口 / 院端医保系统",
    access: "API / 文件",
    status: "需审批",
    owner: "医保办 · 赵老师",
    tables: 31,
    keyData: "结算清单、费用明细、DRG/DIP 分组",
    typicalTables: ["SETTLEMENT", "FEE_DETAIL", "DRG_GROUP"],
    sensitive: "患者标识、费用、诊断",
    validation: ["总费用与明细不一致", "DRG 编码缺失", "结算日期异常"],
    note: "离钱近，但接口审批和口径确认比技术接入更耗时。",
  },
  {
    id: "aims",
    name: "手术麻醉系统",
    code: "AIMS",
    domain: "临床",
    vendors: "麦迪斯顿、东华、联众等",
    access: "数据库",
    status: "待接入",
    owner: "麻醉科 · 何工",
    tables: 46,
    keyData: "手术记录、麻醉记录、术中事件",
    typicalTables: ["OPERATION", "ANESTHESIA", "ANESTHESIA_EVENT"],
    sensitive: "手术记录、麻醉记录",
    validation: ["手术开始/结束时间缺失", "麻醉事件时间不一致"],
    note: "手术时间、麻醉方式是专病队列的重要变量。",
  },
  {
    id: "path",
    name: "病理系统",
    code: "PATH",
    domain: "临床",
    vendors: "朗珈、麦克奥迪、江丰等",
    access: "文件 / 数据库",
    status: "待接入",
    owner: "病理科 · 孙老师",
    tables: 18,
    keyData: "病理报告、免疫组化、分子病理",
    typicalTables: ["PATH_REPORT", "IHC_RESULT", "MOLECULAR_RESULT"],
    sensitive: "病理报告、基因信息",
    validation: ["TNM 分期缺失", "免疫组化结果未结构化"],
    note: "第一阶段只抽取报告文本，不做病理图像分析。",
  },
  {
    id: "followup",
    name: "随访系统",
    code: "FU",
    domain: "科研",
    vendors: "专病系统 / 科研平台 / 自建表单",
    access: "API / 数据库",
    status: "待接入",
    owner: "科研处 · 王老师",
    tables: 22,
    keyData: "随访计划、随访记录、失访原因",
    typicalTables: ["FOLLOWUP_PLAN", "FOLLOWUP_VISIT"],
    sensitive: "患者标识、随访内容",
    validation: ["随访日期缺失", "失访未标记", "随访窗口超期"],
    note: "随访完整度决定专病队列能不能用，是第二阶段重点。",
  },
  {
    id: "pe",
    name: "体检系统",
    code: "PE",
    domain: "运营",
    vendors: "中联、东软、天方达等",
    access: "API / 文件",
    status: "待接入",
    owner: "体检中心 · 吴老师",
    tables: 29,
    keyData: "体检套餐、检查结果、总检建议",
    typicalTables: ["PE_PACKAGE", "PE_RESULT", "PE_SUMMARY"],
    sensitive: "患者标识、体检结果",
    validation: ["套餐与结果不匹配", "总检建议缺失"],
    note: "适合做区域健康管理，不是第一批核心系统。",
  },
  {
    id: "ecg",
    name: "心电系统",
    code: "ECG",
    domain: "影像",
    vendors: "GE、光电、理邦等",
    access: "PDF / 数据库",
    status: "待接入",
    owner: "心功能室 · 徐老师",
    tables: 12,
    keyData: "心电报告、诊断结论",
    typicalTables: ["ECG_REPORT"],
    sensitive: "心电报告",
    validation: ["报告结论未结构化", "检查号关联缺失"],
    note: "报告 PDF 为主，第一阶段可用文件导入。",
  },
  {
    id: "us",
    name: "超声系统",
    code: "US",
    domain: "影像",
    vendors: "蓝网、岱嘉、GE、飞利浦等",
    access: "文件 / 数据库",
    status: "待接入",
    owner: "超声科 · 高老师",
    tables: 14,
    keyData: "超声报告、测量值",
    typicalTables: ["US_REPORT"],
    sensitive: "超声报告",
    validation: ["报告文本未结构化", "测量值单位不一致"],
    note: "报告文本为主，不建议第一阶段做图像识别。",
  },
  {
    id: "endo",
    name: "内镜系统",
    code: "ENDO",
    domain: "影像",
    vendors: "奥林巴斯、富士、开立等",
    access: "文件 / 数据库",
    status: "待接入",
    owner: "消化内科 · 马老师",
    tables: 11,
    keyData: "内镜报告、图像索引",
    typicalTables: ["ENDO_REPORT"],
    sensitive: "内镜报告",
    validation: ["报告术语不统一", "病理关联缺失"],
    note: "和病理系统关联强，适合作为专病扩展。",
  },
  {
    id: "blood",
    name: "输血系统",
    code: "BLOOD",
    domain: "临床",
    vendors: "输血管理厂商",
    access: "数据库",
    status: "待接入",
    owner: "输血科 · 郑老师",
    tables: 17,
    keyData: "输血申请、配血、输注记录",
    typicalTables: ["BLOOD_REQUEST", "BLOOD_TRANSFUSION"],
    sensitive: "血型、输血记录",
    validation: ["输血记录不完整", "血型与检验结果不一致"],
    note: "高价值但范围窄，第一版可以不接。",
  },
  {
    id: "drug",
    name: "药品系统",
    code: "DRUG",
    domain: "临床",
    vendors: "药剂科系统 / HIS 子模块",
    access: "数据库",
    status: "待接入",
    owner: "药剂科 · 罗老师",
    tables: 34,
    keyData: "药品目录、医嘱、发药记录",
    typicalTables: ["DRUG_DICT", "DRUG_ORDER"],
    sensitive: "用药记录",
    validation: ["商品名/通用名混用", "剂量单位不一致"],
    note: "药品归一化是体检包的高频问题，值得单独做规则包。",
  },
  {
    id: "consumable",
    name: "耗材系统",
    code: "CONS",
    domain: "运营",
    vendors: "设备科/耗材管理系统",
    access: "数据库",
    status: "待接入",
    owner: "设备科 · 蒋工",
    tables: 21,
    keyData: "高值耗材、植入物、使用记录",
    typicalTables: ["CONSUMABLE_DICT", "CONSUMABLE_USE"],
    sensitive: "耗材使用记录",
    validation: ["高值耗材未关联手术", "编码未归一"],
    note: "更适合医院运营/DRG 场景，不是体检包第一批核心。",
  },
  {
    id: "nursing",
    name: "护理系统",
    code: "NUR",
    domain: "临床",
    vendors: "护理管理厂商 / 移动护理",
    access: "数据库",
    status: "待接入",
    owner: "护理部 · 韩老师",
    tables: 27,
    keyData: "护理记录、生命体征、评估量表",
    typicalTables: ["NURSING_RECORD", "VITAL_SIGNS"],
    sensitive: "护理记录、生命体征",
    validation: ["生命体征单位不一致", "评估量表缺失"],
    note: "生命体征是很多专病队列的基础变量。",
  },
  {
    id: "esb",
    name: "集成平台",
    code: "ESB",
    domain: "临床",
    vendors: "东华、卫宁、创业慧康、InterSystems 等",
    access: "HL7 v2 / FHIR",
    status: "需审批",
    owner: "信息中心 · 张工",
    tables: 45,
    keyData: "HL7 消息、患者事件、医嘱事件",
    typicalTables: ["HL7_MESSAGE", "PATIENT_EVENT"],
    sensitive: "消息中的患者标识与临床内容",
    validation: ["消息完整性", "事件时间不一致"],
    note: "如果有集成平台，优先走 HL7/FHIR，比直连业务库更稳。",
  },
];

const FINDINGS = [
  {
    id: "f1",
    title: "患者主索引重复",
    system: "HIS",
    domain: "临床",
    severity: "高",
    count: 1284,
    impact: "专病队列重复入组、随访错配、统计口径偏大",
    evidence: "同一身份证号关联 2 个患者 ID；同一手机号关联 3 个患者 ID。",
    recommendation: "先冻结自动合并，改为人工复核；用姓名 + 出生日期 + 身份证后四位建立候选队列。",
    owner: "信息中心 · 张工",
    status: "待分派",
  },
  {
    id: "f2",
    title: "主要诊断编码缺失",
    system: "病案首页",
    domain: "病案",
    severity: "高",
    count: 486,
    impact: "DRG 入组失败、医保拒付、病种统计缺失",
    evidence: "出院日期超过 7 天，主要诊断编码仍为空。",
    recommendation: "按出院日期生成待办；超过 7 天未编码自动提醒病案室。",
    owner: "病案室 · 刘老师",
    status: "待分派",
  },
  {
    id: "f3",
    title: "检验单位不一致",
    system: "LIS",
    domain: "检验",
    severity: "中",
    count: 233,
    impact: "跨院比较、科研分析、参考区间判断错误",
    evidence: "白细胞计数同时存在 10^9/L 和 /uL；血红蛋白存在 g/L 和 g/dL。",
    recommendation: "建立项目-单位映射表，历史数据按报告版本回刷。",
    owner: "检验科 · 周工",
    status: "待分派",
  },
  {
    id: "f4",
    title: "入院日期晚于出院日期",
    system: "EMR",
    domain: "临床",
    severity: "中",
    count: 12,
    impact: "住院天数计算错误、质控指标异常",
    evidence: "入院日期 2026-11-20，出院日期 2026-11-18。",
    recommendation: "采集端增加日期逻辑校验，异常记录退回病案室。",
    owner: "病案室 · 刘老师",
    status: "待分派",
  },
  {
    id: "f5",
    title: "病理 TNM 分期缺失",
    system: "病理",
    domain: "临床",
    severity: "高",
    count: 318,
    impact: "肿瘤分期分析缺失，专病队列可用性下降",
    evidence: "报告文本提到“未见淋巴结转移”，但 TNM 字段为空。",
    recommendation: "上线结构化病理模板；历史报告用规则/LLM 抽取 + 人工复核。",
    owner: "病理科 · 孙老师",
    status: "待分派",
  },
  {
    id: "f6",
    title: "药品名称未归一",
    system: "药品",
    domain: "临床",
    severity: "高",
    count: 642,
    impact: "用药分析、专病治疗线数、费用分析失真",
    evidence: "商品名、通用名、医保名并存，同一药品多个编码。",
    recommendation: "以通用名 + 规格 + 剂型建立主数据，商品名做别名映射。",
    owner: "药剂科 · 罗老师",
    status: "待分派",
  },
  {
    id: "f7",
    title: "手术记录时间空洞",
    system: "手术麻醉",
    domain: "临床",
    severity: "中",
    count: 74,
    impact: "手术时长、麻醉时长、术后并发症分析缺失",
    evidence: "手术开始/结束时间未回写，部分依赖护理记录补录。",
    recommendation: "从麻醉事件表抽取时间，缺失时以护理记录兜底并标记来源。",
    owner: "麻醉科 · 何工",
    status: "待分派",
  },
  {
    id: "f8",
    title: "随访日期缺失 / 失访未标记",
    system: "随访",
    domain: "科研",
    severity: "高",
    count: 1204,
    impact: "PFS/OS 不可计算，专病队列无法用于生存分析",
    evidence: "随访计划已到期，但随访日期为空，状态仍为“进行中”。",
    recommendation: "按随访窗口生成待办；超期未随访自动标记“失访”并记录原因。",
    owner: "科研处 · 王老师",
    status: "待分派",
  },
  {
    id: "f9",
    title: "敏感字段未脱敏",
    system: "HIS / EMR",
    domain: "合规",
    severity: "高",
    count: 12,
    impact: "患者隐私泄露、数据共享/科研导出合规风险",
    evidence: "姓名、身份证号、手机号、住址在测试导出中未应用脱敏策略。",
    recommendation: "上线统一脱敏策略；导出前执行合规门禁和审计。",
    owner: "信息中心 · 张工",
    status: "待分派",
  },
  {
    id: "f10",
    title: "医保总费用与明细不一致",
    system: "医保结算",
    domain: "医保",
    severity: "中",
    count: 86,
    impact: "DRG 成本分析失真、医保对账困难",
    evidence: "结算总费用与费用明细汇总相差超过 1 元。",
    recommendation: "建立总费用与明细的对账规则，异常结算单退回医保办。",
    owner: "医保办 · 赵老师",
    status: "待分派",
  },
  {
    id: "f11",
    title: "检查报告与检查号关联缺失",
    system: "PACS",
    domain: "影像",
    severity: "中",
    count: 42,
    impact: "影像报告无法回溯到检查，科研变量缺失",
    evidence: "报告表存在检查号，但检查索引表无对应记录。",
    recommendation: "以检查号 + 患者 ID 建立关联校验，缺失记录回查 PACS。",
    owner: "影像科 · 陈工",
    status: "待分派",
  },
  {
    id: "f12",
    title: "生命体征单位不一致",
    system: "护理",
    domain: "临床",
    severity: "低",
    count: 156,
    impact: "生命体征趋势分析、预警规则误判",
    evidence: "体温同时存在 ℃ 和 °F；体重存在 kg 和 g。",
    recommendation: "建立单位归一规则，采集端统一转换为标准单位。",
    owner: "护理部 · 韩老师",
    status: "待分派",
  },
];

const SCAN_TASKS = [
  { title: "元数据扫描", desc: "表、字段、主键、数据量、更新时间", done: "18 / 18 系统" },
  { title: "字段画像", desc: "空值率、枚举分布、长度、格式", done: "1,842 / 1,842 字段" },
  { title: "质量规则", desc: "完整性、唯一性、一致性、及时性", done: "20 / 20 条" },
  { title: "敏感字段识别", desc: "姓名、身份证、手机号、地址等", done: "2,416 / 2,416 字段" },
  { title: "标准映射建议", desc: "ICD-10、ICD-9-CM-3、LOINC", done: "4,286 / 4,286 条" },
];

const state = {
  stage: 2,
  scanProgress: 0,
  scanning: false,
  scanDone: false,
  sourceDomain: "全部",
  sourceQuery: "",
  findingFilter: "全部",
  reportSigned: false,
  drawer: null,
  modal: null,
  toastTimer: null,
  libraryQuery: "",
};

function sourceStatusBadge(status) {
  const map = { 已接入: "green", 待接入: "amber", 需审批: "blue", 异常: "red" };
  return `<span class="badge badge-${map[status] || "quiet"}">${esc(status)}</span>`;
}

function severityBadge(severity) {
  const map = { 高: "red", 中: "amber", 低: "quiet" };
  return `<span class="badge badge-${map[severity] || "quiet"}">${esc(severity)}</span>`;
}

function stageStatus(id) {
  if (id === state.stage) return "active";
  if (id < state.stage) {
    if (id === 3 && !state.scanDone) return "pending";
    return "done";
  }
  return "pending";
}

function renderStageNav() {
  return STAGES.map((stage) => {
    const status = stageStatus(stage.id);
    return `<button class="stage-item ${status === "active" ? "is-active" : ""} ${status === "done" ? "is-done" : ""}" data-action="go-stage" data-stage="${stage.id}">
      <span class="stage-num">${status === "done" ? icon("checkSmall", 11) : stage.id}</span>
      <span class="stage-copy"><span class="stage-title">${stage.title}</span><span class="stage-desc">${stage.desc}</span></span>
    </button>`;
  }).join("");
}

function stageHead(kicker, title, sub, actions = "") {
  return `<div class="stage-head"><div><p class="stage-kicker">${esc(kicker)}</p><h1 class="stage-heading">${esc(title)}</h1><p class="stage-sub">${sub}</p></div><div class="stage-actions">${actions}</div></div>`;
}

function summaryCard(label, value, foot) {
  return `<div class="stage-summary"><div class="label">${esc(label)}</div><div class="value">${value}</div><div class="foot">${foot}</div></div>`;
}

function checklistItem(title, desc, done = false) {
  return `<div class="checklist-item"><span class="checklist-box ${done ? "is-done" : ""}">${done ? icon("checkSmall", 11) : ""}</span><span class="checklist-main"><span class="checklist-title">${esc(title)}</span><span class="checklist-desc">${esc(desc)}</span></span></div>`;
}

function renderStage1() {
  const requests = [
    ["HIS", "患者主索引、就诊、诊断、费用", "只读账号 / 视图", "信息中心 · 张工", "已提供"],
    ["EMR", "入院记录、病程记录、出院小结", "只读账号 / 文档导出", "信息中心 · 李工", "已提供"],
    ["LIS", "检验申请、结果、参考区间", "只读账号 / HL7", "检验科 · 周工", "已提供"],
    ["病案首页", "诊断、手术、费用", "上报文件 / 接口", "病案室 · 刘老师", "已提供"],
    ["PACS", "检查索引、报告文本", "DICOM / 报告导出", "影像科 · 陈工", "待审批"],
    ["医保结算", "结算清单、费用明细", "API / 文件", "医保办 · 赵老师", "待审批"],
  ];
  return `
    ${stageHead("Day 1–2 · 项目启动", "先把范围、数据和人定清楚", "体检包不是“把全院数据都接进来”。第一周只碰 5 个核心系统、50–100 张核心表，先出结论，再扩范围。", `<button class="btn btn-secondary" data-action="open-data-library">${icon("book", 14)}数据源参考库</button><button class="btn btn-primary" data-action="go-stage" data-stage="2">进入数据接入 ${icon("arrow", 14)}</button>`)}

    <div class="stage-summary-grid">
      ${summaryCard("体检范围", "5 <small>个系统</small>", "HIS / EMR / LIS / 病案 / PACS")}
      ${summaryCard("数据请求", "12 <small>项</small>", "已提供 8 · 待审批 4")}
      ${summaryCard("关键干系人", "6 <small>人</small>", "信息中心、病案、检验、影像、医保")}
      ${summaryCard("启动会", "已完成", "2026-12-08 · 45 分钟")}
    </div>

    <div class="checkup-card" style="margin-top:12px">
      <div class="checkup-card-head"><h2 class="checkup-card-title">体检范围</h2><span class="card-meta">固定范围，避免蔓延</span></div>
      <div class="checkup-card-body">
        <div class="scope-chips">
          <span class="scope-chip"><strong>HIS</strong> 患者 / 就诊 / 费用</span>
          <span class="scope-chip"><strong>EMR</strong> 入院 / 病程 / 出院</span>
          <span class="scope-chip"><strong>LIS</strong> 申请 / 结果 / 参考区间</span>
          <span class="scope-chip"><strong>病案首页</strong> 诊断 / 手术 / 费用</span>
          <span class="scope-chip"><strong>PACS</strong> 检查索引 / 报告文本</span>
        </div>
        <div class="inline-note" style="margin-top:12px">${icon("info", 14)}第一版不接护理、输血、耗材、体检、心电、内镜等系统。不是它们不重要，而是体检包要先在 2 周内形成可汇报结论。</div>
      </div>
    </div>

    <div class="checkup-card">
      <div class="checkup-card-head"><h2 class="checkup-card-title">数据请求清单</h2><span class="card-meta">给信息中心的最小必要清单</span></div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>系统</th><th>数据内容</th><th>建议接入方式</th><th>责任人</th><th>状态</th></tr></thead>
          <tbody>${requests.map(([system, data, access, owner, status]) => `<tr><td><span class="cell-strong">${system}</span></td><td>${data}</td><td>${access}</td><td>${owner}</td><td>${status === "已提供" ? `<span class="badge badge-green">${status}</span>` : `<span class="badge badge-amber">${status}</span>`}</td></tr>`).join("")}</tbody>
        </table>
      </div>
    </div>

    <div class="grid-2-even" style="margin-top:12px">
      <div class="checkup-card">
        <div class="checkup-card-head"><h2 class="checkup-card-title">启动检查清单</h2><span class="card-meta">4 / 6 完成</span></div>
        <div class="checkup-card-body">
          <div class="checklist">
            ${checklistItem("明确体检范围和排除项", "5 个系统、50–100 张核心表、2 周交付", true)}
            ${checklistItem("指定项目负责人", "信息中心张工 + 我方交付负责人", true)}
            ${checklistItem("完成数据授权申请", "只读账号/文件导出，最小必要", true)}
            ${checklistItem("确认安全与保密协议", "数据处理协议、脱敏要求、审计要求", true)}
            ${checklistItem("确认报告汇报对象", "信息中心主任 + 分管院长", false)}
            ${checklistItem("预约报告评审会", "第 10 个工作日，45 分钟", false)}
          </div>
        </div>
      </div>
      <div class="checkup-card">
        <div class="checkup-card-head"><h2 class="checkup-card-title">项目风险</h2><span class="card-meta">提前暴露</span></div>
        <div class="checkup-card-body">
          <div class="checklist">
            ${checklistItem("PACS/医保接口审批可能超期", "先做 HIS/EMR/LIS/病案，PACS 后补", true)}
            ${checklistItem("HIS 厂商不配合开放账号", "改用视图/文件导出，不改接口", true)}
            ${checklistItem("数据质量比预期差", "报告先给结论和优先级，不承诺一次修完", true)}
            ${checklistItem("客户期望“顺便做专病”", "明确体检包边界，专病进入第二阶段", false)}
          </div>
        </div>
      </div>
    </div>
  `;
}

function filteredSources() {
  const query = state.sourceQuery.trim().toLowerCase();
  return SOURCES.filter((source) => {
    const matchesDomain = state.sourceDomain === "全部" || source.domain === state.sourceDomain;
    const matchesQuery = !query || `${source.name} ${source.code} ${source.keyData} ${source.vendors}`.toLowerCase().includes(query);
    return matchesDomain && matchesQuery;
  });
}

function sourceRows() {
  const sources = filteredSources();
  if (!sources.length) {
    return `<tr><td colspan="7"><div class="empty-state">没有匹配的数据源。试试清空筛选，或搜索“检验”“病案”。</div></td></tr>`;
  }
  return sources.map((source) => `<tr class="row-click" data-action="open-source" data-id="${source.id}">
    <td><div class="source-name-cell"><span class="source-icon">${icon("database", 14)}</span><span><span class="source-name">${esc(source.name)}</span><span class="source-code">${esc(source.code)}</span></span></div></td>
    <td>${esc(source.domain)}</td>
    <td>${esc(source.access)}</td>
    <td><span class="source-note">${esc(source.keyData)}</span></td>
    <td>${sourceStatusBadge(source.status)}</td>
    <td>${esc(source.owner)}</td>
  </tr>`).join("");
}

function renderStage2() {
  const connected = SOURCES.filter((source) => source.status === "已接入").length;
  const pending = SOURCES.filter((source) => source.status === "待接入").length;
  const approval = SOURCES.filter((source) => source.status === "需审批").length;
  const domains = ["全部", "临床", "检验", "影像", "病案", "医保", "运营", "科研"];
  return `
    ${stageHead("Day 3–4 · 数据接入", "先看清医院有哪些数据源，再谈接哪个", "这张地图不是“我们必须全接”，而是帮你判断：哪些系统有数据、通常怎么接、风险在哪里、第一版该接哪 5 个。", `<button class="btn btn-secondary" data-action="open-data-library">${icon("book", 14)}数据源参考库</button><button class="btn btn-primary" data-action="open-sample-pack">${icon("download", 14)}合成数据包</button>`)}

    <div class="stage-summary-grid">
      ${summaryCard("参考系统", "18 <small>个</small>", "覆盖临床 / 检验 / 影像 / 病案 / 医保")}
      ${summaryCard("已接入", `${connected} <small>个</small>`, "HIS / EMR / LIS / 病案首页")}
      ${summaryCard("待接入", `${pending} <small>个</small>`, "手术麻醉 / 病理 / 随访 / 药品等")}
      ${summaryCard("需审批", `${approval} <small>个</small>`, "PACS / 医保 / 集成平台")}
    </div>

    <div class="checkup-card" style="margin-top:12px">
      <div class="source-toolbar">
        <div class="source-domain-tabs" role="tablist" aria-label="数据源业务域">
          ${domains.map((domain) => `<button class="source-domain-tab ${state.sourceDomain === domain ? "is-active" : ""}" data-action="source-domain" data-value="${domain}" role="tab" aria-selected="${state.sourceDomain === domain}">${domain}</button>`).join("")}
        </div>
        <input class="input input-search source-search" type="search" placeholder="搜索系统、数据内容、厂商" value="${esc(state.sourceQuery)}" data-input="source-search" aria-label="搜索数据源">
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>系统</th><th>业务域</th><th>常见接入方式</th><th>典型数据内容</th><th>状态</th><th>院内负责人</th></tr></thead>
          <tbody id="sourceRows">${sourceRows()}</tbody>
        </table>
      </div>
    </div>

    <div class="checkup-card">
      <div class="checkup-card-head"><h2 class="checkup-card-title">数据接入现实：先走这四级阶梯</h2><span class="card-meta">不要一上来做接口改造</span></div>
      <div class="checkup-card-body">
        <div class="grid-2-even">
          <div class="checklist">
            ${checklistItem("1. 只读账号 / 视图", "最常见、最容易审批；不改业务库、不写数据", true)}
            ${checklistItem("2. 文件导出 / SFTP", "病案首页、结算清单、报表、PDF；适合批量场景", true)}
            ${checklistItem("3. HL7 / FHIR / API", "有集成平台时优先；比直连业务库更稳", false)}
            ${checklistItem("4. 厂商配合 / 定制视图", "最后手段；周期长、费用高，不建议第一版依赖", false)}
          </div>
          <div class="inline-note is-warn" style="align-self:start">${icon("warning", 14)}不做屏幕抓取/RPA，不绕过医院信息系统授权。纯软件连接器只走医院批准的只读账号、视图、文件和标准接口。</div>
        </div>
      </div>
    </div>
  `;
}

function scanUI() {
  const done = state.scanDone;
  const progress = done ? 100 : state.scanProgress;
  const score = done ? "78.6" : "—";
  const statusText = state.scanning ? "扫描中" : done ? "已完成" : "待开始";
  return `
    ${stageHead("Day 4–6 · 自动扫描", "用一轮扫描，把“感觉有问题”变成“有证据的问题”", "先扫元数据、字段画像、质量规则、敏感字段和标准映射。扫描结果不是最终报告，而是问题分析的输入。", `<button class="btn btn-secondary" data-action="open-sample-pack">${icon("download", 14)}合成数据包</button><button class="btn btn-primary" data-action="start-scan" ${state.scanning ? "disabled" : ""}>${icon("play", 14)}${state.scanning ? "扫描中…" : done ? "重新扫描" : "开始扫描"}</button>`)}

    <div class="scan-layout">
      <div class="scan-hero">
        <div class="scan-score-row">
          <div><div class="card-meta">综合质量得分</div><div class="scan-big-number" id="scanScore">${score}<small>${done ? "分" : ""}</small></div></div>
          <span class="scan-status" id="scanStatus">${statusText}</span>
        </div>
        <div class="scan-progress"><span id="scanProgressBar" style="width:${progress}%"></span></div>
        <div class="scan-meta"><span id="scanPercent">扫描进度 ${progress}%</span><span>18 个系统</span><span>1,842 个字段</span><span>20 条规则</span><span>2,416 个敏感字段</span></div>
        <div class="scan-task-list">
          ${SCAN_TASKS.map((task) => `<div class="scan-task"><span class="scan-task-icon">${done ? icon("checkSmall", 11) : icon("clock", 11)}</span><span><span class="scan-task-title">${task.title}</span><span class="scan-task-desc">${task.desc}</span></span><span class="scan-task-count">${done ? task.done : state.scanning ? "进行中" : "待开始"}</span></div>`).join("")}
        </div>
      </div>
      <div class="checkup-card" style="margin-top:0">
        <div class="checkup-card-head"><h2 class="checkup-card-title">这次扫描会回答什么</h2></div>
        <div class="checkup-card-body">
          <div class="checklist">
            ${checklistItem("数据够不够", "核心表、核心字段、空值率、更新频率", true)}
            ${checklistItem("数据准不准", "重复、缺失、日期逻辑、单位不一致", true)}
            ${checklistItem("数据能不能用", "标准映射、敏感字段、授权状态", true)}
            ${checklistItem("先修什么", "按业务影响排序，而不是按技术难度排序", true)}
          </div>
          <div class="inline-note" style="margin-top:12px">${icon("spark", 14)}合成数据包预置了 10 类已知问题。扫描应命中 10/10，用来验证规则是否真的能发现问题。</div>
        </div>
      </div>
    </div>

    <div class="stage-summary-grid" style="margin-top:12px">
      ${summaryCard("发现问题", done ? "42 <small>项</small>" : "—", "高 8 · 中 21 · 低 13")}
      ${summaryCard("涉及系统", done ? "6 <small>个</small>" : "—", "HIS / EMR / LIS / 病案 / 病理 / 随访")}
      ${summaryCard("合规风险", done ? "3 <small>类</small>" : "—", "敏感字段未脱敏、导出未审计")}
      ${summaryCard("扫描耗时", done ? "18 <small>分钟</small>" : "—", "合成数据包 · 1,842 字段")}
    </div>

    ${done ? `<div class="inline-note" style="margin-top:12px">${icon("check", 14)}扫描完成。下一步进入问题分析：把 42 项问题收敛成 5–8 条能汇报、能分派、能整改的重点。</div>` : ""}
  `;
}

function filteredFindings() {
  if (state.findingFilter === "全部") return FINDINGS;
  if (state.findingFilter === "高") return FINDINGS.filter((finding) => finding.severity === "高");
  if (state.findingFilter === "合规") return FINDINGS.filter((finding) => finding.domain === "合规");
  return FINDINGS.filter((finding) => finding.severity === "中");
}

function findingRows() {
  return filteredFindings().map((finding) => `<tr class="row-click" data-action="open-finding" data-id="${finding.id}">
    <td><span class="cell-strong">${esc(finding.title)}</span><div class="cell-sub">${esc(finding.evidence.slice(0, 44))}…</div></td>
    <td>${esc(finding.system)}</td>
    <td class="num-cell">${fmt(finding.count)}</td>
    <td><span class="source-note">${esc(finding.impact)}</span></td>
    <td>${esc(finding.owner)}</td>
    <td>${severityBadge(finding.severity)}</td>
  </tr>`).join("");
}

function renderStage4() {
  return `
    ${stageHead("Day 6–8 · 问题分析", "把 42 项问题，收敛成 5–8 条能汇报的重点", "问题分析不是列清单，而是回答：这个问题影响谁、证据是什么、先修哪个、谁负责、多久能复核。", `<button class="btn btn-secondary" data-action="toast" data-message="问题清单已导出（演示）">${icon("download", 14)}导出清单</button><button class="btn btn-primary" data-action="go-stage" data-stage="5">生成报告 ${icon("arrow", 14)}</button>`)}

    <div class="finding-summary">
      <div class="finding-summary-card"><div class="label">发现问题</div><div class="value">42</div><div class="card-meta">去重后 37</div></div>
      <div class="finding-summary-card"><div class="label">高风险</div><div class="value" style="color:var(--red)">8</div><div class="card-meta">需要院内拍板</div></div>
      <div class="finding-summary-card"><div class="label">涉及系统</div><div class="value">6</div><div class="card-meta">HIS / EMR / LIS / 病案 / 病理 / 随访</div></div>
      <div class="finding-summary-card"><div class="label">合规风险</div><div class="value">3</div><div class="card-meta">脱敏 / 导出 / 授权</div></div>
    </div>

    <div class="checkup-card">
      <div class="source-toolbar">
        <div class="source-domain-tabs" role="tablist" aria-label="问题等级">
          ${["全部", "高", "中", "合规"].map((filter) => `<button class="source-domain-tab ${state.findingFilter === filter ? "is-active" : ""}" data-action="finding-filter" data-value="${filter}" role="tab" aria-selected="${state.findingFilter === filter}">${filter}</button>`).join("")}
        </div>
        <span class="card-meta" style="margin-left:auto">共 ${filteredFindings().length} 条 · 点击查看证据和整改建议</span>
      </div>
      <div class="table-wrap">
        <table>
          <thead><tr><th>问题</th><th>系统</th><th>数量</th><th>业务影响</th><th>建议责任人</th><th>等级</th></tr></thead>
          <tbody id="findingRows">${findingRows()}</tbody>
        </table>
      </div>
    </div>

    <div class="inline-note is-warn" style="margin-top:12px">${icon("warning", 14)}报告里不要放 42 条问题。院长只需要知道：最影响业务的 5 条是什么、每条谁来修、先修哪个。完整清单放附录。</div>
  `;
}

function renderStage5() {
  const topFindings = FINDINGS.slice(0, 5);
  return `
    ${stageHead("Day 8–10 · 报告交付", "一份能进院长办公会的体检报告", "报告不是技术清单。它要回答：家底怎么样、最影响业务的问题是什么、先修哪三件事、谁来做、多长时间见效。", `<button class="btn btn-secondary" data-action="print-report">${icon("download", 14)}导出 PDF</button><button class="btn btn-primary" data-action="sign-report">${state.reportSigned ? "已交付" : "交付确认"}</button>`)}

    <div class="report-shell" id="report">
      <div class="report-cover">
        <div class="report-cover-top"><span>澄源 · 医院数据治理体检</span><span>演示报告 · 2026-12-19</span></div>
        <h2 class="report-title">鲁中医科大学附属医院<br>数据治理体检报告</h2>
        <div class="report-subtitle">资产地图 · 质量评估 · 合规风险 · 治理优先级建议</div>
        <div class="report-meta-grid">
          <div class="report-meta"><div class="label">体检周期</div><div class="value">2026-12-08 至 12-19</div></div>
          <div class="report-meta"><div class="label">覆盖范围</div><div class="value">5 个系统 / 50 张表</div></div>
          <div class="report-meta"><div class="label">综合质量得分</div><div class="value">78.6 / 100</div></div>
          <div class="report-meta"><div class="label">交付状态</div><div class="value">${state.reportSigned ? "已确认" : "待确认"}</div></div>
        </div>
      </div>

      <div class="report-section">
        <h3>一、执行摘要</h3>
        <div class="report-callout">医院已经具备较好的数据基础：HIS、EMR、LIS、病案首页均可接入，核心表覆盖率 91%。但数据“能接进来”不等于“能放心用”：患者主索引重复、主要诊断编码缺失、检验单位不一致，是目前最影响业务的三类问题。</div>
        <div class="report-two-col" style="margin-top:12px">
          <div><strong style="font-size:11px">先做三件事</strong><ul class="report-list"><li>患者主索引去重：先冻结自动合并，人工复核 1,284 条候选。</li><li>病案首页主要诊断补全：按出院日期生成待办，7 天内闭环。</li><li>检验单位归一：建立项目-单位映射，先覆盖 12 个高频项目。</li></ul></div>
          <div><strong style="font-size:11px">预期效果</strong><ul class="report-list"><li>专病队列重复入组显著下降。</li><li>DRG 入组失败和医保拒付风险下降。</li><li>为后续科研数据集/AI 应用提供可信底座。</li></ul></div>
        </div>
      </div>

      <div class="report-section">
        <h3>二、数据资产概览</h3>
        <table>
          <thead><tr><th>业务域</th><th>系统数</th><th>核心表</th><th>字段数</th><th>已接入</th><th>主要问题</th></tr></thead>
          <tbody>
            <tr><td>临床</td><td>4</td><td>28</td><td>1,024</td><td>3</td><td>主索引重复、手术时间空洞</td></tr>
            <tr><td>检验</td><td>1</td><td>8</td><td>286</td><td>1</td><td>单位不一致、参考区间缺失</td></tr>
            <tr><td>病案</td><td>1</td><td>6</td><td>142</td><td>1</td><td>主要诊断编码缺失</td></tr>
            <tr><td>影像</td><td>1</td><td>4</td><td>96</td><td>0</td><td>检查报告关联缺失</td></tr>
            <tr><td>医保</td><td>1</td><td>4</td><td>168</td><td>0</td><td>总费用与明细不一致</td></tr>
          </tbody>
        </table>
        <p style="margin-top:9px;color:var(--ink-3);font-size:9px">说明：表名、字段名为示意，实际以医院系统为准；第一版只统计核心表。</p>
      </div>

      <div class="report-section">
        <h3>三、质量评估</h3>
        <div class="report-two-col">
          <div>
            <div class="bar-list">
              <div class="bar-row"><span class="bar-name">完整性</span><div class="bar-track"><div class="bar-fill" style="width:82%"></div></div><span class="bar-value">82.0</span></div>
              <div class="bar-row"><span class="bar-name">准确性</span><div class="bar-track"><div class="bar-fill" style="width:76%"></div></div><span class="bar-value">76.0</span></div>
              <div class="bar-row"><span class="bar-name">一致性</span><div class="bar-track"><div class="bar-fill" style="width:71%"></div></div><span class="bar-value">71.0</span></div>
              <div class="bar-row"><span class="bar-name">及时性</span><div class="bar-track"><div class="bar-fill" style="width:88%"></div></div><span class="bar-value">88.0</span></div>
              <div class="bar-row"><span class="bar-name">唯一性</span><div class="bar-track"><div class="bar-fill" style="width:64%"></div></div><span class="bar-value">64.0</span></div>
            </div>
          </div>
          <div class="report-callout">唯一性和一致性是最大短板。它们不一定影响“系统能不能跑”，但会直接影响“专病队列能不能用、DRG 能不能入组、科研结论可不可信”。</div>
        </div>
      </div>

      <div class="report-section">
        <h3>四、优先整改的 5 个问题</h3>
        <table>
          <thead><tr><th>问题</th><th>系统</th><th>数量</th><th>业务影响</th><th>建议责任人</th></tr></thead>
          <tbody>${topFindings.map((finding) => `<tr><td><strong>${esc(finding.title)}</strong></td><td>${esc(finding.system)}</td><td>${fmt(finding.count)}</td><td>${esc(finding.impact)}</td><td>${esc(finding.owner)}</td></tr>`).join("")}</tbody>
        </table>
      </div>

      <div class="report-section">
        <h3>五、合规风险</h3>
        <div class="report-two-col">
          <div><ul class="report-list"><li>姓名、身份证号、手机号、住址存在未脱敏导出场景。</li><li>科研数据导出缺少统一审批和审计记录。</li><li>病理、基因等 L4 高敏数据未完成分级标注。</li></ul></div>
          <div class="report-callout">建议先上线统一脱敏策略和导出审计，再开放科研/AI 使用。合规不是报告附录，是数据能不能被使用的前置条件。</div>
        </div>
      </div>

      <div class="report-section">
        <h3>六、30 / 60 / 90 天治理路线图</h3>
        <table>
          <thead><tr><th>阶段</th><th>重点</th><th>交付物</th><th>责任方</th></tr></thead>
          <tbody>
            <tr><td>0–30 天</td><td>主索引去重、主要诊断补全、检验单位归一</td><td>问题闭环清单、规则复核报告</td><td>信息中心 + 病案 + 检验</td></tr>
            <tr><td>31–60 天</td><td>药品归一、病理 TNM 结构化、随访补全</td><td>药品主数据、病理模板、随访规则</td><td>药剂 + 病理 + 科研</td></tr>
            <tr><td>61–90 天</td><td>专病数据集、科研队列、数据服务目录</td><td>数据集 v1.0、数据说明书、服务目录</td><td>信息中心 + 科研处</td></tr>
          </tbody>
        </table>
      </div>

      <div class="report-sign">
        <div>医院确认：____________________<br><span style="font-size:9px">信息中心 / 分管院长</span></div>
        <div>交付方：澄源（演示）<br><span style="font-size:9px">项目负责人 / 日期</span></div>
      </div>
    </div>

    ${state.reportSigned ? `<div class="inline-note" style="margin-top:12px">${icon("check", 14)}报告已确认交付。下一步可以进入平台建设、规则包或专病数据集。</div>` : ""}
  `;
}

function renderAside() {
  const aside = document.getElementById("checkupAside");
  if (!aside) return;
  if (state.stage === 1) {
    aside.innerHTML = `
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">项目信息</h2></div><div class="checkup-card-body">
        <div class="aside-label">医院</div><div class="aside-value">鲁中医科大学附属医院</div>
        <div class="aside-label" style="margin-top:10px">体检周期</div><div class="aside-value">2026-12-08 至 12-19</div>
        <div class="aside-label" style="margin-top:10px">项目负责人</div><div class="aside-value">信息中心 · 张工 / 澄源交付负责人</div>
      </div></div>
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">边界</h2></div><div class="checkup-card-body"><div class="aside-list">
        <div class="aside-item">${icon("checkSmall", 13)}只做 5 个系统、50–100 张核心表</div>
        <div class="aside-item">${icon("checkSmall", 13)}不做接口改造、不做专病队列</div>
        <div class="aside-item">${icon("checkSmall", 13)}2 周出报告，费用可抵扣后续平台</div>
      </div></div></div>`;
    return;
  }
  if (state.stage === 2) {
    aside.innerHTML = `
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">接入现实</h2></div><div class="checkup-card-body"><div class="aside-list">
        <div class="aside-item">${icon("lock", 13)}优先只读账号/视图，不改业务库</div>
        <div class="aside-item">${icon("file", 13)}不能开库就用文件导出/SFTP</div>
        <div class="aside-item">${icon("plug", 13)}有集成平台就走 HL7/FHIR</div>
        <div class="aside-item">${icon("warning", 13)}不做屏幕抓取/RPA</div>
      </div></div></div>
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">验证模式</h2></div><div class="checkup-card-body">
        <div class="aside-label">当前</div><div class="aside-value">合成数据包（已启用）</div>
        <div class="aside-label" style="margin-top:8px">可选</div><div class="aside-value">公开样例 / 医院只读（待接入）</div>
        <button class="btn btn-secondary btn-sm" style="width:100%;margin-top:10px" data-action="open-sample-pack">查看数据包</button>
      </div></div>
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">安全边界</h2></div><div class="checkup-card-body"><div class="aside-item">${icon("shield", 13)}最小必要、脱敏、审计、院内闭环。真实项目需数据处理协议和医院授权。</div></div></div>`;
    return;
  }
  if (state.stage === 3) {
    aside.innerHTML = `
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">扫描范围</h2></div><div class="checkup-card-body"><div class="aside-list">
        <div class="aside-item">${icon("database", 13)}18 个参考系统，实际接入 5 个</div>
        <div class="aside-item">${icon("file", 13)}50 张核心表、1,842 个字段</div>
        <div class="aside-item">${icon("check", 13)}20 条质量规则、6 类敏感字段</div>
      </div></div></div>
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">预期结果</h2></div><div class="checkup-card-body"><div class="aside-item">${icon("spark", 13)}合成数据包预置 10 类问题，扫描应命中 10/10。</div></div></div>`;
    return;
  }
  if (state.stage === 4) {
    aside.innerHTML = `
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">问题分布</h2></div><div class="checkup-card-body"><div class="bar-list">
        <div class="bar-row"><span class="bar-name">临床</span><div class="bar-track"><div class="bar-fill" style="width:82%"></div></div><span class="bar-value">18</span></div>
        <div class="bar-row"><span class="bar-name">病案</span><div class="bar-track"><div class="bar-fill" style="width:52%"></div></div><span class="bar-value">8</span></div>
        <div class="bar-row"><span class="bar-name">检验</span><div class="bar-track"><div class="bar-fill" style="width:36%"></div></div><span class="bar-value">6</span></div>
        <div class="bar-row"><span class="bar-name">合规</span><div class="bar-track"><div class="bar-fill" style="width:26%"></div></div><span class="bar-value">5</span></div>
        <div class="bar-row"><span class="bar-name">科研</span><div class="bar-track"><div class="bar-fill" style="width:22%"></div></div><span class="bar-value">5</span></div>
      </div></div></div>
      <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">报告口径</h2></div><div class="checkup-card-body"><div class="aside-item">${icon("info", 13)}正文只放 5–8 条重点问题，完整 42 条放附录。</div></div></div>`;
    return;
  }
  aside.innerHTML = `
    <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">交付清单</h2><span class="card-meta">7 / 12</span></div><div class="checkup-card-body"><div class="checklist">
      ${checklistItem("资产地图", "已生成", true)}
      ${checklistItem("质量问题清单", "已生成", true)}
      ${checklistItem("合规风险清单", "已生成", true)}
      ${checklistItem("治理优先级建议", "已生成", true)}
      ${checklistItem("院长汇报版报告", state.reportSigned ? "已确认" : "待确认", state.reportSigned)}
    </div></div></div>
    <div class="card"><div class="checkup-card-head"><h2 class="checkup-card-title">验收标准</h2></div><div class="checkup-card-body"><div class="aside-list">
      <div class="aside-item">${icon("checkSmall", 13)}客户能看懂资产地图</div>
      <div class="aside-item">${icon("checkSmall", 13)}客户认可 5 条优先问题</div>
      <div class="aside-item">${icon("checkSmall", 13)}客户愿意指定责任人</div>
    </div></div></div>`;
}

function renderSourceDrawer(source) {
  return `
    <div class="drawer-overlay" data-action="close-drawer"></div>
    <aside class="drawer" role="dialog" aria-modal="true" aria-label="${esc(source.name)} 数据源详情">
      <div class="drawer-head">
        <div>
          <h2 class="drawer-title">${esc(source.name)}</h2>
          <div class="drawer-sub">${esc(source.code)} · ${esc(source.domain)}</div>
          <div class="dataset-meta">${sourceStatusBadge(source.status)}<span class="badge badge-quiet">${esc(source.access)}</span></div>
        </div>
        <button class="icon-btn" data-action="close-drawer" aria-label="关闭">${icon("close", 18)}</button>
      </div>
      <div class="drawer-body">
        <div class="kv-grid">
          <div class="kv"><span>常见厂商/形态</span><span>${esc(source.vendors)}</span></div>
          <div class="kv"><span>院内负责人</span><span>${esc(source.owner)}</span></div>
          <div class="kv"><span>参考表数</span><span>${fmt(source.tables)}</span></div>
          <div class="kv"><span>接入状态</span><span>${esc(source.status)}</span></div>
        </div>
        <div class="card" style="margin-top:14px">
          <div class="card-head"><h3 class="card-title">典型数据内容</h3></div>
          <div class="card-body"><p style="margin:0;color:var(--ink-2);font-size:12px;line-height:1.8">${esc(source.keyData)}</p></div>
        </div>
        <div class="card" style="margin-top:10px">
          <div class="card-head"><h3 class="card-title">典型表/对象</h3><span class="card-meta">示意名，实际以医院为准</span></div>
          <div class="card-body"><div class="scope-chips">${source.typicalTables.map((table) => `<span class="scope-chip">${esc(table)}</span>`).join("")}</div></div>
        </div>
        <div class="card" style="margin-top:10px">
          <div class="card-head"><h3 class="card-title">敏感字段</h3></div>
          <div class="card-body"><p style="margin:0;color:var(--ink-2);font-size:12px;line-height:1.8">${esc(source.sensitive)}</p></div>
        </div>
        <div class="card" style="margin-top:10px">
          <div class="card-head"><h3 class="card-title">体检重点</h3></div>
          <div class="card-body"><div class="checklist">${source.validation.map((item) => checklistItem(item, "扫描时优先验证", true)).join("")}</div></div>
        </div>
        <div class="inline-note is-warn" style="margin-top:12px">${icon("warning", 14)}${esc(source.note)}</div>
      </div>
      <div class="drawer-foot">
        <button class="btn btn-secondary" data-action="toast" data-message="已打开合成样例（演示）">${icon("file", 14)}查看合成样例</button>
        ${source.status !== "已接入" ? `<button class="btn btn-primary" data-action="mark-source-connected" data-id="${source.id}">${icon("check", 14)}标记为已接入</button>` : `<span class="badge badge-green">已接入</span>`}
      </div>
    </aside>
  `;
}

function renderFindingDrawer(finding) {
  return `
    <div class="drawer-overlay" data-action="close-drawer"></div>
    <aside class="drawer" role="dialog" aria-modal="true" aria-label="${esc(finding.title)} 问题详情">
      <div class="drawer-head">
        <div>
          <h2 class="drawer-title">${esc(finding.title)}</h2>
          <div class="drawer-sub">${esc(finding.system)} · ${esc(finding.domain)} · ${fmt(finding.count)} 条</div>
          <div class="dataset-meta">${severityBadge(finding.severity)}<span class="badge badge-quiet">${esc(finding.status)}</span></div>
        </div>
        <button class="icon-btn" data-action="close-drawer" aria-label="关闭">${icon("close", 18)}</button>
      </div>
      <div class="drawer-body">
        <div class="finding-evidence"><strong>业务影响：</strong>${esc(finding.impact)}</div>
        <div class="card" style="margin-top:12px">
          <div class="card-head"><h3 class="card-title">证据</h3><span class="card-meta">已脱敏</span></div>
          <div class="card-body"><div class="sample-note">${esc(finding.evidence)}</div></div>
        </div>
        <div class="card" style="margin-top:10px">
          <div class="card-head"><h3 class="card-title">整改建议</h3></div>
          <div class="card-body"><p style="margin:0;color:var(--ink-2);font-size:12px;line-height:1.8">${esc(finding.recommendation)}</p></div>
        </div>
        <div class="kv-grid" style="margin-top:12px">
          <div class="kv"><span>建议责任人</span><span>${esc(finding.owner)}</span></div>
          <div class="kv"><span>建议优先级</span><span>${esc(finding.severity)}</span></div>
          <div class="kv"><span>复核方式</span><span>规则重跑 + 抽样</span></div>
          <div class="kv"><span>建议时限</span><span>${finding.severity === "高" ? "7 天" : "14 天"}</span></div>
        </div>
        <div class="inline-note" style="margin-top:12px">${icon("link", 14)}报告里保留证据链接：可以回到原始表、字段、样例和扫描规则。</div>
      </div>
      <div class="drawer-foot">
        <button class="btn btn-secondary" data-action="toast" data-message="已加入报告附录（演示）">${icon("file", 14)}加入报告</button>
        <button class="btn btn-primary" data-action="toast" data-message="整改任务已创建并分派（演示）">${icon("check", 14)}创建整改任务</button>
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
  if (state.drawer.type === "source") {
    const source = SOURCES.find((item) => item.id === state.drawer.id);
    root.innerHTML = source ? renderSourceDrawer(source) : "";
  } else if (state.drawer.type === "finding") {
    const finding = FINDINGS.find((item) => item.id === state.drawer.id);
    root.innerHTML = finding ? renderFindingDrawer(finding) : "";
  }
}

function libraryList() {
  const query = state.libraryQuery.trim().toLowerCase();
  const sources = SOURCES.filter((source) => !query || `${source.name} ${source.code} ${source.keyData} ${source.vendors}`.toLowerCase().includes(query));
  return sources.map((source) => `<button class="library-item" data-action="library-source" data-id="${source.id}">
    <span class="library-item-icon">${icon("database", 14)}</span>
    <span class="library-item-main"><span class="library-item-title">${esc(source.name)}</span><span class="library-item-sub">${esc(source.keyData)} · ${esc(source.access)}</span></span>
    ${sourceStatusBadge(source.status)}
  </button>`).join("");
}

function renderSamplePackModal() {
  const files = [
    ["hospital_demo.db", "SQLite 演示库，可直接作为只读数据源连接", "数据库"],
    ["csv/patient_master.csv", "患者主索引，含重复患者/缺失手机号", "HIS"],
    ["csv/visit.csv", "就诊记录，含出院早于入院/出院日期缺失", "HIS"],
    ["csv/progress_note.csv", "病程记录，含否定、家族史、时间信息", "EMR"],
    ["csv/lab_result.csv", "检验结果，含单位不一致/参考区间缺失", "LIS"],
    ["csv/hdr_diagnosis.csv", "病案首页诊断，含主要诊断缺失/编码异常", "病案"],
    ["csv/billing_settlement.csv", "医保结算，含 DRG 缺失/总费用不一致", "医保"],
    ["csv/path_report.csv", "病理报告，含 TNM 缺失/自由文本", "病理"],
    ["csv/followup_visit.csv", "随访记录，含失访/日期缺失", "随访"],
  ];
  return `<section class="modal is-wide" role="dialog" aria-modal="true" aria-label="合成数据包">
    <div class="modal-head"><div><h2 class="modal-title">合成数据包</h2><div class="modal-sub">按常见医院系统结构造数，用于验证连接、扫描、规则和报告</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
    <div class="modal-body">
      <div class="inline-note">${icon("shield", 14)}全部为合成数据，不含真实患者信息。预置 10 类已知问题，扫描应命中 10/10；身份证号、病历号均为示例格式。</div>
      <div class="grid-2-even" style="margin-top:12px">
        <div class="card" style="margin-top:0"><div class="card-head"><h3 class="card-title">验证模式</h3></div><div class="card-body"><div class="checklist">
          ${checklistItem("合成数据包", "1 个 SQLite 库 + 11 张 CSV，可离线验证", true)}
          ${checklistItem("公开样例", "MIMIC-IV / Synthea / OpenMRS 等公开数据", false)}
          ${checklistItem("医院只读试用", "Design Partner 提供脱敏样本", false)}
        </div></div></div>
        <div class="card" style="margin-top:0"><div class="card-head"><h3 class="card-title">怎么用</h3></div><div class="card-body"><div class="checklist">
          ${checklistItem("1. 连接 SQLite/CSV", "验证连接器、元数据扫描", true)}
          ${checklistItem("2. 跑 20 条规则", "验证问题命中率", true)}
          ${checklistItem("3. 生成报告", "验证报告结构和可读性", true)}
        </div></div></div>
      </div>
      <div class="checkup-card" style="margin-top:12px">
        <div class="checkup-card-head"><h2 class="checkup-card-title">数据文件</h2><a class="btn btn-ghost btn-sm" href="../sample-data/README.md" target="_blank">${icon("book", 13)}数据说明</a></div>
        <div class="card-body">
          <div class="sample-list">
            ${files.map(([file, desc, type]) => `<div class="sample-row"><div><div class="sample-file">${esc(file)}</div><div class="sample-desc">${esc(desc)}</div></div><span class="badge badge-quiet">${esc(type)}</span><a class="btn btn-ghost btn-sm" href="../sample-data/${file}" download>${icon("download", 13)}下载</a></div>`).join("")}
          </div>
        </div>
      </div>
      <div class="inline-note is-warn" style="margin-top:12px">${icon("warning", 14)}SQLite 演示库用于验证连接和扫描逻辑，不代表真实医院表结构。真实项目仍需按医院系统做字段映射和授权。</div>
    </div>
    <div class="modal-foot"><span class="left">建议先用 SQLite 库跑通，再切换 CSV/真实只读库</span><button class="btn btn-secondary" data-action="close-modal">关闭</button><button class="btn btn-primary" data-action="toast" data-message="SQLite 连接串已复制（演示）">复制连接串</button></div>
  </section>`;
}

function renderLibraryModal() {
  return `<section class="modal is-wide" role="dialog" aria-modal="true" aria-label="医院数据源参考库">
    <div class="modal-head"><div><h2 class="modal-title">医院数据源参考库</h2><div class="modal-sub">18 个常见系统 · 数据内容 · 接入方式 · 体检重点</div></div><button class="icon-btn" data-action="close-modal" aria-label="关闭">${icon("close", 18)}</button></div>
    <div class="modal-body">
      <input class="input input-search" style="width:100%" type="search" placeholder="搜索系统、数据内容、厂商" value="${esc(state.libraryQuery)}" data-input="library-search" aria-label="搜索数据源参考库">
      <div class="library-list" id="libraryList" style="margin-top:12px">${libraryList()}</div>
    </div>
    <div class="modal-foot"><span class="left">表名为示意，实际以医院系统为准</span><button class="btn btn-secondary" data-action="close-modal">关闭</button></div>
  </section>`;
}

function renderModal() {
  const root = document.getElementById("modalRoot");
  if (!state.modal) {
    root.innerHTML = "";
    return;
  }
  if (state.modal.type === "sample-pack") {
    root.innerHTML = `<div class="modal-overlay" data-action="close-modal"></div>${renderSamplePackModal()}`;
  } else if (state.modal.type === "data-library") {
    root.innerHTML = `<div class="modal-overlay" data-action="close-modal"></div>${renderLibraryModal()}`;
  }
}

function currentStageContent() {
  if (state.stage === 1) return renderStage1();
  if (state.stage === 2) return renderStage2();
  if (state.stage === 3) return scanUI();
  if (state.stage === 4) return renderStage4();
  return renderStage5();
}

function render() {
  document.getElementById("stageNav").innerHTML = renderStageNav();
  document.getElementById("checkupView").innerHTML = currentStageContent();
  renderAside();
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

function updateScanUI() {
  const progress = Math.round(state.scanProgress);
  const bar = document.getElementById("scanProgressBar");
  const percent = document.getElementById("scanPercent");
  const status = document.getElementById("scanStatus");
  if (bar) bar.style.width = `${progress}%`;
  if (percent) percent.textContent = `扫描进度 ${progress}%`;
  if (status && state.scanning) status.textContent = "扫描中";
}

function startScan() {
  if (state.scanning) return;
  state.scanning = true;
  state.scanDone = false;
  state.scanProgress = 0;
  render();
  const timer = window.setInterval(() => {
    state.scanProgress = Math.min(100, state.scanProgress + 3 + Math.random() * 4);
    updateScanUI();
    if (state.scanProgress >= 100) {
      window.clearInterval(timer);
      state.scanning = false;
      state.scanDone = true;
      render();
      showToast("扫描完成：命中 10 类预置问题，共 42 项（演示）");
    }
  }, 110);
}

document.addEventListener("click", (event) => {
  const element = event.target.closest("[data-action]");
  if (!element) return;
  event.preventDefault();
  const action = element.dataset.action;
  const id = element.dataset.id;
  if (action === "go-stage") {
    state.stage = Number(element.dataset.stage);
    state.drawer = null;
    state.modal = null;
    render();
    window.scrollTo({ top: 0, behavior: "auto" });
  } else if (action === "source-domain") {
    state.sourceDomain = element.dataset.value;
    render();
  } else if (action === "finding-filter") {
    state.findingFilter = element.dataset.value;
    render();
  } else if (action === "open-source") {
    state.drawer = { type: "source", id };
    renderDrawer();
  } else if (action === "open-finding") {
    state.drawer = { type: "finding", id };
    renderDrawer();
  } else if (action === "close-drawer") {
    state.drawer = null;
    renderDrawer();
  } else if (action === "open-sample-pack") {
    state.modal = { type: "sample-pack" };
    renderModal();
  } else if (action === "open-data-library") {
    state.libraryQuery = "";
    state.modal = { type: "data-library" };
    renderModal();
  } else if (action === "close-modal") {
    state.modal = null;
    renderModal();
  } else if (action === "library-source") {
    state.modal = null;
    state.drawer = { type: "source", id };
    renderModal();
    renderDrawer();
  } else if (action === "mark-source-connected") {
    const source = SOURCES.find((item) => item.id === id);
    if (source) source.status = "已接入";
    state.drawer = null;
    renderDrawer();
    render();
    showToast("已标记为已接入（演示）");
  } else if (action === "start-scan") {
    startScan();
  } else if (action === "print-report") {
    window.print();
  } else if (action === "sign-report") {
    state.reportSigned = true;
    render();
    showToast("报告已确认交付（演示）");
  } else if (action === "toast") {
    showToast(element.dataset.message || "已执行（演示）");
  }
});

document.addEventListener("input", (event) => {
  if (event.target.matches('[data-input="source-search"]')) {
    state.sourceQuery = event.target.value;
    const rows = document.getElementById("sourceRows");
    if (rows) rows.innerHTML = sourceRows();
  }
  if (event.target.matches('[data-input="library-search"]')) {
    state.libraryQuery = event.target.value;
    const list = document.getElementById("libraryList");
    if (list) list.innerHTML = libraryList();
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    if (state.modal) {
      state.modal = null;
      renderModal();
    } else if (state.drawer) {
      state.drawer = null;
      renderDrawer();
    }
  }
});

render();
