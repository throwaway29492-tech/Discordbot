import discord
from discord.ext import commands
from discord import app_commands
from pymongo import MongoClient
from dotenv import load_dotenv
import logging
import random
import os

# -------------------- SETUP --------------------

load_dotenv()

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
MONGO_URI = os.getenv("MONGO_URI")

logging.basicConfig(level=logging.INFO)

handler = logging.FileHandler(
    filename="discord_bot.log",
    encoding="utf-8",
    mode="w"
)

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# -------------------- MONGODB --------------------

client = MongoClient(MONGO_URI)

db = client["discord_bot"]
users_collection = db["users"]
rp_collection = db["rp_gifs"]

# -------------------- DATABASE HELPERS --------------------

def get_user(user_id: int):
    return users_collection.find_one({"_id": str(user_id)})


def create_user(user: discord.User):
    users_collection.insert_one({
        "_id": str(user.id),
        "username": user.name,
        "discriminator": user.discriminator,
        "role": None,
        "caged": False,
        "dominance": 0,
        "submission": 0,
        "nasty": 0,
        "humiliation": 0,
        "times_used": 0,
        "creampies_cleaned": 0,
        "partner": None,
        "bull": None,
        "owners": [],
        "owned": []
    })


def set_field(user_id: int, field: str, value):
    users_collection.update_one(
        {"_id": str(user_id)},
        {"$set": {field: value}}
    )


def add_to_list(user_id: int, field: str, value):
    users_collection.update_one(
        {"_id": str(user_id)},
        {"$addToSet": {field: str(value)}}
    )


def remove_from_list(user_id: int, field: str, value):
    users_collection.update_one(
        {"_id": str(user_id)},
        {"$pull": {field: str(value)}}
    )

# -------------------- READY --------------------

@bot.event
async def on_ready():
    await bot.tree.sync()
    print(f"Logged in as {bot.user}")


# ---------------------INCREMENT FUNCTION---------------------

def increment_stat(user_id: int, field: str, amount: int = 1):
    users_collection.update_one(
        {"_id": str(user_id)},
        {"$inc": {field: amount}}
    )

# -------------------- COMMANDS --------------------

@bot.tree.command(name="ping", description="Check bot")
async def ping(interaction: discord.Interaction):
    await interaction.response.send_message("Pong!")

# -------------------- REGISTER --------------------

@bot.tree.command(name="register", description="Register yourself")
async def register(interaction: discord.Interaction):

    if get_user(interaction.user.id):
        await interaction.response.send_message(
            "Already registered!",
            ephemeral=True
        )
        return

    create_user(interaction.user)

    await interaction.response.send_message(
        "Registered successfully! Use `/start` next.",
        ephemeral=True
    )

# -------------------- START --------------------

@bot.tree.command(name="start", description="Choose your role")
async def start(interaction: discord.Interaction):

    if not get_user(interaction.user.id):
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

    await interaction.response.send_message(
        embed=embed,
        view=view,
        ephemeral=True
    )

    view.message = await interaction.original_response()

# -------------------- MARRY --------------------

@bot.tree.command(name="marry", description="Propose to someone")
async def marry(interaction: discord.Interaction, member: discord.Member):

    proposer = get_user(interaction.user.id)
    target = get_user(member.id)

    if not proposer:
        await interaction.response.send_message(
            "Register first.",
            ephemeral=True
        )
        return

    if proposer.get("partner"):
        await interaction.response.send_message(
            "You are already married.",
            ephemeral=True
        )
        return

    if not target:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    if target.get("partner"):
        await interaction.response.send_message(
            "They are already married.",
            ephemeral=True
        )
        return

    if member.bot or member.id == interaction.user.id:
        await interaction.response.send_message(
            "Invalid target.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="💍 Marriage Proposal",
        description=f"{member.mention}, do you accept {interaction.user.mention}'s proposal?",
        color=discord.Color.pink()
    )

    view = ProposeView(interaction.user.id, member.id)

    await interaction.response.send_message(
        embed=embed,
        view=view
    )

    view.message = await interaction.original_response()

