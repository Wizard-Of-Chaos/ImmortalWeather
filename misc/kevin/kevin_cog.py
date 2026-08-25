import discord as dc
from discord.ext import commands
from discord import app_commands
from datetime import datetime
import aiohttp
import os
from os import listdir
from os.path import isfile, join
from PIL import Image, ImageFile
import imageio
import asyncio

ImageFile.LOAD_TRUNCATED_IMAGES = True

_KVN_LOCAL_IP:str = "http://192.168.0.230"

KEVIN_LOCATION:str = "misc/kevin/shots/"
KEVIN_URL:str = f"{_KVN_LOCAL_IP}/kevin"

class KevinCog(commands.Cog):
    def __init__(self, bot):
        print("Initializing lime observation cog...")
        imageio.plugins.freeimage.download() #needed for gifs!
        self.bot = bot
        print("Lime observation ready!")

    def _get_kevin_files(self) -> list[str]:
        names = [f for f in listdir(KEVIN_LOCATION) if isfile(join(KEVIN_LOCATION, f))]
        ret:list[str] = []
        for name in names:
            ret.append(f"{KEVIN_LOCATION}/{name}")
        #print(ret)
        return ret

    def _most_recent_kevin(self) -> dc.File:
        latest = max(self._get_kevin_files(), key=os.path.getctime)
        return dc.File(latest)

    def _kevin_fname(self):
        return f"{KEVIN_LOCATION}kevin-{datetime.now().strftime("%s")}.jpg"

    def _shots_cleanup(self):
        kevinpic_count = len([name for name in os.listdir(KEVIN_LOCATION) if os.path.isfile(os.path.join(KEVIN_LOCATION, name))])
        #print(f"Kevin pic count: {kevinpic_count}")
        if kevinpic_count > 20:
            #print("Dropping oldest Kevin")
            oldest = min(self._get_kevin_files(), key=os.path.getctime)
            os.remove(oldest)

    def _flip_image(self, fname):
        img = Image.open(fname)
        final = img.transpose(method=Image.Transpose.FLIP_TOP_BOTTOM)
        img.close()
        final.save(fname)
        final.close()

    def _create_gif(self):
        folder:str = "misc/kevin/gif"
        files = self._get_kevin_files()
        ct:int = 0
        for file in files:
            try:
                img = Image.open(file)
                img = img.resize((400,300))
                img.save(f"{folder}/{ct}.jpg")
                img.close()
                ct += 1
            except Image.UnidentifiedImageError:
                print(f"img {file} failed to load")
                continue
        names = [f for f in listdir(folder) if isfile(join(folder, f))]
        giffiles:list[str] = []
        for name in names:
            giffiles.append(f"{folder}/{name}")

        images = []
        for name in giffiles:
            images.append(imageio.imread(name))
        imageio.mimsave("misc/kevin/kevin.gif", images, format="GIF-FI", loop=0)

    async def _error(self, msg:str, interaction:dc.Interaction):
        await interaction.followup.send(f"{msg} Here's the previous Kevin photo.", file=self._most_recent_kevin())

    @app_commands.command(name="kevin", description="Get Kevin's current status.")
    async def kevin(self, interaction: dc.Interaction):
        
        #await interaction.response.send_message("Kevin is under maintenance! Here's the last Kevin pic for now: ", file=self._most_recent_kevin())
        #return
    
        cb: dc.InteractionCallbackResponse = await interaction.response.defer(ephemeral=False, thinking=True)
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as session:
                async with session.get(KEVIN_URL) as result:
                    #print(f"Got reply for Kevin on user {interaction.user.name}, HTTP {result.status}")

                    if result.status != 200:
                        await self._error(f"HTTP {result.status}.")
                        return

                    filename: str = self._kevin_fname()

                    with open(filename, mode='wb') as kevin:
                        while True:
                            content = await result.content.read()
                            if not content:
                                break
                            kevin.write(content)
                        kevin.close()
                    self._flip_image(filename)
                    await interaction.followup.send(file=dc.File(filename))
                    self._shots_cleanup()

        except aiohttp.ClientConnectionError:
            await self._error("Connection aborted -- the WiFi probably disconnected again.")
        except aiohttp.ServerTimeoutError:
            await self._error("Request timed out after 1 minute.")
        except asyncio.TimeoutError:
            await self._error("Timeout problem.")

    @app_commands.command(name="kevin_animated", description="Get a gif of the last few shots of Kevin.")
    async def gif(self, interaction: dc.Interaction):
        self._create_gif()
        await interaction.response.send_message(file=dc.File("misc/kevin/kevin.gif"))