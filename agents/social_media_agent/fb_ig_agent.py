"""
Facebook & Instagram Social Media Agent - Client-Ready Implementation
"""
import os
import json
from datetime import datetime
from anthropic import Anthropic
from typing import Dict, List, Optional


class SocialMediaAgent:
    """Facebook & Instagram content generation - Client-ready"""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the Social Media Agent

        Args:
            api_key: Anthropic API key. If not provided, reads from ANTHROPIC_API_KEY env var
        """
        self.api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise ValueError("ANTHROPIC_API_KEY not found. Set it as environment variable or pass to constructor.")

        self.client = Anthropic(api_key=self.api_key)
        self.templates = {
            "fb_post": {
                "model": "claude-3-haiku-20241022",
                "max_tokens": 300,
                "system": "You are a Facebook marketing expert. Create engaging posts with hooks, main message, and clear call-to-action."
            },
            "ig_caption": {
                "model": "claude-3-haiku-20241022",
                "max_tokens": 200,
                "system": "You are an Instagram expert. Write authentic, engaging captions with relevant hashtags. Avoid being overly salesy."
            },
            "fb_ad": {
                "model": "claude-3-5-sonnet-20241022",
                "max_tokens": 150,
                "system": "You are a Facebook ads specialist. Create high-converting ad copy that drives action."
            },
            "ig_story": {
                "model": "claude-3-haiku-20241022",
                "max_tokens": 50,
                "system": "Create punchy Instagram story text (max 3 lines). Make it attention-grabbing and concise."
            }
        }

    def generate_fb_post(self, topic: str, tone: str = "professional") -> Dict:
        """
        Generate Facebook post with engagement hooks

        Args:
            topic: The topic or theme for the post
            tone: The tone of the post (professional, casual, excited, informative)

        Returns:
            Dictionary with platform, content, tokens used, and estimated cost
        """
        prompt = f"""Create a Facebook post about: {topic}
        Tone: {tone}
        Include: Hook, main message, call-to-action
        Format: Ready to copy-paste"""

        response = self.client.messages.create(
            model=self.templates["fb_post"]["model"],
            max_tokens=self.templates["fb_post"]["max_tokens"],
            system=self.templates["fb_post"]["system"],
            messages=[{"role": "user", "content": prompt}]
        )

        return {
            "platform": "facebook",
            "content": response.content[0].text,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
            "cost": self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens, "haiku"),
            "timestamp": datetime.now().isoformat()
        }

    def generate_ig_post(self, topic: str, hashtag_count: int = 10) -> Dict:
        """
        Generate Instagram caption with hashtags

        Args:
            topic: The topic or theme for the post
            hashtag_count: Number of hashtags to include

        Returns:
            Dictionary with platform, content, tokens used, and estimated cost
        """
        prompt = f"""Create Instagram caption for: {topic}
        Include: Engaging caption + {hashtag_count} relevant hashtags
        Style: Authentic, not salesy"""

        response = self.client.messages.create(
            model=self.templates["ig_caption"]["model"],
            max_tokens=self.templates["ig_caption"]["max_tokens"],
            system=self.templates["ig_caption"]["system"],
            messages=[{"role": "user", "content": prompt}]
        )

        return {
            "platform": "instagram",
            "content": response.content[0].text,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
            "cost": self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens, "haiku"),
            "timestamp": datetime.now().isoformat()
        }

    def generate_fb_ad(self, product: str, target_audience: str, goal: str = "conversions") -> Dict:
        """
        Generate Facebook ad copy

        Args:
            product: The product or service being advertised
            target_audience: Description of the target audience
            goal: The ad goal (conversions, awareness, engagement)

        Returns:
            Dictionary with platform, content, tokens used, and estimated cost
        """
        prompt = f"""Create Facebook ad copy for:
        Product: {product}
        Target Audience: {target_audience}
        Goal: {goal}

        Include: Attention-grabbing headline, compelling copy, strong CTA"""

        response = self.client.messages.create(
            model=self.templates["fb_ad"]["model"],
            max_tokens=self.templates["fb_ad"]["max_tokens"],
            system=self.templates["fb_ad"]["system"],
            messages=[{"role": "user", "content": prompt}]
        )

        return {
            "platform": "facebook_ad",
            "content": response.content[0].text,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
            "cost": self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens, "sonnet"),
            "timestamp": datetime.now().isoformat()
        }

    def generate_ig_story(self, topic: str) -> Dict:
        """
        Generate Instagram story text

        Args:
            topic: The topic or theme for the story

        Returns:
            Dictionary with platform, content, tokens used, and estimated cost
        """
        prompt = f"""Create Instagram story text about: {topic}
        Requirements: Max 3 lines, punchy, attention-grabbing"""

        response = self.client.messages.create(
            model=self.templates["ig_story"]["model"],
            max_tokens=self.templates["ig_story"]["max_tokens"],
            system=self.templates["ig_story"]["system"],
            messages=[{"role": "user", "content": prompt}]
        )

        return {
            "platform": "instagram_story",
            "content": response.content[0].text,
            "tokens": response.usage.input_tokens + response.usage.output_tokens,
            "cost": self._calculate_cost(response.usage.input_tokens, response.usage.output_tokens, "haiku"),
            "timestamp": datetime.now().isoformat()
        }

    def batch_generate(self, posts: List[Dict]) -> List[Dict]:
        """
        Generate multiple posts for clients

        Args:
            posts: List of post specifications, each with 'platform' and 'topic' keys

        Returns:
            List of generated posts with results
        """
        results = []
        for post in posts:
            platform = post.get('platform', '').lower()

            try:
                if platform == 'facebook':
                    result = self.generate_fb_post(
                        post['topic'],
                        post.get('tone', 'professional')
                    )
                elif platform == 'instagram':
                    result = self.generate_ig_post(
                        post['topic'],
                        post.get('hashtags', 10)
                    )
                elif platform == 'facebook_ad':
                    result = self.generate_fb_ad(
                        post['topic'],
                        post.get('target_audience', 'general audience'),
                        post.get('goal', 'conversions')
                    )
                elif platform == 'instagram_story':
                    result = self.generate_ig_story(post['topic'])
                else:
                    result = {
                        "platform": platform,
                        "content": f"Unknown platform: {platform}",
                        "error": True
                    }

                results.append(result)
            except Exception as e:
                results.append({
                    "platform": platform,
                    "content": f"Error: {str(e)}",
                    "error": True
                })

        return results

    def _calculate_cost(self, input_tokens: int, output_tokens: int, model: str) -> float:
        """
        Calculate cost based on token usage

        Args:
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            model: Model type (haiku or sonnet)

        Returns:
            Estimated cost in USD
        """
        # Pricing as of Nov 2024 (per million tokens)
        # Haiku: $0.25 input, $1.25 output
        # Sonnet: $3 input, $15 output

        if model == "haiku":
            input_cost = (input_tokens / 1_000_000) * 0.25
            output_cost = (output_tokens / 1_000_000) * 1.25
        else:  # sonnet
            input_cost = (input_tokens / 1_000_000) * 3.0
            output_cost = (output_tokens / 1_000_000) * 15.0

        return input_cost + output_cost


# Test functionality when run directly
if __name__ == "__main__":
    # Check for API key
    if not os.getenv("ANTHROPIC_API_KEY"):
        print("❌ ANTHROPIC_API_KEY not set. Please set it before running.")
        print("Example: export ANTHROPIC_API_KEY='sk-ant-...'")
        exit(1)

    print("🚀 Testing Social Media Agent...")
    agent = SocialMediaAgent()

    # Facebook test
    print("\n📘 Testing Facebook Post Generation...")
    fb = agent.generate_fb_post("launching new AI product", "excited")
    print(f"Content: {fb['content']}")
    print(f"Tokens: {fb['tokens']}, Cost: ${fb['cost']:.6f}")

    # Instagram test
    print("\n📸 Testing Instagram Post Generation...")
    ig = agent.generate_ig_post("behind the scenes of our startup")
    print(f"Content: {ig['content']}")
    print(f"Tokens: {ig['tokens']}, Cost: ${ig['cost']:.6f}")

    # Batch test
    print("\n📦 Testing Batch Generation...")
    batch_posts = [
        {"platform": "facebook", "topic": "product launch", "tone": "excited"},
        {"platform": "instagram", "topic": "team celebration", "hashtags": 5}
    ]
    results = agent.batch_generate(batch_posts)
    for i, result in enumerate(results, 1):
        print(f"\nBatch Post {i} ({result['platform']}):")
        print(f"Content: {result['content'][:100]}...")

    print("\n✅ All tests completed successfully!")
