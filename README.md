# Apple Store Refurbished Monitor

A simple Python script to monitor stock availability on the Apple Refurbished Store for Canada. It checks for specific Mac Mini models and sends Telegram notifications when found.

## Features
- Monitor specific product parts or specs
- Telegram notifications
- JSON logging with daily rotation
- Configurable check intervals

## Setup

1. **Create a Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configuration**
   - Copy `config.ini.example` to `config.ini`
   - Edit `config.ini` with your desired settings and Telegram credentials

4. **Run**
   ```bash
   python main.py
   ```

## Logging
Logs are saved in the `logs/` directory in JSON format, rotated daily.
