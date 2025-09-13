"""
Web fetch tool for retrieving and processing web content.
"""

import asyncio
import aiohttp
from typing import Any, List, Optional, Dict
from ..base import Tool, Parameter


class WebFetchTool(Tool):
    """Tool for fetching and processing web content."""
    
    def get_name(self) -> str:
        return "web_fetch"
    
    def get_description(self) -> str:
        return "Fetches content from a specified URL and processes it using an AI model"
    
    def get_tags(self) -> List[str]:
        """This tool has base, web, and research tags."""
        return ['base', 'web', 'research']
    
    def get_parameters(self) -> List[Parameter]:
        return [
            Parameter(
                name="url",
                type="string",
                description="The URL to fetch content from",
                required=True
            ),
            Parameter(
                name="prompt",
                type="string",
                description="The prompt to run on the fetched content",
                required=True
            )
        ]
    
    async def execute(self, **kwargs) -> Any:
        """Execute the web fetch operation."""
        url = kwargs.get('url', '')
        prompt = kwargs.get('prompt', '')
        
        try:
            # Validate URL
            if not url.startswith(('http://', 'https://')):
                return {
                    "error": "URL must start with http:// or https://",
                    "url": url
                }
            
            # Fetch the content
            async with aiohttp.ClientSession() as session:
                async with session.get(url, timeout=30) as response:
                    if response.status != 200:
                        return {
                            "error": f"HTTP error: {response.status}",
                            "url": url,
                            "status": response.status
                        }
                    
                    content_type = response.headers.get('content-type', '')
                    
                    if 'text/html' in content_type:
                        html_content = await response.text()
                        # Simple HTML to text conversion (in production, use beautifulsoup or similar)
                        text_content = self._html_to_text(html_content)
                    elif 'text' in content_type:
                        text_content = await response.text()
                    else:
                        return {
                            "error": f"Unsupported content type: {content_type}",
                            "url": url,
                            "content_type": content_type
                        }
            
            # Process with the prompt (simplified - in production, would use actual AI)
            # For now, we'll just return the content with basic analysis
            analysis = self._simple_analysis(text_content, prompt)
            
            return {
                "url": url,
                "prompt": prompt,
                "content_length": len(text_content),
                "content_preview": text_content[:500] + "..." if len(text_content) > 500 else text_content,
                "analysis": analysis
            }
            
        except asyncio.TimeoutError:
            return {
                "error": "Request timed out",
                "url": url
            }
        except aiohttp.ClientError as e:
            return {
                "error": f"Network error: {str(e)}",
                "url": url
            }
        except Exception as e:
            return {
                "error": f"Fetch error: {str(e)}",
                "url": url
            }
    
    def _html_to_text(self, html: str) -> str:
        """Simple HTML to text conversion."""
        import re
        # Remove script and style elements
        html = re.sub(r'<script[^>]*>.*?</script>', '', html, flags=re.DOTALL)
        html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)
        # Remove HTML tags
        html = re.sub(r'<[^>]+>', ' ', html)
        # Clean up whitespace
        html = re.sub(r'\s+', ' ', html)
        return html.strip()
    
    def _simple_analysis(self, content: str, prompt: str) -> str:
        """Simple content analysis based on prompt."""
        # This is a placeholder - in production, would use actual AI processing
        words = content.split()
        sentences = content.split('.')
        
        analysis = f"Content analysis for prompt: '{prompt}'\n"
        analysis += f"- Word count: {len(words)}\n"
        analysis += f"- Sentence count: {len(sentences)}\n"
        
        # Basic keyword extraction
        prompt_words = prompt.lower().split()
        found_keywords = []
        for word in prompt_words:
            if word in content.lower():
                found_keywords.append(word)
        
        if found_keywords:
            analysis += f"- Found keywords from prompt: {', '.join(found_keywords)}\n"
        
        return analysis


# Export the tool instance
tool = WebFetchTool()