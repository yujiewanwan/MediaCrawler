import asyncio

import config
from media_platform.douyin.core import DouYinCrawler
from store import douyin as douyin_store


def test_douyin_search_respects_requested_post_limit(monkeypatch):
    monkeypatch.setattr(config, "CRAWLER_MAX_NOTES_COUNT", 5)
    monkeypatch.setattr(config, "CRAWLER_MAX_SLEEP_SEC", 0)
    monkeypatch.setattr(config, "START_PAGE", 1)
    monkeypatch.setattr(config, "KEYWORDS", "美加线")

    crawler = DouYinCrawler.__new__(DouYinCrawler)
    persisted = []
    comment_batches = []

    class FakeClient:
        async def search_info_by_keyword(self, **_kwargs):
            return {
                "data": [{"aweme_info": {"aweme_id": f"aweme-{index}"}} for index in range(10)],
                "extra": {"logid": "search-1"},
            }

    async def save_aweme(aweme_item):
        persisted.append(aweme_item["aweme_id"])

    async def save_media(**_kwargs):
        return None

    async def fetch_comments(aweme_ids):
        comment_batches.append(aweme_ids)

    crawler.dy_client = FakeClient()
    crawler.get_aweme_media = save_media
    crawler.batch_get_note_comments = fetch_comments
    monkeypatch.setattr(douyin_store, "update_douyin_aweme", save_aweme)

    asyncio.run(crawler.search())

    assert persisted == ["aweme-0", "aweme-1", "aweme-2", "aweme-3", "aweme-4"]
    assert comment_batches == [persisted]
