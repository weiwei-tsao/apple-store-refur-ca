# Apple Store Refurbished Monitor (Telegram Bot)

A Python Telegram Bot that monitors stock availability on the Apple Refurbished Canada Store. It allows you to:
- Monitor specific Mac Mini models based on **Price Range**, **Memory**, and **Storage**.
- Receive rich notifications with direct purchase links.
- Control monitoring directly from Telegram (`/start`, `/stop`).
- Check status anytime (`/status`).

## Features
- **Interactive Bot**: Start/Stop monitoring via Telegram.
- **Price Filters**: Set min/max price range in `config.ini`.
- **Daily Logs**: JSON logs rotated daily in `logs/` directory.
- **Background Checks**: Continues monitoring even while handling commands.

## Setup

1. **Create Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

3. **Configuration**
   - Copy `config.ini.example` to `config.ini`:
     ```bash
     cp config.ini.example config.ini
     ```
   - Edit `config.ini` with your Telegram Bot Token and default Chat ID.

## usage

### 1. Start the Bot
Run the main script to start the Telegram bot. It will run in the foreground.
```bash
# Using venv python directly (Recommended)
./venv/bin/python main.py

# OR with activated environment
python main.py
```

### 2. Control via Telegram
Once the bot is running, open your bot in Telegram and use these commands:
- `/start`: **Start Monitoring**. Begins checking stock every X minutes (default: 5 mins).
- `/stop`: **Stop Monitoring**. Pauses alerts for you.
- `/status`: **Check Health**. Shows if the bot is running, number of active subscribers, and last check time.

### 3. Stop the Bot
To stop the script completely, press `Ctrl+C` in the terminal where it is running.

## Testing

### Test Telegram Connection
If you are not receiving messages, run this standalone script to verify your Bot Token and Chat ID are correct:
```bash
./venv/bin/python test_telegram.py
```
This will attempt to send a single test message to your configured Chat ID.

## Logs
Logs are saved in `logs/monitor.json`. They are rotated daily at midnight.
```bash
# View live logs
tail -f logs/monitor.json
```
