# 20-20-20 Eye Strain Widget

A lightweight Windows desktop widget to reduce eye strain using the 20-20-20 rule.

## Features
- Floating corner widget
- Drag & snap positioning
- Work/Break timer
- Auto cycle
- Sound + notifications
- Startup integration
- Minimal CPU usage

## Run
```powershell
python src\20_20_20_eye_widget.py
```

## Build EXE
```powershell
python -m pip install pyinstaller
python -m PyInstaller --noconsole src\20_20_20_eye_widget.py
```
## 📄 Focus Chart Generation

### Scripts
```text
src/
├── basic_eye_focus_chart.py
└── calibrated_eye_focus_chart.py
```

### Output
```text
charts/
├── basic_eye_focus_chart_A3.pdf
└── calibrated_eye_focus_chart_A3_6m.pdf
```

### Generate
```powershell
python src\basic_eye_focus_chart.py
python src\calibrated_eye_focus_chart.py
```

### Notes
- Print at 100% scale
- Calibrated chart assumes ~6 m distance

## Structure
```
20-20-20_eye_strain/
├── README.md
├── docs/
│   └── DEVELOPER_SPEC.md
└── src/
    └── 20_20_20_eye_widget.py
    └── basic_eye_focus_chart.py
    └── calibrated_eye_focus_chart.py
└── charts/
```