@bot.tree.command(name="marriage", description="See who is married to whom")
async def marriage(interaction: discord.Interaction, member: discord.Member = None):

    target_user = member or interaction.user

    user = get_user(target_user.id)

    if not user:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    partner_id = user.get("partner")

    if not partner_id:
        await interaction.response.send_message(
            f"{target_user.mention} is not married."
        )
        return

    embed = discord.Embed(
        title="💍 Marriage Status",
        description=f"{target_user.mention} ❤️ <@{partner_id}>",
        color=discord.Color.pink()
    )

    await interaction.response.send_message(embed=embed)

# -------------------- DIVORCE --------------------

@bot.tree.command(name="divorce", description="Divorce your partner")
async def divorce(interaction: discord.Interaction):

    user = get_user(interaction.user.id)

    if not user:
        await interaction.response.send_message(
            "Register first.",
            ephemeral=True
        )
        return

    partner_id = user.get("partner")

    if not partner_id:
        await interaction.response.send_message(
            "You are not married.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="💔 Divorce",
        description=f"{interaction.user.mention}, divorce <@{partner_id}>?",
        color=discord.Color.red()
    )

    view = DivorceView(interaction.user.id)

    await interaction.response.send_message(
        embed=embed,
        view=view
    )

    view.message = await interaction.original_response()

# -------------------- OWN --------------------

@bot.tree.command(name="own", description="Own someone")
async def own(interaction: discord.Interaction, member: discord.Member):

    proposer = get_user(interaction.user.id)
    target = get_user(member.id)

    if not proposer:
        await interaction.response.send_message(
            "Register first.",
            ephemeral=True
        )
        return

    if not target:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    if str(member.id) in proposer.get("owned", []):
        await interaction.response.send_message(
            "You already own this person.",
            ephemeral=True
        )
        return

    if str(member.id) in proposer.get("owners", []):
        await interaction.response.send_message(
            "You are owned by this person.",
            ephemeral=True
        )
        return

    if member.bot or member.id == interaction.user.id:
        await interaction.response.send_message(
            "Invalid target.",
            ephemeral=True
        )
        return

    embed = discord.Embed(
        title="👑 Ownership Proposal",
        description=f"{member.mention}, do you accept ownership from {interaction.user.mention}?",
        color=discord.Color.purple()
    )

    view = OwnView(interaction.user.id, member.id)

    await interaction.response.send_message(
        embed=embed,
        view=view
    )

    view.message = await interaction.original_response()


@bot.tree.command(name="disown", description="Remove someone you own")
async def disown(interaction: discord.Interaction, member: discord.Member):

    user = get_user(interaction.user.id)
    target = get_user(member.id)

    if not user:
        await interaction.response.send_message(
            "Register first.",
            ephemeral=True
        )
        return

    if not target:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    if str(member.id) not in user.get("owned", []):
        await interaction.response.send_message(
            "You do not own this person.",
            ephemeral=True
        )
        return

    remove_from_list(interaction.user.id, "owned", member.id)
    remove_from_list(member.id, "owners", interaction.user.id)

    await interaction.response.send_message(
        f"💔 You have disowned {member.mention}."
    )

@bot.tree.command(name="leaveowner", description="Leave one of your owners")
async def leaveowner(interaction: discord.Interaction, member: discord.Member):

    user = get_user(interaction.user.id)
    target = get_user(member.id)

    if not user:
        await interaction.response.send_message(
            "Register first.",
            ephemeral=True
        )
        return

    if not target:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    if str(member.id) not in user.get("owners", []):
        await interaction.response.send_message(
            "This user does not own you.",
            ephemeral=True
        )
        return

    remove_from_list(interaction.user.id, "owners", member.id)
    remove_from_list(member.id, "owned", interaction.user.id)

    await interaction.response.send_message(
        f"💔 You have left {member.mention}."
    )


# -------------------- PETS --------------------

@bot.tree.command(name="pets", description="See owned users")
async def pets(interaction: discord.Interaction, member: discord.Member = None):

    target_user = member or interaction.user

    user = get_user(target_user.id)

    if not user:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    owned = user.get("owned", [])

    if not owned:
        await interaction.response.send_message(
            f"{target_user.mention} owns nobody."
        )
        return

    mentions = [f"<@{uid}>" for uid in owned]

    embed = discord.Embed(
        title="🐾 Owned Users",
        description="\n".join(mentions),
        color=discord.Color.purple()
    )

    await interaction.response.send_message(embed=embed)

