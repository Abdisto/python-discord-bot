# https://discord.com/channels/505722886758334467/1370525165854654555

import discord
from discord.ext import commands
from rich import inspect
import os

class Interface(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.channel.id == 1370525165854654555:
            if message.attachments:
                for attachment in message.attachments:
                    if attachment.content_type and attachment.content_type.startswith("image/"):
                        # inspect(attachment, methods=True)
                        file_path = os.path.join('/mnt/sdcard/public/bot-songs', attachment.filename)
                        await attachment.save(file_path)
                        await message.channel.send(f'```http://days-mods.gl.at.ply.gg:12774/bot-songs/{attachment.filename}```')


def setup(bot):
    bot.add_cog(Interface(bot))
