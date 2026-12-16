"""第二课编辑区：两个不同原始结构映射到统一 Source。"""
def _common(raw):
    m=raw['metadata']
    return dict(m,passages=raw['passages'],status='ok')

def normalize_public(raw):
    row=_common(raw)
    row.update(source_id=raw['id'],title=raw['name'],origin_url=raw['url'],
               published_at=raw['published'],retrieved_at=raw['fetched'],content=raw['body'],
               locator=raw['passages'][0]['locator'])
    return row

def normalize_internal(raw):
    row=_common(raw)
    row.update(source_id=raw['document_id'],title=raw['display_name'],origin_url=raw['uri'],
               published_at=raw['created_at'],retrieved_at=raw['read_at'],content=raw['text'],
               locator=raw['passages'][0]['locator'])
    return row

def classify_response(response):
    if response.get('error'):
        return 'error'
    return 'ok' if response['items'] else 'empty'