# -------------------- OWNERS --------------------

@bot.tree.command(name="owners", description="See owners")
async def owners(interaction: discord.Interaction, member: discord.Member = None):

    target_user = member or interaction.user

    user = get_user(target_user.id)

    if not user:
        await interaction.response.send_message(
            "That user is not registered.",
            ephemeral=True
        )
        return

    owners_list = user.get("owners", [])

    if not owners_list:
        await interaction.response.send_message(
            f"{target_user.mention} has no owners."
        )
        return

    mentions = [f"<@{uid}>" for uid in owners_list]

    embed = discord.Embed(
        title="👑 Owners",
        description="\n".join(mentions),
        color=discord.Color.gold()
    )

    await interaction.response.send_message(embed=embed)

# -------------------- LEADERBOARD --------------------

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
async def leaderboard(
    interaction: discord.Interaction,
    category: app_commands.Choice[str]
):

    all_users = list(users_collection.find())

    leaderboard_data = []

    for user_data in all_users:

        user_id = user_data["_id"]

        if category.value == "pets_owned":
            value = len(user_data.get("owned", []))

        elif category.value == "owners_count":
            value = len(user_data.get("owners", []))

        else:
            value = user_data.get(category.value, 0)

        leaderboard_data.append((user_id, value))

    leaderboard_data.sort(key=lambda x: x[1], reverse=True)

    top_users = leaderboard_data[:10]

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

# -------------------- ROLE SELECT --------------------

class RoleSelect(discord.ui.Select):

    def __init__(self, user_id):

        self.user_id = user_id

        options = [
            discord.SelectOption(label="White Boi"),
            discord.SelectOption(label="Black King"),
            discord.SelectOption(label="SnowBunny"),
        ]

        super().__init__(
            placeholder="Choose role...",
            options=options
        )

    async def callback(self, interaction: discord.Interaction):

        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "Not your menu.",
                ephemeral=True
            )
            return

        set_field(
            interaction.user.id,
            "role",
            self.values[0]
        )

        await interaction.response.send_message(
            f"Saved: {self.values[0]}",
            ephemeral=True
        )

# -------------------- ROLE VIEW --------------------

class RoleView(discord.ui.View):

    def __init__(self, user_id):
        super().__init__(timeout=60)

        self.add_item(RoleSelect(user_id))

    async def on_timeout(self):

        for item in self.children:
            item.disabled = True

        if hasattr(self, "message"):
            await self.message.edit(
                content="⏰ This request expired.",
                view=self
            )

# -------------------- PROPOSE VIEW --------------------

class ProposeView(discord.ui.View):

    def __init__(self, proposer_id, target_id):

        super().__init__(timeout=60)

        self.proposer_id = proposer_id
        self.target_id = target_id

        self.responded = False

    async def interaction_check(self, interaction):

        if interaction.user.id != self.target_id:

            await interaction.response.send_message(
                "Not your proposal.",
                ephemeral=True
            )

            return False

        return True

    @discord.ui.button(label="Yes 💖", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):

        if self.responded:
            return

        set_field(
            self.proposer_id,
            "partner",
            str(self.target_id)
        )

        set_field(
            self.target_id,
            "partner",
            str(self.proposer_id)
        )

        self.responded = True

        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💖 <@{self.target_id}> accepted <@{self.proposer_id}>!",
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
            content=f"💔 <@{self.target_id}> rejected <@{self.proposer_id}>.",
            embed=None,
            view=self
        )

# -------------------- DIVORCE VIEW --------------------

