import discord
from discord import app_commands
import yt_dlp
import asyncio
import os

# إعدادات البوت
intents = discord.Intents.default()
intents.message_content = True
intents.voice_states = True

class MusicBot(discord.Client):
    def __init__(self):
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)
        self.music_queue = []
        self.is_playing = False
        self.volume = 0.5  # مستوى الصوت الافتراضي (50%)

    async def setup_hook(self):
        await self.tree.sync()

bot = MusicBot()

# إعدادات yt-dlp
ydl_opts = {
    'format': 'bestaudio',
    'noplaylist': True,
    'quiet': False,
    'no_warnings': False,
    'default_search': 'ytsearch',
    'source_address': '0.0.0.0',
}

ffmpeg_options = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5',
    'options': '-vn -loglevel debug'
}

# محاولة إيجاد FFmpeg
ffmpeg_path = 'ffmpeg'
if os.path.exists('ffmpeg.exe'):
    ffmpeg_path = './ffmpeg.exe'
elif os.path.exists('ffmpeg'):
    ffmpeg_path = './ffmpeg'

@bot.event
async def on_ready():
    print(f'تم تسجيل الدخول كـ {bot.user}')
    print('البوت جاهز!')
    print('جاري مزامنة الأوامر...')
    await bot.tree.sync()
    print('تم مزامنة الأوامر بنجاح!')

@bot.tree.command(name='join', description='ينضم البوت إلى القناة الصوتية')
async def join(interaction: discord.Interaction):
    if interaction.user.voice:
        channel = interaction.user.voice.channel
        if interaction.guild.voice_client:
            await interaction.guild.voice_client.move_to(channel)
        else:
            await channel.connect()
        await interaction.response.send_message(f'✅ انضممت إلى {channel.name}', ephemeral=True)
    else:
        await interaction.response.send_message('❌ يجب أن تكون في قناة صوتية أولاً!', ephemeral=True)

@bot.tree.command(name='leave', description='يغادر البوت القناة الصوتية')
async def leave(interaction: discord.Interaction):
    if interaction.guild.voice_client:
        await interaction.guild.voice_client.disconnect()
        await interaction.response.send_message('👋 تم المغادرة!', ephemeral=True)
    else:
        await interaction.response.send_message('❌ البوت ليس في قناة صوتية!', ephemeral=True)

