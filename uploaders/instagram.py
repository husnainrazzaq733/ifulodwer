import aiohttp
import asyncio
from utils.logger import logger
from config import config

class InstagramUploader:
    def __init__(self):
        self.account_id = config.INSTAGRAM_ACCOUNT_ID
        self.access_token = config.INSTAGRAM_ACCESS_TOKEN
        self.base_url = f"https://graph.facebook.com/v19.0/{self.account_id}"

    async def upload_reel(self, video_url: str, caption: str):
        """
        Instagram Graph API requires a publicly accessible URL for the video.
        Note: If deploying on Railway, you might need to serve the downloaded file temporarily.
        For this implementation, we assume `video_url` is accessible or we use a hosting service.
        """
        if not self.account_id or not self.access_token:
            logger.error("Instagram credentials not configured.")
            return False, "Instagram credentials missing."

        # Step 1: Create media container
        container_url = f"{self.base_url}/media"
        payload = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "access_token": self.access_token
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(container_url, data=payload) as response:
                    result = await response.json()
                    if response.status != 200:
                        logger.error(f"IG container creation failed: {result}")
                        return False, result.get('error', {}).get('message', 'Unknown error')
                    
                    creation_id = result.get('id')
                    logger.info(f"IG media container created: {creation_id}")
                    
                    # Step 2: Check status until ready
                    status_url = f"https://graph.facebook.com/v19.0/{creation_id}?fields=status_code&access_token={self.access_token}"
                    is_ready = False
                    for _ in range(24): # Check for ~120 seconds
                        await asyncio.sleep(5)
                        async with session.get(status_url) as status_resp:
                            status_res = await status_resp.json()
                            status_code = status_res.get('status_code')
                            if status_code == 'FINISHED':
                                is_ready = True
                                break
                            elif status_code == 'ERROR':
                                return False, "IG processing error"
                    
                    if not is_ready:
                        return False, "IG processing timeout. Try again later."
                        
                    # Extra delay to allow IG servers to fully sync the FINISHED state
                    await asyncio.sleep(5)
                    
                    # Step 3: Publish with Retry
                    publish_url = f"{self.base_url}/media_publish"
                    publish_payload = {
                        "creation_id": creation_id,
                        "access_token": self.access_token
                    }
                    
                    for _ in range(6):
                        async with session.post(publish_url, data=publish_payload) as pub_response:
                            pub_result = await pub_response.json()
                            if pub_response.status == 200:
                                logger.info(f"Successfully published to Instagram: {pub_result.get('id')}")
                                return True, pub_result.get('id')
                            else:
                                err_msg = pub_result.get('error', {}).get('message', '')
                                err_user_msg = pub_result.get('error', {}).get('error_user_msg', '')
                                if 'not ready' in err_msg.lower() or 'not ready' in err_user_msg.lower():
                                    logger.warning("IG says media not ready. Retrying publish in 10s...")
                                    await asyncio.sleep(10)
                                    continue
                                else:
                                    logger.error(f"Failed to publish to Instagram: {pub_result}")
                                    return False, pub_result.get('error', {}).get('message', 'Unknown error')
                    
                    return False, "IG publish timed out (media never became ready)"

        except Exception as e:
            logger.error(f"Exception during IG upload: {e}")
            return False, str(e)

    async def upload_photo(self, image_url: str, caption: str):
        if not self.account_id or not self.access_token:
            logger.error("Instagram credentials not configured.")
            return False, "Instagram credentials missing."

        # Step 1: Create media container for photo
        container_url = f"{self.base_url}/media"
        payload = {
            "image_url": image_url,
            "caption": caption,
            "access_token": self.access_token
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(container_url, data=payload) as response:
                    result = await response.json()
                    if response.status != 200:
                        logger.error(f"IG photo container creation failed: {result}")
                        return False, result.get('error', {}).get('message', 'Unknown error')
                    
                    creation_id = result.get('id')
                    logger.info(f"IG photo container created: {creation_id}")
                    
                    # Step 2: Publish with Retry (Photos are usually ready instantly, but still good to retry)
                    publish_url = f"{self.base_url}/media_publish"
                    publish_payload = {
                        "creation_id": creation_id,
                        "access_token": self.access_token
                    }
                    
                    for _ in range(6):
                        async with session.post(publish_url, data=publish_payload) as pub_response:
                            pub_result = await pub_response.json()
                            if pub_response.status == 200:
                                logger.info(f"Successfully published photo to Instagram: {pub_result.get('id')}")
                                return True, pub_result.get('id')
                            else:
                                err_msg = pub_result.get('error', {}).get('message', '')
                                err_user_msg = pub_result.get('error', {}).get('error_user_msg', '')
                                if 'not ready' in err_msg.lower() or 'not ready' in err_user_msg.lower():
                                    logger.warning("IG says photo not ready. Retrying publish in 5s...")
                                    await asyncio.sleep(5)
                                    continue
                                else:
                                    logger.error(f"Failed to publish photo to Instagram: {pub_result}")
                                    return False, pub_result.get('error', {}).get('message', 'Unknown error')
                    
                    return False, "IG photo publish timed out"

        except Exception as e:
            logger.error(f"Exception during IG photo upload: {e}")
            return False, str(e)

ig_uploader = InstagramUploader()
