import discord
from discord.ext import commands, tasks
from discord.commands import Option

import random

class ButtonView(discord.ui.View):
    @discord.ui.button(label='Count me in!', style=discord.ButtonStyle.primary)
    async def button(self, button: discord.ui.Button, interaction: discord.Interaction):
        print(interaction.user.id)
        await interaction.response.send_message('Button clicked!', ephemeral=True)

class Wichteln(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.liste = []
        self.editView.start()
        self.channel = None

    @tasks.loop(minutes=1)
    async def editView(self):
        if self.channel:
            message = await self.channel.fetch_message(1315656321521156126)
            view = ButtonView()
            await message.edit(view=view)

    @commands.Cog.listener()
    async def on_ready(self):
        self.channel = self.bot.get_channel(661749699816194058)
        message = await self.channel.fetch_message(1315656321521156126)
        view = ButtonView()
        await message.edit(view=view)

    async def shuffle_send(self, ctx):
        liste = self.liste
        random.shuffle(liste)

        for i in range(len(liste)):
            self.bot.logger.info(self.bot.format(f'{liste[i-1]}->{liste[i]}'))
            await ctx.send('Shuffled gift jerk \"and send messages\"')

    @commands.slash_command(
        name='wichteln',
        description='Wichteln.'
    )
    async def wichteln(self, ctx) -> None:
        self.liste = ['test1', 'test2', 'test3', 'test4']

        try:
            pass
        except Exception:
            self.bot.logger.exception('')

        # Send per signal. Idk embed with buttons or reaction or just a command
        await self.shuffle_send(ctx)

def setup(bot):
    bot.add_cog(Wichteln(bot))
