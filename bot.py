import os
import discord
from discord.ext import commands
from flask import Flask, request
from threading import Thread
from dotenv import load_dotenv
import secrets
import asyncio

# Load environment variables
load_dotenv()
DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))
ROLE_ID = int(os.getenv("ROLE_ID"))
PORT = int(os.getenv("PORT", 5000))
LOOTLABS_LINK = os.getenv("LOOTLABS_LINK")

# --- Discord setup ---
intents = discord.Intents.default()
intents.message_content = True      # 👈 important for prefix commands
intents.guilds = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents)

# --- Flask app ---
app = Flask(__name__)
user_tokens = {}

@app.route("/lootlabs-postback")
def lootlabs_postback():
    token = request.args.get("click_id")
    if not token or token not in user_tokens:
        return "Invalid or missing token", 400
    user_id = user_tokens[token]
    del user_tokens[token]
    asyncio.run_coroutine_threadsafe(give_reward(user_id), bot.loop)
    return "OK", 200

async def give_reward(user_id: int):
    guild = bot.get_guild(GUILD_ID)
    if guild is None:
        print("❌ Guild not found.")
        return
    member = guild.get_member(user_id)
    role = guild.get_role(ROLE_ID)
    if not member or not role:
        print("❌ Member or role not found.")
        return
    try:
        await member.add_roles(role, reason="Completed LootLabs offer")
        await member.send(f"🎉 You’ve earned **{role.name}** for completing the offer!")
        print(f"✅ Gave role {role.name} to {member}")
    except Exception as e:
        print(f"❌ Error: {e}")

def run_flask():
    app.run(host="0.0.0.0", port=PORT)

def start_webserver():
    thread = Thread(target=run_flask)
    thread.daemon = True
    thread.start()

@bot.command()
async def debugroles(ctx):
    """Debug which roles the bot can assign."""
    guild = ctx.guild
    me = guild.me  # the bot's Member object
    roles = guild.roles

    embed = discord.Embed(title="🔍 Role Debug Info", color=discord.Color.blurple())
    embed.add_field(name="Bot Name", value=me.display_name, inline=False)
    embed.add_field(name="Bot Top Role", value=me.top_role.name, inline=False)

    assignable = []
    unassignable = []

    for role in roles:
        if role < me.top_role and role != guild.default_role:
            assignable.append(role.name)
        else:
            unassignable.append(role.name)

    embed.add_field(name="✅ Can Assign", value=", ".join(assignable) or "None", inline=False)
    embed.add_field(name="❌ Cannot Assign", value=", ".join(unassignable) or "None", inline=False)

    await ctx.send(embed=embed)



@bot.event
async def on_ready():
    start_webserver()
    print(f"✅ Logged in as {bot.user}")
    print(f"🌐 Flask running on port {PORT}")

@bot.command()
async def earn(ctx):
    """Generate a LootLabs link for the user."""
    token = secrets.token_hex(8)
    user_tokens[token] = ctx.author.id
    link = f"{LOOTLABS_LINK}&puid={token}"
    await ctx.send(f"💰 {ctx.author.mention}, complete this link to earn your reward:\n{link}")

bot.run(DISCORD_TOKEN)
