
import os
import sqlite3
import discord
from discord.ext import tasks
from datetime import datetime, timedelta, timezone

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

DB = "tracker.db"
ACCOUNT = "@ooska.rr"

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

alert_threshold = 5
milestones = [10000, 20000, 30000, 50000, 75000, 100000]


def connect_db():
    return sqlite3.connect(DB)


def setup_database():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS counts (
                count INTEGER,
                recorded TEXT
            )
        """)


def latest_count():
    with connect_db() as db:
        row = db.execute(
            "SELECT count FROM counts ORDER BY rowid DESC LIMIT 1"
        ).fetchone()
        return row[0] if row else None


def save_count(count):
    now = datetime.now(timezone.utc).isoformat()
    with connect_db() as db:
        db.execute(
            "INSERT INTO counts VALUES (?, ?)",
            (count, now)
        )


def get_history():
    with connect_db() as db:
        return db.execute(
            "SELECT count, recorded FROM counts ORDER BY rowid DESC LIMIT 10"
        ).fetchall()


def stats_since(days):
    cutoff = (
        datetime.now(timezone.utc) - timedelta(days=days)
    ).isoformat()

    with connect_db() as db:
        rows = db.execute(
            "SELECT count FROM counts WHERE recorded >= ? ORDER BY rowid",
            (cutoff,)
        ).fetchall()

    if len(rows) < 2:
        return None

    return rows[-1][0] - rows[0][0]


@client.event
async def on_ready():
    setup_database()
    print(f"Online: {client.user}")

    channel = client.get_channel(CHANNEL_ID)
    if channel:
        await channel.send(
            "✅ TikTok Tracker online! Use !helptracker for commands."
        )

    if not reminder.is_running():
        reminder.start()


@tasks.loop(hours=3)
async def reminder():
    channel = client.get_channel(CHANNEL_ID)
    if channel:
        await channel.send(
            f"⏰ Check {ACCOUNT}'s public follower count and update "
            "using `!count 12345`."
        )


@client.event
async def on_message(message):
    global alert_threshold

    if message.author.bot or message.channel.id != CHANNEL_ID:
        return

    content = message.content.strip()
    parts = content.split()

    if not parts:
        return

    command = parts[0].lower()

    if command == "!helptracker":
        await message.channel.send(
            "**TikTok Tracker commands**\n"
            "`!count 12345` — update follower count\n"
            "`!stats` — growth statistics\n"
            "`!history` — last 10 updates\n"
            "`!alert 10` — set gain/loss alert threshold\n"
            "`!report` — daily, weekly and monthly growth"
        )

    elif command == "!count":
        try:
            new_count = int(parts[1])
            if new_count < 0:
                raise ValueError
        except (IndexError, ValueError):
            await message.channel.send("Use: `!count 12345`")
            return

        old_count = latest_count()
        save_count(new_count)

        if old_count is None:
            await message.channel.send(
                f"📊 Starting count saved: **{new_count:,}**"
            )
            return

        difference = new_count - old_count

        if difference > 0:
            await message.channel.send(
                f"📈 {ACCOUNT} gained **{difference:,}** followers!\n"
                f"New total: **{new_count:,}**"
            )
        elif difference < 0:
            await message.channel.send(
                f"📉 {ACCOUNT} lost **{abs(difference):,}** followers.\n"
                f"New total: **{new_count:,}**"
            )
        else:
            await message.channel.send(
                f"➖ No change. Still at **{new_count:,}**."
            )

        if abs(difference) >= alert_threshold and difference != 0:
            await message.channel.send(
                f"🔔 Custom alert: change of at least "
                f"{alert_threshold:,} followers detected!"
            )

        for milestone in milestones:
            if old_count < milestone <= new_count:
                await message.channel.send(
                    f"🎉 MILESTONE! {ACCOUNT} reached "
                    f"**{milestone:,} followers!**"
                )

    elif command == "!alert":
        try:
            alert_threshold = int(parts[1])
            if alert_threshold < 1:
                raise ValueError
            await message.channel.send(
                f"🔔 Custom alert threshold set to "
                f"{alert_threshold:,} followers."
            )
        except (IndexError, ValueError):
            await message.channel.send("Use: `!alert 10`")

    elif command == "!history":
        rows = get_history()
        if not rows:
            await message.channel.send("No history yet.")
            return

        output = "**Recent follower history**\n"
        for count, recorded in rows:
            output += f"• {count:,} — {recorded[:19]}\n"

        await message.channel.send(output)

    elif command == "!stats":
        count = latest_count()
        if count is None:
            await message.channel.send("No count saved yet.")
            return

        await message.channel.send(
            f"**{ACCOUNT} statistics**\n"
            f"Current recorded count: **{count:,}**"
        )

    elif command == "!report":
        daily = stats_since(1)
        weekly = stats_since(7)
        monthly = stats_since(30)

        def show(value):
            return f"{value:+,}" if value is not None else "Not enough data"

        await message.channel.send(
            f"📊 **{ACCOUNT} Growth Report**\n"
            f"Daily: {show(daily)}\n"
            f"Weekly: {show(weekly)}\n"
            f"Monthly: {show(monthly)}"
        )


client.run(TOKEN)
