# 模拟 SFTP 目录

真实医院 SFTP 常见结构：

```text
/interface/his/out/20261101/patient_master.csv
/interface/emr/out/20261101/progress_note.csv
/interface/lis/out/20261101/lab_result.csv
/interface/hdr/out/20261101/hdr_homepage.csv
/interface/insurance/out/20261101/billing_settlement.csv
```

本目录中的 `sftp/{系统}/2026-11/` 用于模拟按系统和月份分目录的导出方式。

## 真实接入注意

- 确认 SFTP 主机、端口、账号、密钥/密码、白名单和登录时段。
- 确认目录是“院方推送”还是“我们拉取”，以及失败重试和文件锁约定。
- 确认文件命名规则、到达时间、增量/全量、控制文件和 `.done` 标记。
- 同一文件可能被重复推送；必须按业务键去重，不能按文件名判断新数据。
- 不要在 SFTP 上直接打开正在写入的文件；先看 `.done` 或临时后缀。
- 账号只授予目标目录只读权限；禁止使用个人账号。
