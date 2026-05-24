from openai import AsyncOpenAI
import json
from utils.logger import logger
from config import config

class OpenAIClient:
    def __init__(self):
        client_kwargs = {"api_key": config.OPENAI_API_KEY}
        if config.OPENAI_BASE_URL:
            client_kwargs["base_url"] = config.OPENAI_BASE_URL
        self.client = AsyncOpenAI(**client_kwargs)

    async def generate_seo_metadata(self, original_title: str, description: str):
        """Generates viral SEO title, description, and hashtags based on original metadata."""
        if not config.OPENAI_API_KEY:
            logger.warning("No OpenAI API key found, returning default SEO metadata.")
            return {
                "title": original_title[:50],
                "description": description[:200] if description else "Awesome video!",
                "hashtags": "#viral #trending #video"
            }

        prompt = f"""
        Act as an expert Social Media SEO Manager. I have a video with the following details:
        Original Title: {original_title}
        Original Description: {description}

        Generate highly engaging, viral, and SEO-optimized metadata for Facebook and Instagram.
        Return ONLY a JSON object with the following keys:
        - "title": A catchy, viral title (max 50 chars).
        - "description": A long, engaging description with a CTA (Call To Action).
        - "hashtags": A string of 10-15 trending hashtags separated by spaces.
        - "search_tags": A list of keywords for search optimization.
        """

        try:
            response = await self.client.chat.completions.create(
                model=config.OPENAI_MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={ "type": "json_object" }
            )
            content = response.choices[0].message.content
            return json.loads(content)
        except Exception as e:
            logger.error(f"OpenAI API Error: {e}")
            return {
                "title": original_title[:50],
                "description": description[:200] if description else "Awesome video!",
                "hashtags": "#viral #trending #video"
            }

seo_client = OpenAIClient()