@bot.tree.command(name='play', description='تشغيل أغنية من YouTube')
@app_commands.describe(search='اسم الأغنية أو رابط YouTube')
async def play(interaction: discord.Interaction, search: str):
    print(f"تم استقبال أمر play: {search}")
    
    # التحقق من القناة الصوتية
    if not interaction.user.voice:
        await interaction.response.send_message('❌ يجب أن تكون في قناة صوتية!', ephemeral=True)
        return
    
    # الانضمام للقناة إذا لم يكن البوت منضماً
    if not interaction.guild.voice_client:
        channel = interaction.user.voice.channel
        try:
            await channel.connect()
            print(f"انضممت للقناة: {channel.name}")
        except Exception as e:
            await interaction.response.send_message(f'❌ لا أستطيع الانضمام: {str(e)}', ephemeral=True)
            return
    
    # الرد الفوري
    await interaction.response.send_message(f'🔍 جاري البحث عن: **{search}**...', ephemeral=True)
    print("=" * 60)
    print("جاري البحث في YouTube...")
    print(f"البحث عن: {search}")
    print("=" * 60)
    
    try:
        def search_yt():
            print(">>> دخلت دالة search_yt")
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    print(f">>> تم إنشاء YoutubeDL")
                    
                    if 'youtube.com' in search or 'youtu.be' in search:
                        print(f">>> البحث باستخدام رابط مباشر")
                        result = ydl.extract_info(search, download=False)
                    else:
                        print(f">>> البحث باستخدام ytsearch")
                        result = ydl.extract_info(f"ytsearch1:{search}", download=False)
                        result = result['entries'][0] if result.get('entries') else None
                    
                    print(f">>> النتيجة: {result.get('title') if result else 'None'}")
                    return result
            except Exception as search_error:
                print(f"✗✗✗ خطأ في search_yt: {search_error}")
                import traceback
                traceback.print_exc()
                return None
        
        print(">>> سأستدعي search_yt الآن...")
        loop = asyncio.get_event_loop()
        info = await loop.run_in_executor(None, search_yt)
        print(f">>> انتهى search_yt")
        print(f">>> info موجود: {'نعم' if info else 'لا'}")
        print(f"تم إيجاد الفيديو: {info.get('title') if info else 'None'}")
        
        if not info:
            await interaction.edit_original_response(content='❌ لم أجد الأغنية!')
            return
        
        url = info.get('url') or info.get('formats', [{}])[0].get('url')
        title = info.get('title', 'Unknown')
        
        # جرب الحصول على URL من formats إذا لم يكن موجوداً مباشرة
        if not url and 'formats' in info:
            for fmt in info['formats']:
                if fmt.get('acodec') != 'none':
                    url = fmt.get('url')
                    break
        
        print(f"العنوان: {title}")
        print(f"URL موجود: {'نعم' if url else 'لا'}")
        
        if not url:
            print("خطأ: لا يوجد URL!")
            await interaction.edit_original_response(content='❌ لا أستطيع الحصول على رابط الأغنية!')
            return
        
        print(f"URL الأول 100 حرف: {url[:100]}...")
        
        bot.music_queue.append({'url': url, 'title': title})
        print(f"✓ تمت إضافة للقائمة")
        print(f"✓ حجم القائمة الآن: {len(bot.music_queue)}")
        print(f"✓ حالة is_playing: {bot.is_playing}")
        
        # إذا كان هناك أغنية تعمل الآن، أوقفها وشغل الجديدة
        if bot.is_playing and interaction.guild.voice_client:
            print("⏭️ سأتخطى الأغنية الحالية وأشغل الجديدة...")
            interaction.guild.voice_client.stop()  # هذا سيستدعي play_next تلقائياً
            await interaction.edit_original_response(content=f'⏭️ تم التخطي! يتم الآن تشغيل: **{title}**')
        elif not bot.is_playing:
            print("=" * 50)
            print("سأبدأ استدعاء play_next الآن...")
            print("=" * 50)
            try:
                await play_next(interaction.guild)
                print("✓ تم استدعاء play_next بنجاح")
            except Exception as play_error:
                print(f"✗ خطأ في استدعاء play_next: {play_error}")
                import traceback
                traceback.print_exc()
            await interaction.edit_original_response(content=f'🎵 يتم الآن تشغيل: **{title}**')
        else:
            print("الأغنية في قائمة الانتظار")
            await interaction.edit_original_response(content=f'➕ تمت إضافة إلى القائمة: **{title}**')
    
    except Exception as e:
        print(f"خطأ في play: {str(e)}")
        import traceback
        traceback.print_exc()
        await interaction.edit_original_response(content=f'❌ حدث خطأ: {str(e)}')

async def play_next(guild):
    print("\n" + "="*50)
    print(">>> دخلت دالة play_next <<<")
    print("="*50)
    
    print(f"عدد الأغاني في القائمة: {len(bot.music_queue)}")
    
    if len(bot.music_queue) > 0:
        bot.is_playing = True
        song = bot.music_queue.pop(0)
        
        print(f"الأغنية المختارة: {song['title']}")
        print(f"URL الأول 150 حرف: {song['url'][:150]}...")
        
        try:
            print("جاري إنشاء FFmpegPCMAudio...")
            source = discord.FFmpegPCMAudio(
                song['url'], 
                executable=ffmpeg_path,
                **ffmpeg_options
            )
            print("✓ تم إنشاء source بنجاح")
            
            voice_client = guild.voice_client
            print(f"voice_client موجود: {'نعم' if voice_client else 'لا'}")
            
            if voice_client:
                print(f"✓ متصل: {voice_client.is_connected()}")
                print(f"✓ القناة: {voice_client.channel.name if voice_client.channel else 'غير معروف'}")
                
                def after_play(error):
                    if error:
                        print(f"✗ خطأ أثناء التشغيل: {error}")
                    else:
                        print("✓ انتهى التشغيل بنجاح")
                    asyncio.run_coroutine_threadsafe(play_next(guild), bot.loop)
                
                print("جاري استدعاء voice_client.play()...")
                # استخدام PCMVolumeTransformer للتحكم بالصوت
                audio_source = discord.PCMVolumeTransformer(source, volume=bot.volume)
                voice_client.play(audio_source, after=after_play)
                print("✓✓✓ تم استدعاء play بنجاح! ✓✓✓")
                print(f"✓ is_playing(): {voice_client.is_playing()}")
                print(f"✓ مستوى الصوت: {int(bot.volume * 100)}%")
            else:
                print("✗ خطأ: voice_client غير موجود!")
                bot.is_playing = False
        except Exception as e:
            print(f"✗✗✗ خطأ في play_next: {str(e)}")
            import traceback
            traceback.print_exc()
            bot.is_playing = False
            print("محاولة تشغيل الأغنية التالية...")
            await play_next(guild)
    else:
        bot.is_playing = False
        print("✓ القائمة فارغة - لا توجد أغاني للتشغيل")
    
    print("="*50 + "\n")

