"""Two read-only fixed-source tools for the pinned DeerFlow embedded runtime."""
import json
import os
import threading
from pathlib import Path
from langchain.tools import tool
from coursekit import core as c

LOCK=threading.Lock()


def lookup(kind, query='', source_ids=None):
    """Filter a host-owned six-document allowlist; never accept file paths or URLs."""
    known={r['metadata']['source_id']:r for r in c.raw_records(kind)}
    wanted=list(known) if source_ids is None else source_ids
    unknown=[x for x in wanted if x not in known]
    if unknown:
        response={'status':'error','error':'source_not_in_tool_allowlist','unknown_ids':unknown,'sources':[]}
    else:
        mod=c.adapter_module()
        records=[getattr(mod,'normalize_'+kind)(known[sid]) for sid in dict.fromkeys(wanted)]
        # Query is recorded as intent. This finite fixture catalog is selected by source_ids,
        # not advertised as an internet or semantic search engine.
        response={'status':'ok' if records else 'empty','mode':'snapshot','query_intent':query,
                  'selection':'source_ids_allowlist','sources':records}
    audit=os.environ.get('COURSE_TOOL_AUDIT_DIR')
    if audit:
        dst=Path(audit)
        if not dst.is_dir():raise ValueError('COURSE_TOOL_AUDIT_DIR must be an existing host-owned run directory')
        with LOCK:
            with (dst/'tool_audit.jsonl').open('a',encoding='utf-8') as f:
                f.write(json.dumps({'at':c.now(),'tool':'course_'+kind+'_search','result':response},ensure_ascii=False)+'\n')
    return json.dumps(response,ensure_ascii=False)


@tool
def course_public_search(query: str = '', source_ids: list[str] | None = None) -> str:
    """Read fixed public teaching sources src_01..src_04. Records include exact passages, source IDs and versions. query records intent; source_ids selects from this allowlist. No live web search."""
    return lookup('public',query,source_ids)


@tool
def course_internal_search(query: str = '', source_ids: list[str] | None = None) -> str:
    """Read synthetic internal teaching documents src_05 and src_06. They are fictional training requirements/opinions, not real enterprise facts. No external system or user-selected path is accessed."""
    return lookup('internal',query,source_ids)