class DivorceView(discord.ui.View):

    def __init__(self, divorcer_id):

        super().__init__(timeout=60)

        user = get_user(divorcer_id)

        self.divorcer_id = divorcer_id
        self.partner_id = user.get("partner")

        self.responded = False

    async def interaction_check(self, interaction):

        if interaction.user.id != self.divorcer_id:

            await interaction.response.send_message(
                "Not your prompt.",
                ephemeral=True
            )

            return False

        return True

    @discord.ui.button(label="Yes 💔", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):

        if self.responded:
            return

        set_field(self.divorcer_id, "partner", None)
        set_field(self.partner_id, "partner", None)

        self.responded = True

        for item in self.children:
            item.disabled = True

        await interaction.response.edit_message(
            content=f"💔 <@{self.divorcer_id}> divorced <@{self.partner_id}>",
            embed=None,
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

            await interaction.response.send_message(
                "Not your proposal.",
                ephemeral=True
            )

            return False

        return True

    @discord.ui.button(label="Yes 💖", style=discord.ButtonStyle.success)
    async def accept(self, interaction, button):

        if self.responded:
            return

        add_to_list(
            self.proposer_id,
            "owned",
            self.target_id
        )

        add_to_list(
            self.target_id,
            "owners",
            self.proposer_id
        )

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
            content=f"💔 <@{self.target_id}> rejected <@{self.proposer_id}>.",
            embed=None,
            view=self
        )

# -------------------- ROLEPLAY COMMANDS --------------------


def get_random_gif(command_name: str):

    rp_command = rp_collection.find_one({
        "_id": command_name
    })

    if not rp_command:
        return None

    gifs = rp_command.get("gifs", [])

    if not gifs:
        return None

    return random.choice(gifs)

def add_gif(command_name: str, gif_url: str):

    rp_collection.update_one(
        {"_id": command_name},
        {"$addToSet": {"gifs": gif_url}},
        upsert=True
    )

def remove_gif(command_name: str, gif_url: str):

    rp_collection.update_one(
        {"_id": command_name},
        {"$pull": {"gifs": gif_url}}
    )

@bot.tree.command(name="addgif", description="Add gif to RP command")
async def addgif(
    interaction: discord.Interaction,
    command: str,
    gif_url: str
):

    add_gif(command, gif_url)

    await interaction.response.send_message(
        f"Added GIF to `{command}`"
    )



@bot.tree.command(name="cuckkiss", description="Kiss your cuck")
async def cuckkiss(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("cuckkiss")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> kisses her cucky <@{member.id}>",
        description=f"{interaction.user.mention} kisses her cucky {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Submission")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="anal", description="get fucked anally by your bull")
async def anal(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("anal")

    # increase stats
    increment_stat(interaction.user.id, "dominance", 2)
    increment_stat(member.id, "submission", 2)

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> fucks <@{member.id}>'s ass",
        description=f"{interaction.user.mention} fucks {member.mention}'s ass!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+2 Dominance | +2 Submission")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="analcreampie", description="Get a creampie during anal")
async def analcreampie(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("analcreampie")

    # increase stats
    increment_stat(interaction.user.id, "dominance", 2)
    increment_stat(member.id, "submission", 2)
    increment_stat(member.id, "times_used")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> gets a creampie from <@{member.id}>",
        description=f"{interaction.user.mention} gets a creampie from {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+2 Dominance | +2 Submission , +1 Times Used")

    await interaction.response.send_message(embed=embed)



@bot.tree.command(name="bunnytrain", description="train yourself for bbc")
async def bunnytrain(interaction: discord.Interaction):

    
    actor = get_user(interaction.user.id)

    

    gif_url = get_random_gif("bunnytrain")

    # increase stats
    increment_stat(interaction.user.id, "submission", 2)

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> Trains Herself for BBC",
        description=f"{interaction.user.mention} trains herself for BBC!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+2 Submission")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="cockslap", description="cockslap your slut")
async def cockslap(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("cockslap")

    # increase stats
    increment_stat(interaction.user.id, "dominance", 2)
    increment_stat(member.id, "submission")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> slaps his cock at <@{member.id}>",
        description=f"{interaction.user.mention} slaps his cock at {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+2 Dominance | +1 Submission")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="creampie", description="creampie the slut!")
async def creampie(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("creampie")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")
    increment_stat(member.id, "times_used")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> creampie's her cucky <@{member.id}>",
        description=f"{interaction.user.mention} creampie's her cucky {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Submission , +1 Times Used")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="deepthroat", description="deepthroat your bull")
async def deepthroat(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("deepthroat")

    # increase stats
    increment_stat(interaction.user.id, "submission", 2)
    increment_stat(member.id, "dominance", 1)

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> deepthroats her bull <@{member.id}>",
        description=f"{interaction.user.mention} deepthroats her bull {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+2 Submission | +1 Dominance")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="facefuck", description="facefuck your slut")
