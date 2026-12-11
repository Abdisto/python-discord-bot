import discord
from discord.ext import commands
from discord.commands import Option

from .player import Player
from pomice import Node, NodePool, exceptions

from lyricsgenius import Genius

# from rich.json import JSON
# from rich import print

from urllib.parse import quote

class Lyrics(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.slash_command(
        name='lyrics',
        description='Retruning the current playing songs lyrics',
        options=[
            Option(name='song', description='queried songs lyrics else current playing songs lyrics', type=str, required=False, default=None),
        ])
    async def lyrics(self, ctx, song) -> None:
        await ctx.defer()

        if not (player := ctx.voice_client) and not song:
            return await ctx.respond(
                'You must have the bot in a channel in order to use this command',
                delete_after=7,
            )

        genius = Genius("KucaRtWH96mYs5L4tLmETQFdjiIw3fnz8bzR2Gxk8F-CI3bApTd9N7TZNt6Qh0lf", verbose=False, remove_section_headers=True)
        lines = ''

        if not song:
            node = NodePool.get_node(identifier='MAIN')

            data = await node.send(
                method="GET",
                path=f"sessions/{node._session_id}/players/{ctx.guild.id}/track/lyrics",
                query={"skipTrackSource": False},
            )
            if data and data['lines']:
                for linedata in data['lines']:
                    lines+=f'{linedata["line"]}\n'

            if lines == '':
                await ctx.send('No lyrics found. Searching for lyrics on genius')
                song = genius.search_song(ctx.voice_client.current.title)
                if song:
                    lines = song.lyrics

        else:
            song = genius.search_song(song)
            if song:
                lines = song.lyrics

        if lines and lines != '':
            self.bot.logger.info(self.bot.format(lines))
            await ctx.respond(lines[:2000])
        else:
            await ctx.respond('No lyrics found.')

        # data = await node.send(
        #     method="GET",
        #     path="lyrics/search",
        #     query=f"query={quote(song)}&source=genius",
        # )
        # print(data['text'])
        # print('\n')
        # print(JSON.from_data(data))
        # self.bot.logger.debug(data)
        # GET /v4/sessions/{sessionId}/players/{guildId}/track/lyrics?skipTrackSource={skipTrackSource}
        # info = data["info"] if self._version.major >= 4 else data
        # print(info)

def setup(bot):
    bot.add_cog(Lyrics(bot))

# client_id
# XeUeQFNbze29-yzmMXR8uHmLdoXojPEhBfBvQiiQNThUO3EKaevDU1LMnsCGDrZd

# client_secret
# H_qJcHfX8jK5mbTIM8FOrE9KSB8-MVcoZ9ajQB8TR7PTeB1G_SM6VWMiINeXbxFWxU92Yx7ipHX2RcLYvEm0ng
