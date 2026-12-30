# Contributing · 参与贡献

English and Chinese are welcome. Try [Lantern Arcade](docs/install.md#sample-project) or [open an issue](https://github.com/Epiphany1234564/SetScope/issues/new/choose). Include the engine build, platform, capture mode, loaded scope, profile and a minimal reproduction. For misleading recommendations, explain the artistic intention and what you measured. Do not post production reports or proprietary assets.

1. Fork the repository and make a focused branch. For new rules, discuss the metric, source API, unknown case and false positives first.
2. Keep engine access out of the offline modules. Give a rule a stable ID, English and Chinese guidance, an explicit threshold and tests at and beyond its boundary. Record compatibility changes.
3. Run the checks below from the root. Supply your own browser and editor paths. The first two commands need no installed packages. Run both engine modes when changing capture or selection.
4. For panel changes, [build and test the ZIP](docs/plugin.md) in a separate project. Include the engine version and report any skipped assertions. Confirm the plugin loads without manually enabling its dependencies.
5. Open a PR that explains what you observed, what changed, what you tested and anything unverified. Submit only material you have the right to contribute under MIT. Review AI-assisted work and state how it was verified.

```sh
python -m unittest discover -s tests -v
python -m setscope examples/after.json --baseline examples/before.json --profile profiles/arcade.json
python tools/check_report.py /path/to/chrome
python tools/run_sample.py /path/to/UnrealEditor
python tools/run_sample.py /path/to/UnrealEditor --editor
```

欢迎用中文反馈。请写明引擎版本、平台、扫描范围、预算和最小复现过程。误报请附创作意图与实测依据，避免上传商业项目报告或资产。新增规则要有稳定编号、中英文建议、阈值边界和缺失值测试。采集改动需复测无界面与完整编辑器两种模式。PR 中如实写明测试范围与未验证项。仅提交你有权以 MIT 许可贡献的内容。

Please keep discussions specific, respectful and focused on the work. Report private issues as described in [SECURITY.md](SECURITY.md).
