import yt_dlp
from yt_dlp.networking.impersonate import ImpersonateTarget
import asyncio
import os
from utils.logger import logger
import imageio_ffmpeg

class YTDlpWrapper:
    def __init__(self, download_dir="downloads"):
        self.download_dir = download_dir
        if not os.path.exists(self.download_dir):
            os.makedirs(self.download_dir)

    async def download_video(self, url: str, progress_callback=None):
        """Downloads the video using yt-dlp and returns the file path and metadata."""
        def progress_hook(d):
            if d['status'] == 'downloading':
                try:
                    percent_str = d.get('_percent_str', '0.0%').strip('\x1b[0;94m').strip('\x1b[0m').strip('%')
                    percentage = float(percent_str)
                    if progress_callback:
                        # Schedule callback in asyncio loop safely
                        try:
                            loop = asyncio.get_running_loop()
                            loop.create_task(progress_callback(percentage))
                        except Exception:
                            pass
                except Exception as e:
                    logger.error(f"Progress hook error: {e}")

        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'outtmpl': os.path.join(self.download_dir, '%(title)s_%(id)s.%(ext)s'),
            'quiet': True,
            'no_warnings': True,
            'progress_hooks': [progress_hook],
            'writethumbnail': True,
            'impersonate': ImpersonateTarget(client='chrome'),
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
                'Accept-Language': 'en-US,en;q=0.9',
            },
            'ffmpeg_location': imageio_ffmpeg.get_ffmpeg_exe(),
        }

        logger.info(f"Starting download for {url}")
        
        def _download():
            nonlocal url
            if 'vt.tiktok.com' in url or 'vm.tiktok.com' in url:
                try:
                    import requests
                    logger.info(f"Resolving TikTok shortlink: {url}")
                    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0 Safari/537.36'}
                    response = requests.get(url, allow_redirects=False, headers=headers)
                    if response.status_code in (301, 302, 307, 308) and 'Location' in response.headers:
                        url = response.headers['Location']
                        logger.info(f"Resolved to: {url}")
                except Exception as e:
                    logger.warning(f"Failed to resolve TikTok shortlink: {e}")
                    
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                filename = ydl.prepare_filename(info)
                return info, filename

        # Run yt-dlp in a separate thread so it doesn't block the async loop
        info, filename = await asyncio.to_thread(_download)
        logger.info(f"Download complete: {filename}")
        
        return info, filename