async def facefuck(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("facefuck")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")
    increment_stat(member.id, "times_used")
    embed = discord.Embed(
        title=f"<@{interaction.user.id}> facefucks  <@{member.id}>",
        description=f"{interaction.user.mention} facefucks {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Submission , +1 Times Used")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="facial", description="give your slut a facial")
async def facial(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("facial")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")
    increment_stat(member.id, "times_used")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> gives her a facial <@{member.id}>",
        description=f"{interaction.user.mention} gives her a facial {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Submission , +1 Times Used")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="fuck", description="fuck your slut")
async def fuck(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("fuck")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> fucks <@{member.id}>",
        description=f"{interaction.user.mention} fucks {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Submission")

    await interaction.response.send_message(embed=embed)


@bot.tree.command(name="kisscock", description="Kiss your bulls cock")
async def kisscock(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("kisscock")

    # increase stats
    increment_stat(member.id, "submission", 3)

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> kisses the cock of <@{member.id}>",
        description=f"{interaction.user.mention} kisses the cock of {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="| +3 Submission")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="rim", description="rim your bull")
async def rim(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("rim")

    # increase stats
    increment_stat(interaction.user.id, "nasty", 3)
    increment_stat(member.id, "nasty")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> rims <@{member.id}>",
        description=f"{interaction.user.mention} rims {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+3 Nasty | +1 Nasty")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="bullshowoff", description="bull shows himself off")
async def bullshowoff(interaction: discord.Interaction):


    actor = get_user(interaction.user.id)


    gif_url = get_random_gif("bullshowoff")

    # increase stats
    increment_stat(interaction.user.id, "dominance", 2)


    embed = discord.Embed(
        title=f"<@{interaction.user.id}> shows off himself off",
        description=f"{interaction.user.mention} shows off himself off",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+2 Dominance |")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="spank", description="Spank someone")
async def spank(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("spank")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> spanks <@{member.id}>",
        description=f"{interaction.user.mention} spanks {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Submission")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="spit", description="Spit on someone")
async def spit(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("spit")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "humiliation")
    increment_stat(interaction.user.id, "nasty")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> spits on <@{member.id}>",
        description=f"{interaction.user.mention} spits on {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Humiliation , +1 Nasty")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="swallow", description="Swallow your bull's cum")
async def swallow(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("swallow")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(member.id, "submission")
    increment_stat(member.id, "times_used")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> swallows <@{member.id}>'s cum",
        description=f"{interaction.user.mention} swallows {member.mention}'s cum!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance | +1 Times Used, +1 Submission")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="watersports", description="perform watersports on your slut")
async def watersports(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("watersports")

    # increase stats
    increment_stat(interaction.user.id, "dominance")
    increment_stat(interaction.user.id, "nasty")
    increment_stat(member.id, "nasty", 2)
    increment_stat(member.id, "humiliation")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> performs watersports on <@{member.id}>",
        description=f"{interaction.user.mention} performs watersports on {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+1 Dominance, +1 Nasty | +2 Nasty, +1 Humiliation")

    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="cleanup", description="perform cleanup on a user")
async def cleanup(interaction: discord.Interaction, member: discord.Member):

    if member.bot:
        await interaction.response.send_message(
            "You can't use this on bots.",
            ephemeral=True
        )
        return

    actor = get_user(interaction.user.id)
    target = get_user(member.id)

    if not actor or not target:
        await interaction.response.send_message(
            "Both users must be registered.",
            ephemeral=True
        )
        return

    gif_url = get_random_gif("cleanup")

    # increase stats
    increment_stat(interaction.user.id, "humiliation", 3)
    increment_stat(interaction.user.id, "creampies_cleaned")

    embed = discord.Embed(
        title=f"<@{interaction.user.id}> cleans up after <@{member.id}>",
        description=f"{interaction.user.mention} cleans up after {member.mention}!",
        color=discord.Color.red()
    )

    if gif_url:
        embed.set_image(url=gif_url)

    embed.set_footer(text="+3 Humiliation +1 Creampies Cleaned")

    await interaction.response.send_message(embed=embed)


# -------------------- RUN --------------------

bot.run(
    DISCORD_TOKEN,
    log_handler=handler,
    log_level=logging.DEBUG
)
