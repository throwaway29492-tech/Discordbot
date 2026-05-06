import discord
from discord.ext import commands
from discord import app_commands
import logging
from dotenv import load_dotenv
import os
import json

# -------------------- SETUP --------------------

load_dotenv()
DISCORD_TOKEN = os.getenv('DISCORD_TOKEN')

logging.basicConfig(level=logging.INFO)
handler = logging.FileHandler(filename='discord_bot.log', encoding='utf-8', mode='w')

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

DATA_FILE = 'users.json'


# -------------------- DATA --------------------

def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, 'r') as f:
        return json.load(f)


def save_data(data):
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=4)


# -------------------- READY --------------------

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")


# -------------------- SLASH COMMANDS --------------------

@bot.tree.command(name="ping", description="Check bot")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")


@bot.tree.command(name="register", description="Register yourself")
async def register(interaction: discord.Interaction):
    data = load_data()
    user_id = str(interaction.user.id)

    if user_id in data:
        await interaction.response.send_message("Already registered!", ephemeral=True)
        return

    data[user_id] = {
        'username': interaction.user.name,
        'discriminator': interaction.user.discriminator,
        'role': None,
        'caged': False,
        'dominance': 0,
        'submission': 0,
        'nasty': 0,
        'humiliation': 0,
        'times_used': 0,
        'creampies_cleaned': 0,
        'partner': None,
        'bull': None,
        'owners': [],
        'owned': []
    }

    save_data(data)

    await interaction.response.send_message(
        "Registered! Use `/start` next.",
        ephemeral=True
    )


@bot.tree.command(name="start", description="Choose your role")
async def start(interaction: discord.Interaction):
    data = load_data()
    user_id = str(interaction.user.id)

    if user_id not in data:
        await interaction.response.send_message(
            "Register first using `/register`.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="Role Selection",
        description="Select your role below."
    )

    view = RoleView(interaction.user.id)
    await interaction.response.send_message(embed=embed, view=view, ephemeral=True)

    view.message = await interaction.original_response()


@bot.tree.command(name="marry", description="Propose to someone")
async def marry(interaction: discord.Interaction, member: discord.Member):
    data = load_data()

    proposer = str(interaction.user.id)
    target = str(member.id)

    if proposer not in data:
        await interaction.response.send_message("Register first.", ephemeral=True)
        return

    if data[proposer].get("partner"):
        await interaction.response.send_message("You're already married.", ephemeral=True)
        return

    if target not in data:
        await interaction.response.send_message("They are not registered.", ephemeral=True)
        return

    if data[target].get("partner"):
        await interaction.response.send_message("They are already married.", ephemeral=True)
        return

    if member.bot or member.id == interaction.user.id:
        await interaction.response.send_message("Invalid target.", ephemeral=True)
        return

    embed = discord.Embed(
        title="💍 Marriage Proposal",
        description=f"{member.mention}, do you accept {interaction.user.mention}'s proposal?",
        color=discord.Color.pink()
    )

    view = ProposeView(interaction.user.id, member.id)
    await interaction.response.send_message(embed=embed, view=view)

    view.message = await interaction.original_response()


@bot.tree.command(name="divorce", description="Divorce your partner")
async def divorce(interaction: discord.Interaction):
    data = load_data()
    user_id = str(interaction.user.id)

    if user_id not in data:
        await interaction.response.send_message("Register first.", ephemeral=True)
        return

    partner_id = data[user_id].get("partner")

    if not partner_id:
        await interaction.response.send_message("You are not married.", ephemeral=True)
        return

    embed = discord.Embed(
        title="💔 Divorce",
        description=f"{interaction.user.mention}, divorce <@{partner_id}>?",
        color=discord.Color.red()
    )

    view = DivorceView(interaction.user.id)
    await interaction.response.send_message(embed=embed, view=view)

    view.message = await interaction.original_response()

