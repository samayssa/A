# Telegram credentials
# Replace these three values with your own credentials.
API_ID = 20394793
API_HASH = "20c8b7c13a300c32b9f3cbee183674d1"
BOT_TOKEN = "8808184069:AAF1TmgYtUrn4nbQEl5YQqVSv8eA5flSeYA"

from bot import create_client


app = create_client(API_ID, API_HASH, BOT_TOKEN)


if __name__ == "__main__":
    app.run()
