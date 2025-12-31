import discord
from discord import app_commands
from discord.ext import commands, tasks
import time
import asyncio
import yt_dlp
import dotenv
import os
from dotenv import load_dotenv

from keep_alive import keep_alive

load_dotenv()

TOKEN = os.getenv('TOKEN_DISCORD')

intents = discord.Intents.default()
intents.members = True
intents.messages = True
intents.message_content = True  

bot = commands.Bot(command_prefix="!", intents=intents)
start_time = time.time()


message_counts = {}
message_logs = {}
protected_guilds = set()


def date_francaise(dt):
    mois = {
        1: "janvier", 2: "février", 3: "mars", 4: "avril", 5: "mai", 6: "juin",
        7: "juillet", 8: "août", 9: "septembre", 10: "octobre", 11: "novembre", 12: "décembre"
    }
    return f"{dt.day} {mois[dt.month]} {dt.year} à {dt.hour}h{dt.minute:02d}"


@bot.event
async def on_ready():
    print(f"Connecté en tant que {bot.user} (ID: {bot.user.id})")
    try:
        synced = await bot.tree.sync()
        print(f"Commandes slash synchronisées : {len(synced)}")
    except Exception as e:
        print(f"Erreur de synchronisation : {e}")


#################### COMMANDES BASIQUES : /status, /userinfo, /serverinfo, /help ###############################