@bot.tree.command(name="marriage", description="See who is married to whom")
async def marriage(interaction: discord.Interaction, member: discord.Member = None):
    data = load_data()

    # Default to yourself
    target_user = member or interaction.user
    target_id = str(target_user.id)

    # 🔒 Check registration
    if target_id not in data:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    partner_id = data[target_id].get("partner")

    # ❌ Not married
    if not partner_id:
        await interaction.response.send_message(
            f"{target_user.mention} is not married.",
        )
        return

    # ✅ Show marriage
    embed = discord.Embed(
        title="💍 Marriage Status",
        description=f"{target_user.mention} ❤️ <@{partner_id}>",
        color=discord.Color.pink()
    )

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="own", description="own someone")
async def own(interaction: discord.Interaction, member: discord.Member):
    data = load_data()

    proposer = str(interaction.user.id)
    target = str(member.id)

    if proposer not in data:
        await interaction.response.send_message("Register first.", ephemeral=True)
        return

    # You are owned by them
    if target in data[proposer].get("owners", []):
        await interaction.response.send_message("You are owned by this person.", ephemeral=True)
        return

    # You already own them
    if target in data[proposer].get("owned", []):
        await interaction.response.send_message("You already own this person.", ephemeral=True)
        return
    
    if target not in data:
        await interaction.response.send_message("They are not registered.", ephemeral=True)
        return

    if member.bot or member.id == interaction.user.id:
        await interaction.response.send_message("Invalid target.", ephemeral=True)
        return

    embed = discord.Embed(
        title="💍 Ownership Proposal",
        description=f"{member.mention}, do you accept {interaction.user.mention}'s proposal?",
        color=discord.Color.pink()
    )

    view = OwnView(interaction.user.id, member.id)
    await interaction.response.send_message(embed=embed, view=view)

    view.message = await interaction.original_response()


@bot.tree.command(name="disown", description="Remove someone you own")
async def disown(interaction: discord.Interaction, member: discord.Member):
    data = load_data()

    user_id = str(interaction.user.id)
    target_id = str(member.id)

    
    if user_id not in data:
        await interaction.response.send_message("You need to register first.", ephemeral=True)
        return

    if target_id not in data:
        await interaction.response.send_message("That user is not registered.", ephemeral=True)
        return

    
    if user_id == target_id:
        await interaction.response.send_message("You can't disown yourself 💀", ephemeral=True)
        return

    
    if target_id not in data[user_id].get("owned", []):
        await interaction.response.send_message("You don't own this person.", ephemeral=True)
        return


    data[user_id]["owned"].remove(target_id)

    if user_id in data[target_id].get("owners", []):
        data[target_id]["owners"].remove(user_id)

    save_data(data)

    await interaction.response.send_message(
        f"💔 You have disowned {member.mention}.",
    )

@bot.tree.command(name="leaveowner", description="leave one of your owners")
async def leaveowner(interaction: discord.Interaction, member: discord.Member):
    data = load_data()

    user_id = str(interaction.user.id)
    target_id = str(member.id)

    
    if user_id not in data:
        await interaction.response.send_message("You need to register first.", ephemeral=True)
        return

    if target_id not in data:
        await interaction.response.send_message("That user is not registered.", ephemeral=True)
        return

    
    if user_id == target_id:
        await interaction.response.send_message("You can't leave yourself 💀", ephemeral=True)
        return

    
    if target_id not in data[user_id].get("owners", []):
        await interaction.response.send_message("This person doesn't own you.", ephemeral=True)
        return


    data[user_id]["owners"].remove(target_id)

    if user_id in data[target_id].get("owned", []):
        data[target_id]["owned"].remove(user_id)

    save_data(data)

    await interaction.response.send_message(
        f"💔 You have left {member.mention}.",
    )


