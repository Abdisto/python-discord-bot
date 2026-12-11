import aiohttp
import base64

class Emoji:
    def __init__(self, bot, app_id):
        self.bot = bot
        self.app_id = app_id
        self.emojiList = []

    def upload_emoji(self, emoji_name ,image_path):  
        token = self.bot.http.token
        url = f"https://discord.com/api/v10/applications/{self.app_id}/emojis"

        # Read the image file and encode it as Base64
        with open(image_path, "rb") as image_file:
            image_data = image_file.read()
            image_base64 = base64.b64encode(image_data).decode()

        payload = {
            "name": emoji_name,
            "image": f"data:image/png;base64,{image_base64}"
        }

        headers = {
            "Authorization": f"Bot {token}",
            "Content-Type": "application/json"
        }

        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=payload, headers=headers) as response:
                if response.status == 201:
                    emoji = await response.json()
                    self.emojiList.append(zip(emoji_name, emoji["id"]))
                    return emoji
                else:
                    error_text = await response.text()
                    raise Exception(f"Failed to create emoji: {response.status}, {error_text}")

    def get_emoji(self, name):
        for emoji_name, emoji_id in self.emojiList:
            if emoji_name == name:
                return emoji_id:
        return None
