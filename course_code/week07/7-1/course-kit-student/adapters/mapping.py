# TODO 1/2: 补齐两个函数的 source_id、retrieved_at、locator。
"""第二课编辑区：两个不同原始结构映射到统一 Source。"""
def _common(raw):
    m=raw['metadata']
    return dict(m,passages=raw['passages'],status='ok')

def normalize_public(raw):
    row=_common(raw)
    row.update(source_id=None,title=raw['name'],origin_url=raw['url'],
               published_at=raw['published'],retrieved_at=None,content=raw['body'],
               locator=None)
    return row

def normalize_internal(raw):
    row=_common(raw)
    row.update(source_id=None,title=raw['display_name'],origin_url=raw['uri'],
               published_at=raw['created_at'],retrieved_at=None,content=raw['text'],
               locator=None)
    return row

def classify_response(response):
    # TODO 3: 分开 error、empty、ok；不要把失败吞为成功。
    return 'ok'