@bot.tree.command(name="status", description="Affiche le statut et uptime du bot")
async def status(interaction: discord.Interaction):
    uptime_seconds = int(time.time() - start_time)
    hours, remainder = divmod(uptime_seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    uptime_str = f"{hours}h {minutes}m {seconds}s"

    guild_count = len(bot.guilds)
    user_count = sum(guild.member_count for guild in bot.guilds)

    embed = discord.Embed(
        title="🤖 Statut du bot",
        color=discord.Color.green()
    )
    embed.add_field(name="Uptime", value=uptime_str, inline=True)
    embed.add_field(name="Serveurs", value=str(guild_count), inline=True)
    embed.add_field(name="Utilisateurs", value=str(user_count), inline=True)
    embed.set_footer(text=f"Demandé par {interaction.user}", icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed)


############################ COMMANDE /userinfo ###############################


@bot.tree.command(name="userinfo", description="Affiche les infos d'un utilisateur du serveur")
@app_commands.describe(utilisateur="L'utilisateur à inspecter")
async def userinfo(interaction: discord.Interaction, utilisateur: discord.Member):
    banner_url = utilisateur.banner.url if utilisateur.banner else None
    join_date = date_francaise(utilisateur.joined_at) if utilisateur.joined_at else "Inconnue"
    creation_date = date_francaise(utilisateur.created_at)
    roles = [role.mention for role in utilisateur.roles if role != interaction.guild.default_role]
    roles_str = ", ".join(roles) if roles else "Aucun role"
    statut = str(utilisateur.status).capitalize()

    embed = discord.Embed(
        title=f"👤 Informations sur {utilisateur.display_name}",
        color=utilisateur.top_role.color if utilisateur.top_role.color.value else discord.Color.blue()
    )
    embed.set_thumbnail(url=utilisateur.display_avatar.url)

    embed.add_field(name="Nom d'utilisateur", value=f"{utilisateur}", inline=True)
    embed.add_field(name="ID", value=utilisateur.id, inline=True)
    embed.add_field(name="Statut", value=statut, inline=True)

    embed.add_field(name="Créé le", value=creation_date, inline=False)
    embed.add_field(name="Arrivé sur le serveur", value=join_date, inline=False)
    embed.add_field(name="Rôles", value=roles_str, inline=False)
    embed.add_field(name="Avatar", value=f"[Lien direct]({utilisateur.display_avatar.url})", inline=False)

    if banner_url:
        embed.add_field(name="Bannière", value=f"[Lien direct]({banner_url})", inline=False)
        embed.set_image(url=banner_url)

    await interaction.response.send_message(embed=embed)


############################ COMMANDE /serverinfo ###############################


@bot.tree.command(name="serverinfo", description="Affiche les informations du serveur")
async def serverinfo(interaction: discord.Interaction):
    guild = interaction.guild

    if not guild:
        await interaction.response.send_message("Cette commande doit être utilisée dans un serveur.", ephemeral=True)
        return

    created_at = date_francaise(guild.created_at)
    owner = guild.owner.mention if guild.owner else "Inconnu"

    embed = discord.Embed(
        title=f"📊 Informations sur le serveur : {guild.name}",
        color=discord.Color.green()
    )

    embed.set_thumbnail(url=guild.icon.url if guild.icon else discord.Embed.Empty)

    embed.add_field(name="Nom", value=guild.name, inline=True)
    embed.add_field(name="ID", value=guild.id, inline=True)
    embed.add_field(name="Propriétaire", value=owner, inline=True)

    embed.add_field(name="Créé le", value=created_at, inline=False)
    embed.add_field(name="Membres", value=guild.member_count, inline=True)
    embed.add_field(name="Rôles", value=len(guild.roles), inline=True)
    embed.add_field(name="Salons texte", value=len(guild.text_channels), inline=True)
    embed.add_field(name="Salons vocaux", value=len(guild.voice_channels), inline=True)

    await interaction.response.send_message(embed=embed)


############################ COMMANDE /help ###############################


@bot.tree.command(name="help", description="Affiche toutes les commandes disponibles du bot")
async def help_command(interaction: discord.Interaction):
    embed = discord.Embed(
        title="YBot",
        description="Voici la liste des commandes disponibles :",
        color=discord.Color.blurple()
    )
    embed.add_field(
        name="/help",
        value="📘 Affiche ce message d’aide",
        inline=False
    )
    embed.add_field(
        name="/status",
        value="🤖 Affiche le statut et temps d'activité du bot",
        inline=False
    )
    embed.add_field(
        name="/userinfo",
        value="👤 Affiche les infos d’un membre (ID, avatar, statut, rôles, etc)",
        inline=False
    )
    embed.add_field(
        name="/serverinfo",
        value="📊 Donne des infos sur le serveur Discord",
        inline=False
    )
    embed.add_field(
        name="/lookup (Beta version 1.0)",
        value="🔎 Lookup un utilisateur avec son ID (avatar/bannière/ect..)",
        inline=False
    )
    embed.add_field(
        name="####### ⚠️ (PERMISSIONS NÉCESSAIRES !) ⚠️ #######",
        value="⚠️ Toutes les commandes ci-dessous nécessitent des permissions ⚠️",
        inline=False
    )
    embed.add_field(
        name="/lock",
        value="🔒 Verrouille le channel (permissions nécessaire)",
        inline=False
    )
    embed.add_field(
        name="/unlock",
        value="🔓 Déverrouille le channel (permissions nécessaire)",
        inline=False
    )
    embed.add_field(
        name="/clearchannel",
        value="🧹 Supprime tout les messages du channel (permissions nécessaire)",
        inline=False
    )
    embed.add_field(
        name="/clear",
        value="🧹 Supprime un nombre precis de messages (ex : /clear 4) (permissions nécessaire)",
        inline=False
    )
    embed.add_field(
        name="!addrole",
        value="➕ Ajoute un role a l’utilisateur choisi (permissions nécessaire)",
        inline=False
    )
    embed.add_field(
        name="!removerole",
        value="➖ Retire un role a l’utilisateur choisi (permissions nécessaire)",
        inline=False
    )           
    embed.add_field(
        name="/addprotect (Beta version 1.0)",
        value="🛡️ Active la protection maximale du bot (permissions nécessaire)",
        inline=False
    )
    embed.add_field(
        name="/removeprotect (Beta version 1.0)",
        value="🔓 Désactive toutes les protections du bot (permissions nécessaire)",
        inline=False
    ) 


    embed.set_footer(text=f"Demandé par la ptite fripouille {interaction.user.name}", icon_url=interaction.user.display_avatar.url)

    await interaction.response.send_message(embed=embed, ephemeral=False)


############################# activiter (fix) ############################## 


@bot.tree.command(name="activite", description="Top messages")
async def activite(interaction: discord.Interaction):
    if not message_counts:
        await interaction.response.send_message("Aucune donnée.")
        return

    sorted_users = sorted(message_counts.items(), key=lambda x: x[1], reverse=True)[:5]
    desc = ""
    for uid, count in sorted_users:
        member = interaction.guild.get_member(uid)
        if member:
            desc += f"**{member.display_name}** : {count}\n"

    embed = discord.Embed(title="📊 Top activité", description=desc)
    await interaction.response.send_message(embed=embed)


########################### clearchannel ##############################  (perm admin only)


@bot.tree.command(name="clearchannel", description="Supprime tous les messages du salon")
@app_commands.checks.has_permissions(administrator=True)
async def clearchannel(interaction: discord.Interaction):
    await interaction.response.defer(thinking=True)

    channel = interaction.channel

    
    channel_name = channel.name
    category = channel.category
    position = channel.position
    overwrites = channel.overwrites

    
    await channel.delete()

    
    new_channel = await interaction.guild.create_text_channel(
        name=channel_name,
        category=category,
        position=position,
        overwrites=overwrites
    )

    await new_channel.send(f"Le salon a été nettoyé par {interaction.user.mention}")


@clearchannel.error
async def clearchannel_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.errors.MissingPermissions):
        await interaction.response.send_message("Tu n'as pas la permission d'utiliser cette commande.", ephemeral=True)
    else:
        await interaction.response.send_message("Une erreur est survenue.", ephemeral=True)  


