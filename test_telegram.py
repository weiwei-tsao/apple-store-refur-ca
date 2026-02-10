import requests
import configparser
import os

def test_telegram():
    config = configparser.ConfigParser()
    if os.path.exists('config.ini'):
        config.read('config.ini')
    else:
        print("Error: config.ini not found!")
        return

    bot_token = config.get('NOTIFICATION', 'TELEGRAM_BOT_TOKEN', fallback=None)
    chat_id = config.get('NOTIFICATION', 'TELEGRAM_CHAT_ID', fallback=None)

    if not bot_token or not chat_id:
        print("Error: Missing Telegram configuration.")
        return

    print(f"Testing Telegram Notification...")
    print(f"Bot Token: {bot_token[:5]}...{bot_token[-5:]}")
    print(f"Chat ID: {chat_id}")

    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": "🔔 Test notification from Apple Monitor Script!"
    }

    try:
        response = requests.post(url, json=payload)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
        
        if response.status_code == 200:
            print("\n✅ Success! You should see a message in Telegram.")
        else:
            print("\n❌ Failed! Please check the error message above.")
            print("Common reasons for failure:")
            print("1. You haven't started a chat with the bot yet. Search for your bot and click 'Start'.")
            print("2. The Chat ID is incorrect.")
            print("3. The Bot Token is incorrect.")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_telegram()