@bot.tree.command(name="pets", description="See all the pets of this member")
async def pets(interaction: discord.Interaction, member: discord.Member = None):
    data = load_data()

    # Default to yourself
    target_user = member or interaction.user
    target_id = str(target_user.id)

    # 🔒 Check registration
    if target_id not in data:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    owned_list = data[target_id].get("owned", [])

    # ❌ No owned users
    if not owned_list:
        await interaction.response.send_message(
            f"{target_user.mention} doesn't own anyone.",
        )
        return

    # ✅ Format mentions
    mentions = [f"<@{uid}>" for uid in owned_list]

    embed = discord.Embed(
        title="Owned Users",
        description="\n".join(mentions),
        color=discord.Color.purple()
    )

    embed.set_footer(text=f"{target_user.name} owns {len(owned_list)} user(s)")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="owners", description="See all the owners of this member")
async def owners(interaction: discord.Interaction, member: discord.Member = None):
    data = load_data()

    # Default to yourself
    target_user = member or interaction.user
    target_id = str(target_user.id)

    # 🔒 Check registration
    if target_id not in data:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    owners_list = data[target_id].get("owners", [])

    # ❌ No owned users
    if not owners_list:
        await interaction.response.send_message(
            f"{target_user.mention} isnt owned by anyone.",
        )
        return

    # ✅ Format mentions
    mentions = [f"<@{uid}>" for uid in owners_list]

    embed = discord.Embed(
        title="Owners",
        description="\n".join(mentions),
        color=discord.Color.purple()
    )

    embed.set_footer(text=f"{target_user.name} is owned by {len(owners_list)} user(s)")

    await interaction.response.send_message(embed=embed)



@bot.tree.command(name="leaderboard", description="View leaderboards")
@app_commands.choices(category=[
    app_commands.Choice(name="Dominance", value="dominance"),
    app_commands.Choice(name="Submission", value="submission"),
    app_commands.Choice(name="Nasty", value="nasty"),
    app_commands.Choice(name="Humiliation", value="humiliation"),
    app_commands.Choice(name="Times Used", value="times_used"),
    app_commands.Choice(name="Creampies Cleaned", value="creampies_cleaned"),
    app_commands.Choice(name="Pets Owned", value="pets_owned"),
    app_commands.Choice(name="Number of Owners", value="owners_count"),
])
async def leaderboard(interaction: discord.Interaction, category: app_commands.Choice[str]):
    data = load_data()

    leaderboard_data = []

    for user_id, user_data in data.items():

        # 🔥 Handle dynamic categories
        if category.value == "pets_owned":
            value = len(user_data.get("owned", []))

        elif category.value == "owners_count":
            value = len(user_data.get("owners", []))

        else:
            value = user_data.get(category.value, 0)

        leaderboard_data.append((user_id, value))

    # ✅ Sort highest first
    leaderboard_data.sort(key=lambda x: x[1], reverse=True)

    top_users = leaderboard_data[:10]

    if not top_users:
        await interaction.response.send_message("No data available.")
        return

    # ✅ Format leaderboard
    lines = [
        f"**#{i}** <@{uid}> — {val}"
        for i, (uid, val) in enumerate(top_users, start=1)
    ]

    embed = discord.Embed(
        title=f"🏆 {category.name} Leaderboard",
        description="\n".join(lines),
        color=discord.Color.gold()
    )

    await interaction.response.send_message(embed=embed)


# -------------------- UI --------------------

