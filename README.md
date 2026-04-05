# F1 Driver Performance Analytics

A comprehensive Python application for analyzing F1 race and qualifying performance data, featuring a clean 3-column layout for lap timing, telemetry, and track visualization.

## Overview

This application loads F1 session data via FastF1, computes analytics metrics, and displays them through an interactive Tkinter UI with embedded Matplotlib charts. It focuses on driver performance analysis for qualifying and race sessions without free practice data.

**Current Version:** Fully modularized architecture with 14+ specialized modules  
**Last Updated:** April 2026

## Features

### Analysis Capabilities
- **Lap Performance**: Best lap times, average quick lap times, consistency metrics
- **Sector Analysis**: Sector times (S1/S2/S3) vs session best
- **Grid & Finish**: Position deltas between qualifying and race
- **Telemetry**: Speed traces, braking patterns, lap-to-lap comparison
- **Tire Strategy**: Compound analysis, stint tracking, lap-by-lap tire usage
- **Driver Comparison**: Driver vs session reference best lap
- **Consistency Tracking**: Lap time variability over quicker laps

### UI Components
- **Control Panel**: Year/event/driver selection with FastF1 data loading
- **Info Boxes**: Grand Prix info, position, performance metrics, sector times, teammate data
- **Charts Panel**: 5-panel analysis display
  - Qualifying speed vs pole reference
  - Race speed vs reference best lap
  - Braking patterns
  - Lap time consistency
  - Tire stint strategy
- **Track Map**: Visual representation of fastest lap path with speed gradient coloring (red=slow, green=fast)

### Data Management
- FastF1 caching for offline access
- Event schedule retrieval
- Session loading (Qualifying, Race)
- Driver identification and mapping

## Architecture

The project uses a **modular, layered architecture** for maintainability and extensibility:

### UI Layer (5 modules, ~905 lines)
```
f1_ui_main.py          - F1App orchestrator, application entry point
f1_ui_layout.py        - 3-column grid layout, widget initialization
f1_ui_handlers.py      - Event handling, data loading, user interaction
f1_ui_rendering.py     - Chart and track map rendering
f1_ui_utils.py         - Text utilities and UI helpers
```

### Analytics Layer (7 modules, ~465 lines)
```
f1_analytics.py              - Re-export module (backward compatibility)
f1_analytics_models.py       - Data classes (LapSummary, SectorSummary, TelemetryTraces)
f1_analytics_utils.py        - Helper functions (col_exists, driver_mask, etc.)
f1_analytics_lap.py          - Lap timing analysis
f1_analytics_tire.py         - Tire strategy analysis
f1_analytics_driver.py       - Driver name and qualification queries
f1_analytics_telemetry.py    - Telemetry, sector, and consistency analysis
```

### Service Layer (2 modules, ~110 lines)
```
f1_fastf1_service.py   - FastF1 data access and caching
f1_fastf1_models.py    - EventInfo dataclass and session mappings
```

**See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed modularization documentation.**

## Installation

### Requirements
- Python 3.8+
- Tkinter (usually included with Python)
- FastF1 library (for F1 data access)
- Matplotlib (for visualizations)
- Pandas & NumPy (for data processing)

### Setup

1. **Clone or download the project:**
   ```bash
   cd d:\F1_Project
   ```