@bot.tree.command(name='pause', description='إيقاف مؤقت للأغنية')
async def pause(interaction: discord.Interaction):
    if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
        interaction.guild.voice_client.pause()
        await interaction.response.send_message('⏸️ تم الإيقاف المؤقت', ephemeral=True)
    else:
        await interaction.response.send_message('❌ لا يوجد شيء يتم تشغيله!', ephemeral=True)

@bot.tree.command(name='resume', description='استئناف تشغيل الأغنية')
async def resume(interaction: discord.Interaction):
    if interaction.guild.voice_client and interaction.guild.voice_client.is_paused():
        interaction.guild.voice_client.resume()
        await interaction.response.send_message('▶️ تم الاستئناف', ephemeral=True)
    else:
        await interaction.response.send_message('❌ لا يوجد شيء متوقف!', ephemeral=True)

@bot.tree.command(name='skip', description='تخطي الأغنية الحالية')
async def skip(interaction: discord.Interaction):
    if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
        interaction.guild.voice_client.stop()
        await interaction.response.send_message('⏭️ تم التخطي', ephemeral=True)
    else:
        await interaction.response.send_message('❌ لا يوجد شيء يتم تشغيله!', ephemeral=True)

@bot.tree.command(name='queue', description='عرض قائمة الأغاني')
async def queue(interaction: discord.Interaction):
    if len(bot.music_queue) == 0:
        await interaction.response.send_message('📝 القائمة فارغة', ephemeral=True)
    else:
        queue_list = '\n'.join([f"{i+1}. {song['title']}" for i, song in enumerate(bot.music_queue)])
        await interaction.response.send_message(f'📝 **قائمة الأغاني:**\n{queue_list}', ephemeral=True)

@bot.tree.command(name='clear', description='مسح قائمة الأغاني')
async def clear(interaction: discord.Interaction):
    bot.music_queue = []
    await interaction.response.send_message('🗑️ تم مسح القائمة', ephemeral=True)

@bot.tree.command(name='volume', description='التحكم بمستوى الصوت')
@app_commands.describe(level='مستوى الصوت من 0 إلى 100')
async def volume(interaction: discord.Interaction, level: int):
    if level < 0 or level > 100:
        await interaction.response.send_message('❌ يجب أن يكون مستوى الصوت بين 0 و 100!', ephemeral=True)
        return
    
    bot.volume = level / 100
    
    # تغيير مستوى الصوت للأغنية الحالية إذا كانت تعمل
    if interaction.guild.voice_client and interaction.guild.voice_client.source:
        interaction.guild.voice_client.source.volume = bot.volume
    
    await interaction.response.send_message(f'🔊 تم تغيير مستوى الصوت إلى: **{level}%**', ephemeral=True)
    print(f"✓ تم تغيير مستوى الصوت إلى {level}%")

@bot.tree.command(name='nowplaying', description='عرض الأغنية الحالية')
async def nowplaying(interaction: discord.Interaction):
    if interaction.guild.voice_client and interaction.guild.voice_client.is_playing():
        volume_percent = int(bot.volume * 100)
        await interaction.response.send_message(
            f'🎵 **الأغنية الحالية**\n'
            f'🔊 مستوى الصوت: **{volume_percent}%**\n'
            f'📝 الأغاني في القائمة: **{len(bot.music_queue)}**',
            ephemeral=True
        )
    else:
        await interaction.response.send_message('❌ لا يوجد شيء يتم تشغيله حالياً!', ephemeral=True)

# تشغيل البوت
if __name__ == '__main__':
    TOKEN = 'MTQyNDUzMjIyNDA2MDk0ODQ5MQ.GjoDnx.tmx_hA-Br5EmAz1wjEErDss5bwIoZc51gLSguE'
    bot.run(TOKEN)