########################## lock / unlock ##############################  (perm admin only)


@bot.tree.command(name="lock", description="Verrouille le salon actuel pour @everyone")
async def lock(interaction: discord.Interaction):
    
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("Tu n'as pas la permission de verrouiller ce salon.", ephemeral=True)
        return

    channel = interaction.channel
    overwrite = channel.overwrites_for(interaction.guild.default_role)
    overwrite.send_messages = False

    try:
        await channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
        await interaction.response.send_message(f"Le salon {channel.mention} est maintenant verrouillé.", ephemeral=False)
    except Exception as e:
        await interaction.response.send_message(f"Erreur lors du verrouillage : {e}", ephemeral=True)


@bot.tree.command(name="unlock", description="Déverrouille le salon actuel pour @everyone")
async def unlock(interaction: discord.Interaction):
    
    if not interaction.user.guild_permissions.manage_channels:
        await interaction.response.send_message("Tu n'as pas la permission de déverrouiller ce salon.", ephemeral=True)
        return

    channel = interaction.channel
    overwrite = channel.overwrites_for(interaction.guild.default_role)
    overwrite.send_messages = True

    try:
        await channel.set_permissions(interaction.guild.default_role, overwrite=overwrite)
        await interaction.response.send_message(f"Le salon {channel.mention} est maintenant déverrouillé.", ephemeral=False)
    except Exception as e:
        await interaction.response.send_message(f"Erreur lors du déverrouillage : {e}", ephemeral=True)


############################## réponse msg ################################


@bot.event
async def on_message(message):
    if message.author.bot or not message.guild:
        return

    message_counts[message.author.id] = message_counts.get(message.author.id, 0) + 1

    # anti spam (si protection active)
    if message.guild.id in protected_guilds:
        user_id = message.author.id
        now = time.time()

        if user_id not in message_logs:
            message_logs[user_id] = []

        message_logs[user_id].append(now)
        message_logs[user_id] = [
            t for t in message_logs[user_id] if now - t <= 5
        ]

        if len(message_logs[user_id]) > 5:
            await message.delete()
            if message.author.timed_out_until is None:
                await message.author.timeout(
                    discord.utils.utcnow() + datetime.timedelta(seconds=10),
                    reason="Spam détecté"
                )
            return

    réponses = {
        "tg": "toi tg",
        "salut": "bien le s ?",
        "botoff": "**Bot OFF ❌**",
        "boton": "**Bot ON ✅**",
        "nano": "la tete dma merrr",
    }

    contenu = message.content.lower()

    for mot, réponse in réponses.items():
        if mot in contenu and réponse.strip():
            await message.channel.send(réponse)
            break

    # OBLIGATOIRE POUR QUE !addrole FONCTIONNE
    await bot.process_commands(message)


############################ lookup (avatar/banniere) #############################


@bot.tree.command(name="lookup", description="Lookup un utilisateur Discord grâce à son ID")
@app_commands.describe(id="L'ID du compte à inspecter")
async def lookup(interaction: discord.Interaction, id: str):

    try:
        user = await bot.fetch_user(id)
    except:
        await interaction.response.send_message(
            "❌ Impossible de trouver cet utilisateur. Vérifie l'ID.",
            ephemeral=True
        )
        return
    
    avatar = user.avatar.url if user.avatar else None
    banner = user.banner.url if user.banner else None

    embed = discord.Embed(
        title=f"🔍 Lookup de {user}",
        color=discord.Color.blurple()
    )

    embed.add_field(name="🆔 ID", value=user.id, inline=True)
    embed.add_field(name="👤 Nom", value=user.name, inline=True)
    embed.add_field(name="🏷 Tag", value=str(user), inline=True)

    embed.add_field(
        name="📅 Création du compte",
        value=f"<t:{int(user.created_at.timestamp())}:F>",
        inline=False
    )

    embed.add_field(
        name="🎨 Bannière",
        value=banner if banner else "Aucune bannière",
        inline=False
    )

    if avatar:
        embed.set_thumbnail(url=avatar)

    if banner:
        embed.set_image(url=banner)

    await interaction.response.send_message(embed=embed) 


