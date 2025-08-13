# Stock Screening Project

## 📁 Project Structure

```
project46/
├── src/                    # Source code
│   ├── stock_screening_main.py      # Main screening (Top 100 by market cap)
│   └── stock_screening_scheduler.py # Scheduler version
├── web/                    # Web dashboard
│   ├── index.html
│   ├── styles.css
│   └── script.js
├── data/                   # Data files
│   └── screening_result.csv
├── scripts/                # Utility scripts
│   ├── run_scheduler.bat
│   └── setup_windows_task.bat
├── logs/                   # Log files
│   └── stock_screening.log
├── docs/                   # Documentation
│   └── README.md
├── old_versions/           # Archived old versions
│   ├── stock_screening_v1_step1-6.py
│   └── stock_screening_v1_step7-11.py
└── requirements.txt        # Python dependencies
```

## 🚀 Quick Start

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Run Stock Screening
```bash
python src/stock_screening_main.py
```

### View Dashboard
Open `web/index.html` in your browser

## 📊 Features

- **Automatic Market Cap Ranking**: Fetches top 100 stocks by market cap
- **Daily Scheduling**: Automatic daily execution at specified time
- **Web Dashboard**: Interactive visualization of screening results
- **Comprehensive Logging**: All activities logged to `logs/stock_screening.log`

## 📝 Configuration

- **API Key**: Update in `src/stock_screening_main.py` line 20
- **Schedule Time**: Configure in scheduler or use Windows Task Scheduler
- **Stock Count**: Modify limit in `get_top_market_cap_stocks()` function

## 🔧 Maintenance

- Check `logs/` folder for execution history
- Data backups are automatically created in `data/` folder
- Old versions archived in `old_versions/` for reference
