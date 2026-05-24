import aiohttp
import os
from utils.logger import logger

class FacebookUploader:
    def __init__(self):
        pass

    async def upload_video(self, file_path: str, title: str, description: str, page_id: str, access_token: str):
        if not page_id or not access_token:
            logger.error("Facebook credentials not provided.")
            return False, "Facebook credentials missing."

        base_url = f"https://graph.facebook.com/v19.0/{page_id}"
        url = f"{base_url}/videos"
        
        try:
            data = aiohttp.FormData()
            data.add_field('access_token', access_token)
            data.add_field('title', title)
            data.add_field('description', description)
            data.add_field('source',
                           open(file_path, 'rb'),
                           filename=os.path.basename(file_path),
                           content_type='video/mp4')

            async with aiohttp.ClientSession() as session:
                logger.info(f"Uploading {file_path} to Facebook Page {page_id}...")
                async with session.post(url, data=data) as response:
                    result = await response.json()
                    if response.status == 200:
                        logger.info(f"Successfully uploaded to Facebook: {result.get('id')}")
                        return True, result.get('id')
                    else:
                        logger.error(f"Failed to upload to Facebook: {result}")
                        return False, result.get('error', {}).get('message', 'Unknown error')
        except Exception as e:
            logger.error(f"Exception during FB video upload: {e}")
            return False, str(e)

    async def upload_photo(self, file_path: str, message: str, page_id: str, access_token: str):
        if not page_id or not access_token:
            logger.error("Facebook credentials not provided.")
            return False, "Facebook credentials missing."

        base_url = f"https://graph.facebook.com/v19.0/{page_id}"
        url = f"{base_url}/photos"
        
        try:
            data = aiohttp.FormData()
            data.add_field('access_token', access_token)
            data.add_field('message', message)
            
            # Determine content type based on extension
            ext = os.path.splitext(file_path)[1].lower()
            mime_type = 'image/jpeg'
            if ext == '.png': mime_type = 'image/png'
            elif ext == '.webp': mime_type = 'image/webp'
            
            data.add_field('source',
                           open(file_path, 'rb'),
                           filename=os.path.basename(file_path),
                           content_type=mime_type)

            async with aiohttp.ClientSession() as session:
                logger.info(f"Uploading {file_path} (photo) to Facebook Page {page_id}...")
                async with session.post(url, data=data) as response:
                    result = await response.json()
                    if response.status == 200:
                        logger.info(f"Successfully uploaded photo to Facebook: {result.get('id')}")
                        return True, result.get('id')
                    else:
                        logger.error(f"Failed to upload photo to Facebook: {result}")
                        return False, result.get('error', {}).get('message', 'Unknown error')
        except Exception as e:
            logger.error(f"Exception during FB photo upload: {e}")
            return False, str(e)

fb_uploader = FacebookUploader()