##################################### add/remove protect (new) ###################################


@bot.tree.command(name="addprotect", description="Active la protection maximale du bot")
@app_commands.checks.has_permissions(administrator=True)
async def addprotect(interaction: discord.Interaction):
    protected_guilds.add(interaction.guild.id)
    await interaction.response.send_message(
        "🛡️ Protection maximale activée.",
        ephemeral=True
    )


@bot.tree.command(name="removeprotect", description="Désactive toutes les protections du bot")
@app_commands.checks.has_permissions(administrator=True)
async def removeprotect(interaction: discord.Interaction):
    protected_guilds.discard(interaction.guild.id)
    await interaction.response.send_message(
        "⚠️ Toutes les protections ont été désactivées.",
        ephemeral=True
    )


################################################### !addrole !removerole (new) ########################################


@bot.command(name="addrole")
@commands.has_permissions(manage_roles=True)
async def addrole(ctx, member: discord.Member, *, role_name: str):
    role_special = discord.utils.get(ctx.guild.roles, name="!addrole")
    if role_special not in ctx.author.roles:
        await ctx.send("Tu n'as pas le role nécessaire pour utiliser cette commande.")
        return

    guild = ctx.guild
    role = discord.utils.find(lambda r: r.name.lower() == role_name.lower(), guild.roles)
    if role is None:
        await ctx.send(f"Role '{role_name}' introuvable.")
        return
    try:
        await member.add_roles(role)
        await ctx.send(f"Le role {role.name} a été ajouté à {member.mention}")
    except discord.Forbidden:
        await ctx.send("Je n'ai pas la permission d'ajouter ce rôle.")
    except Exception as e:
        await ctx.send(f"Une erreur est survenue : {e}")


@bot.command(name="removerole")
@commands.has_permissions(manage_roles=True)
async def removerole(ctx, member: discord.Member, *, role_name: str):
    role_special = discord.utils.get(ctx.guild.roles, name="!removerole")
    if role_special not in ctx.author.roles:
        await ctx.send("Tu n'as pas le role nécessaire pour utiliser cette commande.")
        return

    guild = ctx.guild
    role = discord.utils.find(lambda r: r.name.lower() == role_name.lower(), guild.roles)
    if role is None:
        await ctx.send(f"Role '{role_name}' introuvable.")
        return
    try:
        await member.remove_roles(role)
        await ctx.send(f"Le role {role.name} a été retiré de {member.mention}")
    except discord.Forbidden:
        await ctx.send("Je n'ai pas la permission de retirer ce role.")
    except Exception as e:
        await ctx.send(f"Une erreur est survenue : {e}")


############################ /clear (new) ###############################


@bot.tree.command(name="clear", description="Supprime un nombre de messages dans le salon")
@app_commands.describe(nombre="Nombre de messages à supprimer (max 100)")
@app_commands.checks.has_permissions(manage_messages=True)
async def clear(interaction: discord.Interaction, nombre: int):

    if nombre <= 0:
        await interaction.response.send_message(
            "Le nombre doit être supérieur à 0.",
            ephemeral=True
        )
        return

    if nombre > 100:
        await interaction.response.send_message(
            "Tu ne peux pas supprimer plus de 100 messages à la fois.",
            ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)

    deleted = await interaction.channel.purge(limit=nombre)

    await interaction.followup.send(
        f"**{len(deleted)} messages supprimés** dans {interaction.channel.mention}",
        ephemeral=True
    )


@clear.error
async def clear_error(interaction: discord.Interaction, error):
    if isinstance(error, app_commands.errors.MissingPermissions):
        await interaction.response.send_message(
            "Tu n'as pas la permission de supprimer des messages.",
            ephemeral=True
        )
    else:
        await interaction.response.send_message(
            "Une erreur est survenue.",
            ephemeral=True
        )


#################################################### FIN DU BOT #################################################


################################################################################################################# 
########################################     #     #  #     #    # #      #######################################      
########################################     ##   ##  #     #  #     #    #######################################
########################################     # # # #  #  #  #  #     #    #######################################
########################################     #  #  #  #  #  #  #     #    #######################################
########################################     #     #  #  #  #  #   # #    #######################################
########################################     #     #  #  #  #  #    ##    #######################################
########################################     #     #   ## ##    ##### #   #######################################
#################################################################################################################

keep_alive()
token = os.environ["TOKEN_DISCORD"]

bot.run(token)