class RoleSelect(discord.ui.Select):
    def __init__(self, user_id):
        self.user_id = user_id

        options = [
            discord.SelectOption(label="White Boi"),
            discord.SelectOption(label="Black King"),
            discord.SelectOption(label="SnowBunny"),
        ]

        super().__init__(placeholder="Choose role...", options=options)

    async def callback(self, interaction: discord.Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message("Not your menu.", ephemeral=True)
            return

        data = load_data()
        uid = str(interaction.user.id)

        data[uid]["role"] = self.values[0]
        save_data(data)

        await interaction.response.send_message(
            f"Saved: {self.values[0]}",
            ephemeral=True
        )


class RoleView(discord.ui.View):
    def __init__(self, user_id):
        super().__init__(timeout=60)
        self.add_item(RoleSelect(user_id))

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if hasattr(self, "message"):
            await self.message.edit(
                content="⏰ This request has expired.",
                view=self
            )

# -------------------- MARRY VIEW --------------------

class ProposeView(discord.ui.View):
    def __init__(self, proposer_id, target_id):
        super().__init__(timeout=60)
        self.proposer_id = proposer_id
        self.target_id = target_id
        self.responded = False

    async def interaction_check(self, interaction):
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Not your proposal.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Yes 💖", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        if self.responded:
            return

        data = load_data()

        data[str(self.proposer_id)]["partner"] = self.target_id
        data[str(self.target_id)]["partner"] = self.proposer_id
        save_data(data)

        self.responded = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💖 <@{self.target_id}> said YES to <@{self.proposer_id}>!",
            embed=None,
            view=self
        )

    @discord.ui.button(label="No 💔", style=discord.ButtonStyle.danger)
    async def decline(self, interaction, button):
        if self.responded:
            return

        self.responded = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💔 <@{self.target_id}> rejected <@{self.proposer_id}>...",
            embed=None,
            view=self
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if hasattr(self, "message"):
            await self.message.edit(
                content="⏰ This request has expired.",
                view=self
            )

# -------------------- DIVORCE VIEW --------------------

class DivorceView(discord.ui.View):
    def __init__(self, divorcer_id):
        super().__init__(timeout=60)
        data = load_data()

        self.divorcer_id = divorcer_id
        self.partner_id = data.get(str(divorcer_id), {}).get("partner")
        self.responded = False

    async def interaction_check(self, interaction):
        if interaction.user.id != self.divorcer_id:
            await interaction.response.send_message("Not your prompt.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Yes 💔", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        if self.responded:
            return

        data = load_data()

        data[str(self.divorcer_id)]["partner"] = None
        data[str(self.partner_id)]["partner"] = None
        save_data(data)

        self.responded = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💔 <@{self.divorcer_id}> divorced <@{self.partner_id}>",
            embed=None,
            view=self
        )

    @discord.ui.button(label="No", style=discord.ButtonStyle.secondary)
    async def decline(self, interaction, button):
        if self.responded:
            return

        self.responded = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"<@{self.divorcer_id}> stayed with <@{self.partner_id}> ❤️",
            embed=None,
            view=self
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if hasattr(self, "message"):
            await self.message.edit(
                content="⏰ This request has expired.",
                view=self
            )

# -------------------- OWN VIEW --------------------

class OwnView(discord.ui.View):
    def __init__(self, proposer_id, target_id):
        super().__init__(timeout=60)
        self.proposer_id = proposer_id
        self.target_id = target_id
        self.responded = False

    async def interaction_check(self, interaction):
        if interaction.user.id != self.target_id:
            await interaction.response.send_message("Not your proposal.", ephemeral=True)
            return False
        return True

    @discord.ui.button(label="Yes 💖", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):
        if self.responded:
            return

        data = load_data()

        data[str(self.proposer_id)]["owned"].append(str(self.target_id))
        data[str(self.target_id)]["owners"].append(str(self.proposer_id))
        save_data(data)

        self.responded = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💖 <@{self.target_id}> is now owned by <@{self.proposer_id}>!",
            embed=None,
            view=self
        )

    @discord.ui.button(label="No 💔", style=discord.ButtonStyle.danger)
    async def decline(self, interaction, button):
        if self.responded:
            return

        self.responded = True
        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💔 <@{self.target_id}> rejected <@{self.proposer_id}>...",
            embed=None,
            view=self
        )

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True

        if hasattr(self, "message"):
            await self.message.edit(
                content="⏰ This request has expired.",
                view=self
            )

# -------------------- RUN --------------------

bot.run(DISCORD_TOKEN, log_handler=handler, log_level=logging.DEBUG)