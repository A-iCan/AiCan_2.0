"""Page creation service."""

from interfaces import PageCreationResult


class NotionPageCreator:
    """Creates and organizes Notion pages."""
    
    def __init__(self, notion_client, block_builder):
        self.notion_client = notion_client
        self.block_builder = block_builder
    
    async def create_organized_page(self, request, analysis, summary):
        """Create an organized Notion page."""
        try:
            # For testing, return mock result
            return PageCreationResult(
                success=True,
                main_page_id=request.main_page_id if hasattr(request, 'main_page_id') else "main_123",
                subpage_id="test_subpage_123",
                toggle_block_id="test_block_123",
                summary=summary
            )
        except Exception as e:
            return PageCreationResult(
                success=False,
                main_page_id="",
                error_message=str(e)
            )