2. **Create virtual environment (recommended):**
   ```bash
   python -m venv .venv
   .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the application:**
   ```bash
   python main.py
   ```

## Usage

### Selecting a Session
1. **Year**: Choose from 2018-2026
2. **Grand Prix**: Select an event from the dropdown
3. **Driver**: Pick a driver from the list
4. **Load & Analyze**: Click to fetch data and compute analytics

### Interpreting Results

**Left Panel - Info Boxes:**
- **Grand Prix Info**: Year, event name, session type, driver code
- **Position**: Grid position, finish position, position change
- **Performance**: Best/average lap times, consistency (std dev), tire compounds
- **Sector Times**: S1/S2/S3 times vs session best
- **Teammate**: Teammate identification and comparison metrics

**Center Panel - Charts:**
1. **Qualifying Speed**: Driver best lap vs pole reference
2. **Race Speed**: Driver fastest lap vs reference best lap
3. **Braking**: Braking patterns during fastest lap
4. **Consistency**: Lap times across quick laps
5. **Tire Strategy**: Compound stints by lap number

**Right Panel - Track Map:**
- Fastest lap path visualization
- Speed gradient coloring (red=slow, yellow=medium, green=fast)
- Speed colorbar showing km/h range

## Project Structure

```
f1_project/
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── README.md                        # This file
├── ARCHITECTURE.md                  # Detailed architecture documentation
│
├── UI Layer/
│   ├── f1_ui_main.py               # Main app class
│   ├── f1_ui_layout.py             # Layout and widgets
│   ├── f1_ui_handlers.py           # Event handlers
│   ├── f1_ui_rendering.py          # Chart/map rendering
│   ├── f1_ui_utils.py              # UI utilities
│   └── f1_ui_tk.py                 # Legacy (deprecated)
│
├── Analytics Layer/
│   ├── f1_analytics.py             # Re-export (backward compat)
│   ├── f1_analytics_models.py      # Data classes
│   ├── f1_analytics_utils.py       # Utilities
│   ├── f1_analytics_lap.py         # Lap analysis
│   ├── f1_analytics_tire.py        # Tire analysis
│   ├── f1_analytics_driver.py      # Driver queries
│   └── f1_analytics_telemetry.py   # Telemetry/consistency
│
├── Service Layer/
│   ├── f1_fastf1_service.py        # FastF1 access
│   └── f1_fastf1_models.py         # Models & constants
│
└── __pycache__/                     # Python cache
```

## Dependencies

| Package | Purpose |
|---------|---------|
| `fastf1` | F1 data access and caching |
| `matplotlib` | Chart and visualization rendering |
| `pandas` | Data manipulation and analysis |
| `numpy` | Numerical computing |
| `tkinter` | UI framework (usually built-in) |

## Recent Improvements

### Modularization (April 2026)
- Refactored monolithic UI file (746 lines) into 5 focused modules
- Separated analytics into 7 specialized modules by function
- Created re-export layer for backward compatibility
- Improved code organization and maintainability

### UI/UX Enhancements
- **Track Map**: 
  - Removed corner detection overlay
  - Custom red-to-green speed gradient (red=slow, green=fast)
  - Removed axis ticks and labels for cleaner visualization
- **Consistency Graph**: 
  - Simplified to show only driver performance
  - Removed teammate comparison for clarity
- **Overall**: Cleaner visualization with focus on essential data

## Testing

To verify the installation and modular structure:

```bash
# Test module imports
python -c "from f1_ui_main import F1App; from f1_analytics import *; print('✓ All modules imported successfully')"

# Verify compilation
python -m py_compile f1_ui_*.py f1_analytics*.py f1_fastf1_*.py

# Run the application
python main.py
```

## API Examples

### Load and Analyze a Session
```python
from f1_fastf1_service import FastF1Service
from f1_analytics import compute_lap_summary, compute_tire_stints

service = FastF1Service()

# Load qualifying session
quali = service.load_session(2024, "Monaco Grand Prix", "Q")

# Compute analytics
summary = compute_lap_summary(quali, "VER")  # Max Verstappen
stints = compute_tire_stints(quali, "VER")

print(f"Best lap: {summary.best_lap_time}")
print(f"Tire stints: {stints}")
```

### Access Driver Information
```python
from f1_analytics import get_driver_name, compute_qualifying_benchmarks

pole_time, pole_driver = compute_qualifying_benchmarks(quali)
pole_name = get_driver_name(quali, pole_driver)
print(f"Pole: {pole_name} with time {pole_time}")
```

## Known Limitations

- Free practice sessions not included in UI (focus on quali/race)
- Single-driver comparison mode (no multi-driver overlay)
- Teammate detection based on team affiliation (best-effort)
- Track map relies on FastF1 telemetry availability

## Future Enhancements

- Multi-driver performance comparison
- Historical season analysis
- Penalty and incident tracking
- Weather condition correlation
- Real-time session monitoring
- Export analysis to PDF/CSV

## Contributing

To extend functionality:

1. **Add new analytics**: Create new file in analytics layer (e.g., `f1_analytics_strategy.py`)
2. **Add new UI panels**: Extend `f1_ui_rendering.py` or create new module
3. **Add visualizations**: Use Matplotlib in `f1_ui_rendering.py`
4. **Improve data service**: Extend `f1_fastf1_service.py`

See [ARCHITECTURE.md](ARCHITECTURE.md) for detailed patterns and conventions.

## License

This project is open source. FastF1 data requires compliance with F1 and Formula 1 data usage policies.

## Support

For issues with FastF1 data loading, refer to [FastF1 Documentation](https://docs.fastf1.dev/)

For UI issues, check Tkinter and Matplotlib documentation.

---

**Last Updated:** April 5, 2026  
**Architecture Version:** Fully Modularized v2.0  
**Status:** Actively Maintained
