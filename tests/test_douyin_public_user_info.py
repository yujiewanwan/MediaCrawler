import asyncio

import config
import store.douyin as ds
from media_platform.douyin.core import DouYinCrawler


class _FakeStore:
    def __init__(self):
        self.contents = []
        self.comments = []
        self.creators = []

    async def store_content(self, content_item):
        self.contents.append(dict(content_item))

    async def store_comment(self, comment_item):
        self.comments.append(dict(comment_item))

    async def store_creator(self, creator):
        self.creators.append(dict(creator))


def _user(sec_uid="MS4wLjABPublicSecUid"):
    return {
        "uid": "75208921883",
        "sec_uid": sec_uid,
        "short_id": "120493848",
        "unique_id": "Zeng0809",
        "nickname": "曾小姐",
        "avatar_thumb": {"url_list": ["https://example.com/avatar.jpeg"]},
        "signature": "公开主页简介",
        "custom_verify": "个人认证",
        "enterprise_verify_reason": "企业认证",
        "follower_count": 12,
        "following_count": 34,
        "aweme_count": 56,
        "total_favorited": 78,
    }


def _patch_factory(fake):
    original = ds.DouyinStoreFactory.create_store
    ds.DouyinStoreFactory.create_store = staticmethod(lambda: fake)
    return original


def test_douyin_comment_preserves_public_user_info(monkeypatch):
    monkeypatch.setattr(config, "DY_PRESERVE_PUBLIC_USER_INFO", True)
    comment = {
        "aweme_id": "7663002561561915365",
        "cid": "1111111111",
        "text": "同是玉林的，人家是世界小姐，我是熬夜小姐[裂开]",
        "create_time": 1784222884,
        "reply_id": "0",
        "reply_comment_total": 2,
        "digg_count": 173,
        "ip_label": "广西",
        "user": _user(),
        "image_list": [],
    }
    fake = _FakeStore()
    original = _patch_factory(fake)
    try:
        asyncio.run(ds.update_dy_aweme_comment(comment["aweme_id"], comment))
    finally:
        ds.DouyinStoreFactory.create_store = original

    captured = fake.comments[0]
    assert captured["user_id"] == "75208921883"
    assert captured["sec_uid"] == "MS4wLjABPublicSecUid"
    assert captured["short_user_id"] == "120493848"
    assert captured["user_unique_id"] == "Zeng0809"
    assert captured["nickname"] == "曾小姐"
    assert captured["avatar"] == "https://example.com/avatar.jpeg"
    assert captured["profile_url"].endswith("/MS4wLjABPublicSecUid")
    assert captured["ip_location"] == "广西"


def test_douyin_fetches_commenter_profiles_once_with_comment_linkage(monkeypatch):
    monkeypatch.setattr(config, "DY_PRESERVE_PUBLIC_USER_INFO", True)
    monkeypatch.setattr(config, "DY_FETCH_COMMENTER_PROFILES", True)

    class _FakeClient:
        def __init__(self):
            self.requested_sec_uids = []

        async def get_user_info(self, sec_uid):
            self.requested_sec_uids.append(sec_uid)
            return {"user": _user(sec_uid)}

    comments = [
        {"cid": "comment-1", "user": {"sec_uid": "sec-user-1"}},
        {"cid": "comment-2", "user": {"sec_uid": "sec-user-1"}},
        {"cid": "comment-3", "user": {"sec_uid": "sec-user-2"}},
    ]
    fake_store = _FakeStore()
    original = _patch_factory(fake_store)
    crawler = DouYinCrawler()
    crawler.dy_client = _FakeClient()
    try:
        asyncio.run(crawler.get_commenter_profiles("aweme-1", comments))
    finally:
        ds.DouyinStoreFactory.create_store = original

    assert crawler.dy_client.requested_sec_uids == ["sec-user-1", "sec-user-2"]
    assert len(fake_store.creators) == 2
    assert fake_store.creators[0]["source_aweme_id"] == "aweme-1"
    assert fake_store.creators[0]["source_comment_ids"] == ["comment-1", "comment-2"]
