import os
import discord

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

intents = discord.Intents.default()
client = discord.Client(intents=intents)

@client.event
async def on_ready():
    print(f"Bot online: {client.user}")
    channel = client.get_channel(CHANNEL_ID)
    if channel:
        await channel.send("TikTok Tracker is online!")

client.run(TOKEN)
