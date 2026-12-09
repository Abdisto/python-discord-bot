import discord
from discord.ext import commands

class Join(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.slash_command(name='join', description='Joining the current channel.')
    async def join(self, ctx) -> None:
        try:
            voice_state = getattr(ctx.author, "voice", None)
            channel = getattr(voice_state, "channel", None)
            if channel is None:
                await ctx.respond(
                    "You must be in a voice channel in order for the bot to join.",
                    delete_after=7,
                )
                return
            # Reuse Play.join_channel logic inline — avoid broken self-passing
            from .player import Player
            player = await channel.connect(cls=Player)
            await ctx.respond(f"Joined the voice channel `{channel}`", delete_after=7)
        except discord.Forbidden:
            self.bot.logger.info(self.bot.format('Voice connect denied — missing permissions', 'Error occurred at "join.py": ', 1))
            await ctx.respond(
                "I'm missing the permissions to join that voice channel. "
                "Check the bot's role (Connect / Speak / Server Connection).",
            )
        except Exception as e:
            self.bot.logger.exception('Failed to join voice channel')
            await ctx.respond(
                f'Could not join the voice channel ({type(e).__name__}). Check the bot\'s permissions.',
            )
            return

def setup(bot):
    bot.add_cog(Join(bot))