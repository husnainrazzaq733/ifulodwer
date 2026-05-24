import ffmpeg
import asyncio
import os
from utils.logger import logger
import imageio_ffmpeg

class VideoProcessor:
    def __init__(self):
        pass

    async def compress_video(self, input_path: str, target_size_mb: int = 49) -> str:
        """
        Compresses video to fit under target_size_mb (default 49MB for Telegram's 50MB limit).
        Uses ffmpeg to recalculate bitrate based on duration.
        """
        file_size_mb = os.path.getsize(input_path) / (1024 * 1024)
        if file_size_mb <= target_size_mb:
            return input_path # No compression needed

        logger.info(f"Compressing video {input_path} from {file_size_mb:.2f}MB to under {target_size_mb}MB")
        
        output_path = f"{os.path.splitext(input_path)[0]}_compressed.mp4"
        
        def _process():
            try:
                probe = ffmpeg.probe(input_path)
                duration = float(probe['format']['duration'])
                
                # Calculate target total bitrate (video + audio) in bits per second
                # Size = Bitrate * Duration / 8
                # Bitrate = (Size * 8) / Duration
                target_total_bitrate = (target_size_mb * 8192 * 1024) / duration
                
                # Assume 128k for audio
                audio_bitrate = 128000
                video_bitrate = int(target_total_bitrate - audio_bitrate)
                
                if video_bitrate < 100000:
                    video_bitrate = 100000 # Minimum fallback
                
                (
                    ffmpeg
                    .input(input_path)
                    .output(output_path, video_bitrate=video_bitrate, audio_bitrate=audio_bitrate, vcodec='libx264', preset='fast')
                    .overwrite_output()
                    .run(cmd=imageio_ffmpeg.get_ffmpeg_exe(), quiet=True)
                )
                return output_path
            except Exception as e:
                logger.error(f"Compression error: {e}")
                return input_path # Fallback to original

        compressed_path = await asyncio.to_thread(_process)
        return compressed_path

    async def add_watermark(self, input_path: str, watermark_type: str, content: str, position: str = "bottom") -> str:
        """
        Adds a text or image watermark to the video using ffmpeg.
        watermark_type: 'text' or 'image'
        content: The text string, or the file path to the image.
        position: 'top', 'bottom', 'top-left', 'top-right', 'bottom-left', 'bottom-right'
        """
        logger.info(f"Adding {watermark_type} watermark to {input_path} at {position}")
        output_path = f"{os.path.splitext(input_path)[0]}_wm.mp4"
        
        def _process():
            try:
                if watermark_type == "text":
                    escaped_text = content.replace("'", "\\'")
                    
                    # Large, semi-transparent text like uMark but animated
                    font_path = "C\\:/Windows/Fonts/arialbd.ttf"
                    
                    # Y position based on user choice
                    if position == "top": y_pos = "40"
                    elif position == "bottom": y_pos = "h-th-40"
                    else: y_pos = "(h-th)/2" # Center by default
                    
                    # Animated X position (Scrolling right to left like a marquee)
                    # t = time in seconds. Moves 150 pixels per second.
                    x_pos = "w-mod(t*150\\,w+tw)"
                    
                    (
                        ffmpeg
                        .input(input_path)
                        .output(output_path, vf=f"drawtext=fontfile='{font_path}':text='{escaped_text}':fontcolor=white@0.6:fontsize=90:shadowcolor=black@0.4:shadowx=4:shadowy=4:x={x_pos}:y={y_pos}")
                        .overwrite_output()
                        .run(cmd=imageio_ffmpeg.get_ffmpeg_exe(), quiet=True)
                    )
                elif watermark_type == "image":
                    main = ffmpeg.input(input_path)
                    logo = ffmpeg.input(content)
                    if position == "top": x_pos, y_pos = "(W-w)/2", "20"
                    elif position == "top-left": x_pos, y_pos = "20", "20"
                    elif position == "bottom-left": x_pos, y_pos = "20", "H-h-20"
                    elif position == "bottom-right": x_pos, y_pos = "W-w-20", "H-h-20"
                    elif position == "bottom": x_pos, y_pos = "(W-w)/2", "H-h-20"
                    else: x_pos, y_pos = "W-w-20", "20" # top-right default for images
                    
                    (
                        ffmpeg
                        .filter([main, logo], 'overlay', x=x_pos, y=y_pos)
                        .output(output_path)
                        .overwrite_output()
                        .run(cmd=imageio_ffmpeg.get_ffmpeg_exe(), quiet=True)
                    )
                return output_path
            except Exception as e:
                logger.error(f"Watermark error: {e}")
                return input_path
        
        return await asyncio.to_thread(_process)


video_processor = VideoProcessor()
