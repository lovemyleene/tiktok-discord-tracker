
import os
import discord

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

previous_count = None

@client.event
async def on_ready():
    print(f"Bot online: {client.user}")
    channel = client.get_channel(CHANNEL_ID)
    if channel:
        await channel.send("TikTok Tracker is online! Send !count followed by the latest follower count.")

@client.event
async def on_message(message):
    global previous_count

    if message.author.bot or message.channel.id != CHANNEL_ID:
        return

    if not message.content.startswith("!count "):
        return

    try:
        new_count = int(message.content.split()[1])
        if new_count < 0:
            raise ValueError
    except (ValueError, IndexError):
        await message.channel.send("Please use: !count 12345")
        return

    if previous_count is None:
        previous_count = new_count
        await message.channel.send(f"Starting count saved: {new_count:,} followers.")
        return

    difference = new_count - previous_count
    previous_count = new_count

    if difference > 0:
        await message.channel.send(f"📈 @ooska.rr gained {difference:,} followers! New count: {new_count:,}.")
    elif difference < 0:
        await message.channel.send(f"📉 @ooska.rr lost {abs(difference):,} followers. New count: {new_count:,}.")
    else:
        await message.channel.send(f"No change! Still at {new_count:,} followers.")

client.run(TOKEN)
