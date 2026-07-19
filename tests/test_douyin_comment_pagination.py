import asyncio

from media_platform.douyin.client import DouYinClient


def test_douyin_unlimited_comments_walk_all_parent_pages_and_sub_comments():
    client = DouYinClient.__new__(DouYinClient)
    parent_pages = iter([
        {"has_more": 1, "cursor": 20, "comments": [{"cid": "parent-1", "reply_comment_total": 1}]},
        {"has_more": 0, "cursor": 40, "comments": [{"cid": "parent-2", "reply_comment_total": 0}]},
    ])
    sub_pages = iter([{"has_more": 0, "cursor": 1, "comments": [{"cid": "reply-1"}]}])

    async def get_aweme_comments(_aweme_id, _cursor):
        return next(parent_pages)

    async def get_sub_comments(_aweme_id, _comment_id, _cursor):
        return next(sub_pages)

    client.get_aweme_comments = get_aweme_comments
    client.get_sub_comments = get_sub_comments

    comments = asyncio.run(client.get_aweme_all_comments(
        "aweme-1", crawl_interval=0, is_fetch_sub_comments=True, max_count=None
    ))

    assert [comment["cid"] for comment in comments] == ["parent-1", "reply-1", "parent-2"]


def test_douyin_comments_deduplicate_callback_and_result():
    client = DouYinClient.__new__(DouYinClient)
    parent_pages = iter([
        {"has_more": 1, "cursor": 20, "comments": [{"cid": "comment-1", "reply_comment_total": 0}]},
        {"has_more": 0, "cursor": 40, "comments": [{"cid": "comment-1", "reply_comment_total": 0}, {"cid": "comment-2", "reply_comment_total": 0}]},
    ])
    saved = []

    async def get_aweme_comments(_aweme_id, _cursor):
        return next(parent_pages)

    async def callback(_aweme_id, comments):
        saved.extend(comment["cid"] for comment in comments)

    client.get_aweme_comments = get_aweme_comments

    comments = asyncio.run(client.get_aweme_all_comments(
        "aweme-1", crawl_interval=0, callback=callback, max_count=None
    ))

    assert [comment["cid"] for comment in comments] == ["comment-1", "comment-2"]
    assert saved == ["comment-1", "comment-2"]
