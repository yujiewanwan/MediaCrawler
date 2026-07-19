# Prime Contact 抖音采集说明

本 Fork 在 MediaCrawler 教学版基础上增加了 Prime Contact 所需的抖音公开身份和评论人主页采集能力。使用时仍须遵守仓库 `LICENSE`、目标平台规则和适用法律，不得绕过隐私设置或进行大规模采集。

## 采集范围

- 抖音作品及作品作者公开字段。
- 一级评论、二级评论及评论作者公开字段。
- 根据评论返回的 `sec_uid` 去重获取评论人公开主页。
- 主页公开昵称、头像、简介、认证、粉丝数、关注数、作品数和获赞数。

不获取私密资料，不绕过登录或隐私限制。手机号只能来自用户主动公开展示的资料，并应保留来源证据。

## 配置

抖音专用配置位于 `config/dy_config.py`：

```python
DY_PRESERVE_PUBLIC_USER_INFO = True
DY_FETCH_COMMENTER_PROFILES = True
DY_MIN_REQUEST_INTERVAL = 8
DY_MAX_REQUEST_INTERVAL = 20
DY_FETCH_ALL_COMMENTS = True
DY_FETCH_SUB_COMMENTS = True
DY_CDP_CONNECT_EXISTING = False
```

- `DY_PRESERVE_PUBLIC_USER_INFO`：保存帖子作者和评论人的公开身份字段。关闭后恢复上游匿名存储行为。
- `DY_FETCH_COMMENTER_PROFILES`：评论抓取完成后，根据 `sec_uid` 去重抓取公开主页。
- `DY_MIN_REQUEST_INTERVAL` / `DY_MAX_REQUEST_INTERVAL`：每次抖音 API 请求前的随机等待区间，单位为秒。
- `DY_FETCH_ALL_COMMENTS`：不对一级评论设置本地数量上限，持续按游标翻页直到平台返回结束。
- `DY_FETCH_SUB_COMMENTS`：逐条抓取有回复的一级评论的全部二级评论。
- `DY_CDP_CONNECT_EXISTING`：`False` 时启动独立、持久化的抖音采集浏览器；首次登录后复用其本地资料，不接管日常 Chrome，也不会出现已有浏览器的 CDP 授权确认。

平台仍可能因权限、风控、接口临时异常或自身返回策略而不返回全部评论；采集器不会为补齐缺失数据高频重试。

建议保持 `MAX_CONCURRENCY_NUM = 1`。出现风控或空响应时应停止任务并延长冷却时间，不应高频重试。

## 浏览器和登录状态

默认使用 `CDP_CONNECT_EXISTING = True` 连接已经开启远程调试的 Chrome。同一批任务应复用同一个浏览器登录会话，避免为每个帖子重复启动浏览器。具体设置参见 `docs/CDP模式使用指南.md`。

Cookie、浏览器用户目录和登录凭据不得提交到 Git。

## 运行示例

抓取指定帖子可获得的全部一级、二级评论，并获取评论人主页：

```bash
uv run main.py \
  --platform dy \
  --type detail \
  --specified_id 7222991654125440289 \
  --get_comment yes \
  --max_concurrency_num 1 \
  --save_data_option jsonl \
  --save_data_path ./data/prime_contact
```

建议 Prime Contact 对接阶段使用 `jsonl`，输出文件包括：

- `detail_contents_*.jsonl`：作品及作品作者。
- `detail_comments_*.jsonl`：评论及评论作者。
- `detail_creators_*.jsonl`：去重后的评论人公开主页。

评论和主页通过以下字段关联：

- `comments.sec_uid = creators.sec_uid`
- `creators.source_aweme_id = contents.aweme_id`
- `creators.source_comment_ids[] = comments.comment_id`

## 测试

```bash
uv run pytest -q \
  tests/test_douyin_no_user_info.py \
  tests/test_douyin_public_user_info.py \
  tests/test_douyin_comment_pagination.py
```

测试同时覆盖匿名模式和 Prime Contact 公开身份模式。
