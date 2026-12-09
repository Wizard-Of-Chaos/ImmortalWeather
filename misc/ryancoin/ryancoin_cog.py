import discord as dc
import json
from discord.ext import commands
from discord import app_commands
import random

import gargoyle_consts as gargle

_RYAN_STFU:list[str] = [
    "In the future, please read the entire post before fire reacting.",
    "Knock that shit off!",
    "STOP",
    "You know what you did!",
    "READ THE FUCKING POST",
    "STOP FIRE REACTING EVERY MESSAGE YOU SEE",
    "There is no WAY you read that."
] 

class RyancoinCog(commands.Cog):
    def __init__(self, bot):
        print("Initializing Ryancoin economy cog...")
        self.bot: commands.Bot = bot

        self.bank_fname = "misc/storage/ryancoin_bank.json"
        self.template_fname = "misc/storage/ryan_daily_record_template.json"
        self.daily_fname = "misc/storage/ryan_daily_tmp.json"
        self.customer_fname = "misc/storage/ryancoin_customer_template.json"

        self.customers = {}
        self.dailies = []

        self.load()
        self.save()
        print("Ryancoin economy ready!")

    def load(self):
        with open(self.bank_fname, 'r') as file:
            self.ryanbank = json.load(file)

        with open(self.template_fname, 'r') as file:
            self.daily_template = json.load(file)
        with open(self.daily_fname, 'r') as file:
            self.daily = json.load(file)
        with open(self.customer_fname, 'r') as file:
            self.customer_template = json.load(file)


    def save(self):
        with open(self.bank_fname, "+w") as savefile:
            json.dump(self.ryanbank, savefile, indent=4)
        with open(self.daily_fname, "+w") as savefile:
            json.dump(self.daily, savefile, indent=4)


    def _customer_exists(self, id:int) -> bool:
        for key in list(self.ryanbank["customers"].keys()):
            if key == str(id):
                return True
        return False


    def add_customer(self, id:int):
        self.ryanbank["customers"][str(id)] = self.customer_template
        self.ryanbank["customers"][str(id)]["ryancoin"] = 0.0
        self.save()


    def spend_funds(self, id:int, amount: float) -> bool:
        current_balance: float = self.ryanbank["customers"][str(id)]["ryancoin"]
        if amount > current_balance:
            return False
        self.ryanbank["customers"][str(id)]["ryancoin"] = (current_balance - amount)
        self.save()
        return True


    def add_funds(self, id:int, amount:float):
        self.ryanbank["customers"][str(id)]["ryancoin"] += amount
        self.save()


    def transfer_funds(self, giving_id: int, receiving_id: int, amount: float) -> bool:
        if not self._customer_exists(giving_id):
            return False
        if not self._customer_exists(receiving_id):
            self.add_customer(receiving_id)

        if not self.spend_funds(giving_id, amount):
            return False

        self.add_funds(receiving_id, amount) #add_funds triggers the save
        return True


    def get_balance(self, id:int) -> float:
        if not self._customer_exists(id):
            return 0.0
        
        return self.ryanbank["customers"][str(id)]["ryancoin"]


    def get_ryan_balance(self) -> float:
        return self.get_balance(gargle.RYAN_DC_ID)
    

    def get_banned_emotes(self) -> list[str]:
        return self.ryanbank["banned_emotes"]


    def get_ryancoin_current_cost(self) -> float:
        return self.ryanbank["ryancoin_react_cost"]


    def get_emoteban_current_cost(self) -> float:
        return self.ryanbank["ryancoin_emote_ban_cost"]


    async def ryancoin_react_check(self, reaction:dc.Reaction, user:dc.User):
        if reaction.message.author.id == gargle.RYAN_DC_ID:
            if user.id != gargle.RYAN_DC_ID and (str(reaction.emoji) in self.get_banned_emotes()):
                #if it's a ryan post, and people fire react it, he gets money
                self.add_funds(gargle.RYAN_DC_ID, 1.0)
                return
        #otherwise we're checking to see if he's doing it
        if reaction.count != 1:
            return
        if user.id != gargle.RYAN_DC_ID:
            return
        if reaction.message.author.id == self.bot.user.id:
            return

        if str(reaction.emoji) in self.get_banned_emotes():
            if self.get_ryan_balance() >= self.get_ryancoin_current_cost():
                if reaction.message.author.id == self.bot.user.id:
                    self.transfer_funds(gargle.RYAN_DC_ID, 125433170047795200, self.get_ryancoin_current_cost())
                else:
                    self.transfer_funds(gargle.RYAN_DC_ID, reaction.message.author.id, self.get_ryancoin_current_cost())
                await reaction.message.add_reaction("🪙")
                return

            await reaction.message.remove_reaction(reaction.emoji, user)
            await reaction.message.channel.send(f"{user.mention} {random.choice(_RYAN_STFU)}")


    async def ryancoin_message_check(self, message:dc.Message):

        if message.author.id == gargle.RYAN_DC_ID:
            if "fire react" in message.content.lower():
                if self.get_ryan_balance() >= self.get_ryancoin_current_cost():
                    #it goes to me in this case
                    self.transfer_funds(gargle.RYAN_DC_ID, 125433170047795200, self.get_ryancoin_current_cost())
                    await message.add_reaction("🪙")
                    return

                await message.channel.send(f"{message.author.mention} {random.choice(_RYAN_STFU)}")
                await message.delete()


    ryancoin = app_commands.Group(
        name="ryancoin", 
        description="Ryancoin functionality."
    )

    @ryancoin.command(name="help", description="What the hell is ryancoin?")
    async def ryancoin_explanation(self, interaction: dc.Interaction):
        embed = dc.Embed(
            color=dc.Color.yellow(),
        )
        embed.add_field(
            name="What Is Ryancoin?", value=f"""
            **Ryancoin** is the response devised by the Ryancoin Federal Reserve to counteract fire-react depreciation.\n
            Ryan **gains** 1 ryancoin whenever you react to his posts with a **fire react**, or another banned emote.\n
            Ryan **spends** 2 ryancoin whenever he reacts to any other post with a banned emote. The author of the post gets 2 ryancoin.\n
            Anyone may spend ryancoin to **restrict additional emotes** (and thereby reduce ryancoin value).\n
            Anyone may spend ryancoin to **unban emotes** (and thereby increase ryancoin value).\n
            Please direct any questions to the Ryancoin Federal Reserve.
            """
        )
        await interaction.response.send_message(embed=embed)

    @ryancoin.command(name="balance", description="Check your account.")
    async def balance(self, interaction: dc.Interaction):
        await interaction.response.send_message(f"Your current balance is **{self.get_balance(interaction.user.id)}** ryancoin.")


    @ryancoin.command(name="ryanbalance", description="Check Ryan's account.")
    async def ryanbalance(self, interaction: dc.Interaction):
        await interaction.response.send_message(f"Ryan's current balance is **{self.get_balance(gargle.RYAN_DC_ID)}** ryancoin.")


    @ryancoin.command(
        name="transfer", 
        description="Give ryancoins to someone else."
    )
    @app_commands.describe(member="User to send ryancoin to.")
    @app_commands.describe(amount="Amount of ryancoin to send.")
    async def transfer(self, interaction: dc.Interaction, member: dc.Member, amount: int):
        if member.id == self.bot.user.id:
            await interaction.response.send_message(f"Tips should properly go to the bot author.")
            return
        if member.id == interaction.user.id:
            await interaction.response.send_message(f"Yes, you're very funny.")
            return
        if amount <= 0:
            await interaction.response.send_message(f"Successfully sent **0** ryancoin to {member.name}. Yes, you're very clever.")
            return
        if self.transfer_funds(interaction.user.id, member.id, float(amount)):
            await interaction.response.send_message(f"Successfully sent **{amount}** ryancoin to {member.mention}.")
            
        else:
            await interaction.response.send_message(f"Transfer failed. You tried to send **{amount}** ryancoin and only have **{self.get_balance(interaction.user.id)}** ryancoin.")


    @ryancoin.command(
        name="ban",
        description="Ban an emoji from Ryan's reaction vocabulary."

    )
    @app_commands.describe(emoji="Emoji to be banned.")
    async def ban_emoji(self, interaction: dc.Interaction, emoji: str):
        if self.get_balance(interaction.user.id) < self.get_emoteban_current_cost():
            await interaction.response.send_message(f"Banning an emote costs **{self.get_emoteban_current_cost()}** (you only have **{self.get_balance(interaction.user.id)}**).")
            return
        
        if emoji in self.get_banned_emotes():
            await interaction.response.send_message(f"That emote is already banned.")
            return
        
        self.spend_funds(interaction.user.id, self.get_emoteban_current_cost())
        self.ryanbank["banned_emotes"].append(str(emoji))
        self.ryanbank["ryancoin_react_cost"] += self.ryanbank["ryancoin_react_scaling_cost"]
        self.ryanbank["ryancoin_emote_ban_cost"] += self.ryanbank["ryancoin_emote_scaling_cost"]
        self.save()

        await interaction.response.send_message(f"Ryan can no longer react with {emoji}. The price of banning an emoji is now **{self.get_emoteban_current_cost()}**, and Ryan reacts will cost **{self.get_ryancoin_current_cost()}**.")


    @ryancoin.command(
        name="unban",
        description="Unban an emoji from Ryan's reaction vocabulary."

    )
    @app_commands.describe(emoji="Emoji to be released.")
    async def unban_emoji(self, interaction: dc.Interaction, emoji: str):
        if self.get_balance(interaction.user.id) < self.get_emoteban_current_cost():
            await interaction.response.send_message(f"Releasing an emote costs **{self.get_emoteban_current_cost()}** (you only have **{self.get_balance(interaction.user.id)}**).")
            return
        
        if emoji not in self.get_banned_emotes():
            await interaction.response.send_message(f"That emote is already free.")
            return

        if emoji == "🔥":
            await interaction.response.send_message(f"Sorry, 🔥 is perma-banned.")
            return
        
        self.spend_funds(interaction.user.id, self.get_emoteban_current_cost())
        self.ryanbank["banned_emotes"].remove(str(emoji))
        self.ryanbank["ryancoin_react_cost"] -= self.ryanbank["ryancoin_react_scaling_cost"]
        self.ryanbank["ryancoin_emote_ban_cost"] -= self.ryanbank["ryancoin_emote_scaling_cost"]
        self.save()

        await interaction.response.send_message(f"Ryan can once again react with {emoji}. The price of banning an emoji is now **{self.get_emoteban_current_cost()}**, and Ryan reacts will cost **{self.get_ryancoin_current_cost()}**.")


    @ryancoin.command(
        name="leaderboard",
        description="See who the fat cats are."
    )
    async def show_leaderboard(self, interaction: dc.Interaction):
        await interaction.response.defer(ephemeral=False, thinking=True)

        customerlist: list[tuple[str, float]] = []
        for key in list(self.ryanbank["customers"].keys()):
            user: dc.User = await self.bot.fetch_user(int(key))
            ryancoin: float = self.ryanbank["customers"][key]["ryancoin"]
            if ryancoin <= 0.1:
                continue

            customerlist.append(
                (user.name, ryancoin)
            )

        customerlist.sort(key=lambda customer: customer[1], reverse=True)
        embed = dc.Embed(
            title="Leaderboards",
            color=dc.Color.yellow(),
        )

        count:int = 0
        for customer in customerlist:
            embed.add_field(name="", value=f"**{customer[0]}** | **{str(customer[1])}**", inline=False)
            count += 1
            if count >= 10:
                break
        
        await interaction.followup.send(embed=embed)
