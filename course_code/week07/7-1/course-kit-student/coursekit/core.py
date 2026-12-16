"""Offline, deterministic teaching workflow. No model or remote search is called here."""
from __future__ import annotations

import concurrent.futures
import hashlib
import html
import importlib.util
import json
import re
import shutil
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = '60f4349115b3e49423da544c23ffdccaf56d8bb2'
DIMENSIONS = ['效果', '部署', '权限', '成本', '维护']


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    temp.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


def digest(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def policy(path=None):
    text = Path(path or ROOT / 'skill/SKILL.md').read_text(encoding='utf-8')
    match = re.search(r'```course-policy\s*\n(.*?)\n```', text, re.S)
    if not match:
        raise ValueError('SKILL.md 缺少 course-policy JSON 区域')
    return json.loads(match.group(1))


def case_input(case):
    path = ROOT / 'fixtures/inputs' / f'{case}.json'
    if not path.is_file():
        raise ValueError(f'未知样例 {case}')
    return read(path)


def manifest():
    return read(ROOT / 'fixtures/manifest.json')


def new_run(out, case='complete', skill_path=None, mode='offline', scenario='normal'):
    out = Path(out).resolve()
    if out.exists():
        raise ValueError(f'输出目录已存在，请换一个名字以保留原结果：{out}')
    inp = case_input(case)
    pol = policy(skill_path)
    m = manifest()
    config = read(ROOT / 'config/runtime.json')
    meta = dict(run_id='course-' + uuid.uuid4().hex, started_at=now(), status='running',
                case_id=inp['case_id'], input_hash=digest(inp), mode=mode, scenario=scenario,
                fixture_version=m['version'], fixture_hash=digest(m['sources']),
                skill_hash=sha(skill_path or ROOT/'skill/SKILL.md'), skill_policy=pol,
                mapping_hash=sha(ROOT/'adapters/mapping.py'), claims_hash=None,
                engine_hash=sha(Path(__file__)),
                runtime_config=config, runtime_config_hash=digest(config),
                model_config={'provider':None,'model':None,'engine':'deterministic-course-workflow'},
                deerflow_reference_commit=PIN, elapsed_seconds=None,
                usage={'input_tokens':None,'output_tokens':None,'total_tokens':None,
                       'provider_calls':0,'measurement':'not_applicable_no_llm_calls'},
                stop_reason=None, upstream_runs=[])
    out.mkdir(parents=True)
    (out/'snapshots').mkdir()
    for src in m['sources']:
        shutil.copy2(ROOT/src['path'], out/'snapshots'/f"{src['source_id']}.md")
    write(out/'run.json',meta)
    write(out/'input.json',inp)
    shutil.copy2(skill_path or ROOT/'skill/SKILL.md',out/'SKILL.md')
    trace(out,'run_started',mode=mode,scenario=scenario)
    return out


def trace(out, event, **data):
    meta = read(Path(out)/'run.json')
    record = dict(run_id=meta['run_id'], at=now(), event=event, **data)
    with (Path(out)/'trace.jsonl').open('a',encoding='utf-8') as f:
        f.write(json.dumps(record,ensure_ascii=False)+'\n')


def finish(out, status='completed', reason=None, elapsed=None):
    meta=read(Path(out)/'run.json')
    meta.update(status=status,stop_reason=reason,finished_at=now(),elapsed_seconds=elapsed)
    write(Path(out)/'run.json',meta)
    trace(out,'run_finished',status=status,stop_reason=reason)


def import_artifacts(out, parent, names):
    parent=Path(parent).resolve()
    old=read(parent/'run.json')
    meta=read(Path(out)/'run.json')
    if old['fixture_hash'] != meta['fixture_hash']:
        raise ValueError('上下游资料版本不一致，不能直接衔接')
    meta['upstream_runs']=list(dict.fromkeys(meta['upstream_runs']+[old['run_id']]+old.get('upstream_runs',[])))
    write(Path(out)/'run.json',meta)
    for name in names:
        shutil.copy2(parent/name,Path(out)/name)
    logs=[]
    for name in ('upstream_trace.jsonl','trace.jsonl'):
        if (parent/name).exists(): logs.append((parent/name).read_text(encoding='utf-8'))
    (Path(out)/'upstream_trace.jsonl').write_text(''.join(logs),encoding='utf-8')
    trace(out,'imported_artifacts',upstream_run_id=old['run_id'],files=names)


def make_plan(inp, pol):
    scope={k:inp.get(k) for k in ['candidates','scenario','cutoff','local_priority']}
    missing=[key for key in pol['critical_fields'] if not inp.get(key)]
    questions=[f'请确认 {key}，该条件会改变研究范围。' for key in missing]
    dims=[]
    for item in pol['dimensions']:
        d=dict(item)
        if inp.get('local_priority') and pol.get('propagate_constraints') and d['name']=='部署':
            d['question']+='；优先核查本地部署条件与依赖。'
            d['section']+='（本地部署优先）'
        dims.append(d)
    return dict(goal=inp['question'],scope=scope,dimensions=dims,
                sources=[{'dimension':d['name'],'requirement':d['question']} for d in dims],
                deliverables=inp.get('deliverables',[]), assumptions=['报告长度暂定为教学短报告。'],
                open_questions=questions, status='needs_clarification' if questions else 'ready')


def plan_stage(out):
    inp=read(Path(out)/'input.json');pol=read(Path(out)/'run.json')['skill_policy']
    plan=make_plan(inp,pol)
    write(Path(out)/'research_plan.json',plan)
    outline='# 报告提纲\n\n'+'\n'.join(f"- {d['section']}：{d['question']}" for d in plan['dimensions'])+'\n'
    (Path(out)/'report_outline.md').write_text(outline,encoding='utf-8')
    write(Path(out)/'clarification.json',{'status':plan['status'],'questions':plan['open_questions'],'assumptions':plan['assumptions']})
    trace(out,'plan_completed',status=plan['status'],dimension_count=len(plan['dimensions']))
    return plan


def adapter_module(path=None):
    spec=importlib.util.spec_from_file_location('course_mapping_'+uuid.uuid4().hex,path or ROOT/'adapters/mapping.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def raw_records(kind):
    result=[]
    for src in manifest()['sources']:
        if src['kind'] != kind: continue
        passages=read(ROOT/'fixtures/passages.json')[src['source_id']]
        text='\n\n'.join(p['excerpt'] for p in passages)
        common=dict(metadata=src,passages=passages)
        if kind=='public':
            result.append(dict(id=src['source_id'],name=src['title'],url=src['origin_url'],
                               published=src['published_at'],fetched=src['retrieved_at'],body=text,**common))
        else:
            result.append(dict(document_id=src['source_id'],display_name=src['title'],uri=src['origin_url'],
                               created_at=src['published_at'],read_at=src['retrieved_at'],text=text,**common))
    return result


def collect_stage(out, scenario='normal', mapping=None):
    mod=adapter_module(mapping)
    meta=read(Path(out)/'run.json');meta['mapping_hash']=sha(mapping or ROOT/'adapters/mapping.py');write(Path(out)/'run.json',meta)
    all_sources=[];calls=[]
    for kind in ['public','internal']:
        fail = scenario=='error' or (scenario=='partial' and kind=='internal')
        response={'items':[] if scenario=='empty' or fail else raw_records(kind),
                  'error':'controlled_read_failure' if fail else None,'controlled':fail}
        status=mod.classify_response(response)
        call_id=f'{kind}-'+uuid.uuid4().hex[:8]
        call=dict(tool=kind+'_snapshot',call_id=call_id,status=status,error=response['error'],
                  retry_count=0,controlled=fail,mode='snapshot')
        calls.append(call)
        if status=='ok':
            for raw in response['items']:
                item=getattr(mod,'normalize_'+kind)(raw)
                item['acquisition_run_id']=read(Path(out)/'run.json')['run_id']
                item['tool_call_id']=call_id
                all_sources.append(item)
        trace(out,'tool_result',**call,count=len(response['items']))
    # Stable IDs, not arrival order, determine identity. Invalid mappings remain visible to checks.
    unique={}
    for i,s in enumerate(all_sources): unique.setdefault(s.get('source_id') or f'invalid-{i}',s)
    aggregate='error' if all(c['status']=='error' for c in calls) else 'partial' if any(c['status']=='error' for c in calls) else 'ok' if unique else 'empty'
    data={'mode':'snapshot','status':aggregate,'sources':list(unique.values()),'tool_calls':calls}
    write(Path(out)/'sources.json',data)
    return data


def extract_stage(out):
    data=read(Path(out)/'sources.json')
    plan=read(Path(out)/'research_plan.json')
    dims=[d['name'] for d in plan['dimensions']]
    tasks=[]
    for i,src in enumerate(data['sources']):
        tasks.append(dict(task_id=f'extract-{i+1:02d}',source_ids=[src.get('source_id')],dimensions=dims,
                          output_fields=['finding','source_id','locator','limitations'],source=src))
    def worker(t):
        rows=[]
        for p in t['source'].get('passages',[]):
            rows.append(dict(task_id=t['task_id'],source_id=t['source'].get('source_id'),
                             finding=p['finding'],locator=p['locator'],excerpt=p['excerpt'],
                             dimensions=[d for d in p['dimensions'] if d in dims],
                             limitations=['固定版本短片段；不是全文阅读，也不是性能测试。'],
                             extraction_mode='deterministic_annotated_passage'))
        return rows
    # These are bounded Python workers; they are NOT presented as LLM sub-agents.
    findings=[]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for rows in pool.map(worker,tasks): findings.extend(rows)
    seen=set();merged=[]
    for f in reversed(findings+findings[:1]):
        key=(f['source_id'],f['locator'])
        if key not in seen: seen.add(key);merged.append(f)
    merged.sort(key=lambda f:(str(f['source_id']),f['locator']))
    covered={d for f in merged for d in f['dimensions']}
    result={'engine':'bounded_python_workers_not_llm_subagents',
            'tasks':[{k:v for k,v in t.items() if k!='source'} for t in tasks],
            'findings':merged,'uncovered_dimensions':[d for d in dims if d not in covered],
            'failures':[c for c in data['tool_calls'] if c['status']=='error']}
    write(Path(out)/'extraction.json',result)
    trace(out,'extraction_completed',task_count=len(tasks),findings=len(merged),
          failures=len(result['failures']),engine=result['engine'])
    return result


def claims_stage(out, claims_path=None):
    claims=read(claims_path or ROOT/'claims/workbook.json')
    meta=read(Path(out)/'run.json');meta['claims_hash']=digest(claims);write(Path(out)/'run.json',meta)
    write(Path(out)/'claims.json',claims)
    # This imports a learner-authored evidence matrix, not model-generated conclusions.
    trace(out,'claims_loaded',origin='learner_evidence_matrix',claim_count=len(claims))
    return claims


def render_report(result):
    esc=lambda s:html.escape(str(s),quote=True)
    md=['# 企业知识库 RAG 选型研究报告', '', result['disclosure'], '', '## 研究范围',
        esc(result['goal']), '', '## 管理层摘要']
    body=[f'<h1>企业知识库 RAG 选型研究报告</h1><p class="notice">{esc(result["disclosure"])}</p>',
          f'<p>运行标识：{esc(result["run_id"])}</p><h2>研究范围</h2><p>{esc(result["goal"])}</p>',
          '<nav><a href="#claims">结论</a> · <a href="#sources">证据与来源</a></nav><h2>管理层摘要</h2>']
    for c in result['claims']:
        md.append(f"- [{esc(c['claim_id'])}] {esc(c['text'])}（{esc(c['status'])}）；条件：{esc(c.get('conditions',''))}")
        body.append(f'<p>{esc(c["claim_id"])}：{esc(c["text"])}（{esc(c["status"])}）；条件：{esc(c.get("conditions",""))}</p>')
    md.extend(['','## 选型比较矩阵','课程预置的资料整理，用于演示未知项与证据定位；不是产品测评或模型自动评分。',
               '| 维度 | A Chroma | B Qdrant | C pgvector |','|---|---|---|---|'])
    body.append('<h2>选型比较矩阵</h2><p>课程预置的资料整理；不是产品测评或模型自动评分。未知项保留为待验证。</p><div class="matrix"><table><thead><tr><th>维度</th><th>A Chroma</th><th>B Qdrant</th><th>C pgvector</th></tr></thead><tbody>')
    for row in result.get('comparison',[]):
        md_cells=[esc(row['dimension'])];html_cells=[f'<th>{esc(row["dimension"])}</th>']
        for key in ['A','B','C']:
            cell=row[key]
            links=' '.join(f'<a href="#source-{esc(sid)}">{esc(sid)}</a>' for sid in cell['source_ids'])
            md_links=' '.join(f'[{sid}](report.html#source-{sid})' for sid in cell['source_ids'])
            md_cells.append((esc(cell['text'])+'<br>'+esc(cell['limitation'])+' '+md_links).replace('|','&#124;'))
            html_cells.append(f'<td>{esc(cell["text"])}<br><small>{esc(cell["limitation"])}</small><br>{links}</td>')
        md.append('| '+' | '.join(md_cells)+' |')
        body.append('<tr>'+''.join(html_cells)+'</tr>')
    body.append('</tbody></table></div><h2 id="claims">逐条核验</h2>')
    md.extend(['','## 逐条核验'])
    for c in result['claims']:
        md.extend(['',f"### {esc(c['claim_id'])} {esc(c['text'])}",f"状态：{esc(c['status'])}。条件：{esc(c.get('conditions',''))}",f"依据与限制：{esc(c.get('rationale',''))}"])
        body.append(f'<section><h3>{esc(c["claim_id"])} {esc(c["text"])}</h3><p>状态：{esc(c["status"])}</p><p>条件：{esc(c.get("conditions",""))}</p><p>{esc(c.get("rationale",""))}</p>')
        for e in c.get('evidence',[]):
            sid=e['source_id'];anchor='source-'+sid
            md.append(f"- [{esc(sid)}](report.html#{esc(anchor)}) · {esc(e['locator'])} · {esc(e['relation'])}\n\n> {esc(e['excerpt'])}")
            body.append(f'<p><a href="#{esc(anchor)}">{esc(sid)}</a> · {esc(e["locator"])} · {esc(e["relation"])}</p><blockquote>{esc(e["excerpt"])}</blockquote>')
        body.append('</section>')
    md.extend(['','## 方法与限制','固定资料、可定位片段、人工核验。没有统一基准或报价，不能比较总体效果或总成本。',
               '教学合成内部材料仅表达虚构业务约束；不能作为真实企业或产品实测事实。',
               f"运行：{result['run_id']}；Trace 记录执行，不单独证明结论正确。",'', '## 来源'])
    body.append('<h2>方法与限制</h2><p>没有统一基准或报价，不能比较总体效果或总成本。教学合成内部材料仅表达虚构业务约束。Trace 不单独证明结论正确。</p><h2 id="sources">证据与来源</h2>')
    for s in result['sources']:
        sid=s['source_id'];url=s.get('origin_url') or ''
        safe_url=url if url.startswith('https://') else ''
        md.append(f"- {esc(sid)}：{esc(s['title'])}；版本 {esc(s['version'])}；获取 {esc(s['retrieved_at'])}；合成材料 {s['synthetic']}。本地原文：snapshots/{sid}.md")
        origin=f'<a href="{esc(safe_url)}" rel="noreferrer">公开原文</a>' if safe_url else esc(url)
        body.append(f'<section id="source-{esc(sid)}"><h3>{esc(sid)} {esc(s["title"])}</h3><p>版本：{esc(s["version"])} · 获取：{esc(s["retrieved_at"])} · synthetic={s["synthetic"]}</p><p>{origin} · <a href="snapshots/{esc(sid)}.md">本地完整快照</a></p><p>获取运行：{esc(s.get("acquisition_run_id","unknown"))} · 调用：{esc(s.get("tool_call_id","unknown"))}</p>')
        for p in s.get('passages',[]): body.append(f'<p>{esc(p["locator"])}</p><pre>{esc(p["excerpt"])}</pre>')
        body.append('</section>')
    page='<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>课程研究报告</title><style>body{font:17px/1.7 system-ui,sans-serif;max-width:960px;margin:40px auto;padding:0 24px;color:#203b32;background:#fafbf8}h1,h2,h3{color:#175943}section{border-top:1px solid #ccd8d1;padding:12px 0}pre,blockquote{white-space:pre-wrap;overflow-wrap:anywhere;background:#edf2ed;padding:15px}a{color:#155d81}.notice{background:#fff0cd;padding:16px}.matrix{overflow-x:auto}table{width:100%;min-width:650px;border-collapse:collapse}th,td{padding:12px;border:1px solid #ccd8d1;vertical-align:top;text-align:left}th{background:#edf2ed}small{color:#4b5e55}</style><body>'+''.join(body)+'</body></html>'
    return '\n'.join(md)+'\n',page


def report_stage(out):
    meta=read(Path(out)/'run.json');plan=read(Path(out)/'research_plan.json')
    sources=read(Path(out)/'sources.json')['sources'];claims=read(Path(out)/'claims.json')
    if meta['skill_policy'].get('require_conditions'):
        absent=[c['claim_id'] for c in claims if not c.get('conditions')]
        if absent: raise ValueError('Skill 条件门控：缺少 conditions '+','.join(absent))
    result=dict(run_id=meta['run_id'],goal=plan['goal'],claims=claims,sources=sources,
                disclosure='离线教学：固定公开快照 + 明确标注的合成内部材料；确定性流程和人工证据矩阵，无 LLM 调用。' if meta['mode']=='offline' else 'DeerFlow 实时 Agent + 固定资料；模型生成待人工核验，内部材料为教学合成。')
    result['comparison']=read(ROOT/'fixtures/comparison_matrix.json')
    available={s['source_id'] for s in sources}
    for row in result['comparison']:
        for key in ['A','B','C']:
            if not set(row[key]['source_ids'])<=available:
                row[key]={'text':'本次运行资料不足','source_ids':[],'limitation':'对应来源未成功读取，不沿用预置结论。'}
    errors=check_sources(out)+check_claims(out)
    result['report_state']='draft_requires_correction' if errors else 'structure_checked_pending_human_review'
    result['disclosure']=('草稿：结构或引用尚未通过检查。' if errors else '结构检查通过；仍待人工核验语义。')+result['disclosure']
    write(Path(out)/'research_result.json',result)
    md,page=render_report(result)
    (Path(out)/'report.md').write_text(md,encoding='utf-8')
    (Path(out)/'report.html').write_text(page,encoding='utf-8')
    trace(out,'reports_generated',formats=['Markdown','HTML'],result_hash=digest(result))


def check_plan(out):
    out=Path(out);p=read(out/'research_plan.json');inp=read(out/'input.json');errors=[]
    for key in ['goal','scope','dimensions','sources','deliverables','assumptions','open_questions']:
        if key not in p: errors.append('计划缺少 '+key)
    for key in ['candidates','scenario','cutoff','local_priority']:
        if p.get('scope',{}).get(key)!=inp.get(key):errors.append('计划 scope 与输入不一致：'+key)
    if sorted(d['name'] for d in p['dimensions'])!=sorted(DIMENSIONS): errors.append('未覆盖五个研究维度')
    missing=[k for k in ['candidates','scenario','cutoff'] if not inp.get(k)]
    if missing and (p['status']!='needs_clarification' or not p['open_questions']): errors.append('关键缺项被静默忽略')
    if not missing and p['status']!='ready': errors.append('完整输入未形成可执行计划')
    if inp.get('local_priority'):
        if not any('本地部署' in d.get('question','') and '本地部署' in d.get('section','') for d in p['dimensions']): errors.append('本地部署约束没有同时进入资料需求与提纲')
    return errors


def check_sources(out):
    out=Path(out);data=read(out/'sources.json');errors=[];ids=set();known={s['source_id']:s for s in manifest()['sources']}
    run_meta=read(out/'run.json')
    allowed_runs={run_meta['run_id'],*run_meta.get('upstream_runs',[])}
    calls=data['tool_calls']
    live=read(out/'run.json')['mode']=='deerflow_live'
    expected_tools={'course_public_search','course_internal_search'} if live else {'public_snapshot','internal_snapshot'}
    if not expected_tools<={call['tool'] for call in calls}:errors.append('未记录两个 Tool 的返回')
    for c in calls:
        if c['error'] and c['status']!='error':errors.append('读取失败被标为成功或空结果')
        if c['status'] not in ['ok','empty','error']:errors.append('未知 Tool 状态')
    for s in data['sources']:
        sid=s.get('source_id')
        if sid not in known:errors.append('非法或缺失 source_id');continue
        if sid in ids:errors.append('重复 source_id')
        ids.add(sid);reference=known[sid]
        if s.get('acquisition_run_id') not in allowed_runs:errors.append(f'{sid} 获取运行无法关联')
        if s.get('tool_call_id') not in {call['call_id'] for call in calls}:errors.append(f'{sid} 获取调用无法关联')
        for key in ['kind','mode','title','origin_url','version','retrieved_at','published_at','synthetic']:
            if s.get(key)!=reference.get(key):errors.append(f'{sid} 字段 {key} 映射不一致')
        if not s.get('locator'):errors.append(f'{sid} 缺少 locator')
        if not s.get('content'):errors.append(f'{sid} 缺少真实 content')
        expected_passages=read(ROOT/'fixtures/passages.json')[sid]
        if s.get('content')!='\n\n'.join(p['excerpt'] for p in expected_passages):errors.append(f'{sid} content 不等于固定原文片段')
        if s.get('passages')!=expected_passages:errors.append(f'{sid} passages 与固定资料不一致')
        if s.get('status')!='ok':errors.append(f'{sid} 记录状态不正确')
        if sha(out/'snapshots'/f'{sid}.md')!=reference['sha256']: errors.append(f'{sid} 快照校验失败')
    if all(c['status']=='ok' for c in calls) and {s.get('kind') for s in data['sources']}!={'public','internal'}:errors.append('正常样例缺少一种资料')
    if all(c['status']=='empty' for c in calls) and data['sources']:errors.append('空结果产生了虚构资料')
    if (out/'extraction.json').exists():
        for f in read(out/'extraction.json')['findings']:
            if f['source_id'] not in ids:errors.append('抽取结果的 source_id 断链')
    return errors


def check_claims(out):
    out=Path(out);claims=read(out/'claims.json');sources={s['source_id']:s for s in read(out/'sources.json')['sources']};errors=[]
    known={s['source_id'] for s in manifest()['sources']}
    if len(claims)!=3:errors.append('需要三条主张')
    if len({c.get('claim_id') for c in claims})!=len(claims):errors.append('claim_id 不唯一')
    for c in claims:
        cid=c.get('claim_id','?');status=c.get('status')
        if status not in ['supported','conflict','insufficient']:errors.append(f'{cid} 尚未完成状态判断')
        if not c.get('conditions'):errors.append(f'{cid} 缺少对象版本与适用条件')
        if not c.get('rationale'):errors.append(f'{cid} 缺少判定理由或不足说明')
        ev=c.get('evidence',[])
        if not ev:errors.append(f'{cid} 缺少所查材料关联')
        if status=='conflict' and len({e.get('source_id') for e in ev})<2:errors.append(f'{cid} 没有保留双方材料')
        for e in ev:
            sid=e.get('source_id')
            if sid not in sources or sid not in known:errors.append(f'{cid} 引用未知来源 {sid}');continue
            if e.get('relation') not in ['support','contradict','context']:errors.append(f'{cid} relation 无效')
            locator=e.get('locator','');match=re.fullmatch(rf'{re.escape(sid)}:L(\d+)-L(\d+)',locator)
            if not match:errors.append(f'{cid} 定位格式无效');continue
            start,end=map(int,match.groups());lines=(out/'snapshots'/f'{sid}.md').read_text(encoding='utf-8').splitlines()
            if not 1<=start<=end<=len(lines):errors.append(f'{cid} 行号越界');continue
            actual='\n'.join(lines[start-1:end])
            if not e.get('excerpt') or e['excerpt']!=actual:errors.append(f'{cid} 引文与指定原文行不一致')
        if status=='supported' and not any(e.get('relation')=='support' for e in ev):errors.append(f'{cid} 没有支持型证据')
    return errors


def check_report(out):
    out=Path(out);errors=[]
    if not (out/'research_result.json').exists():return ['缺少统一研究结果']
    result=read(out/'research_result.json')
    if result['claims']!=read(out/'claims.json'):errors.append('报告事实与 claims.json 不一致，需要重生成')
    if result['sources']!=read(out/'sources.json')['sources']:errors.append('报告来源与来源表不一致')
    md,page=render_report(result)
    for name,expected in [('report.md',md),('report.html',page)]:
        if not (out/name).exists() or (out/name).read_text(encoding='utf-8')!=expected:errors.append(name+' 与统一事实或模板不一致')
    return errors


def check(out,stage='all'):
    stages=['plan','sources','claims','report'] if stage=='all' else [stage]
    errors=[]
    for name in stages:
        try: errors.extend(globals()['check_'+name](out))
        except (OSError,KeyError,TypeError,ValueError) as e: errors.append(f'{name}: {type(e).__name__}: {e}')
    result={'stage':stage,'passed':not errors,'errors':errors,
            'human_review_required':['引用是否支持语义','冲突的适用条件','结论强度与业务取舍']}
    write(Path(out)/f'check_{stage}.json',result)
    return result


def evaluate(out,fail=False):
    out=Path(out)
    if fail:
        result={'status':'grader_error','score':None,'reason':'controlled_grader_failure','controlled':True}
    else:
        checked=check(out)
        claims=read(out/'claims.json') if (out/'claims.json').exists() else []
        score=sum(bool(c.get('conditions'))+bool(c.get('rationale'))+bool(c.get('evidence')) for c in claims)
        result={'status':'completed','hard_checks_passed':checked['passed'],'errors':checked['errors'],
                'structural_score':score,'max_structural_score':9,
                'score_meaning':'三个主张各有条件、理由、证据三项结构；不是语义正确率或模型评分。',
                'human_review':'pending','semantic_score':None}
    write(out/'evaluation.json',result);trace(out,'evaluated',status=result['status'])
    return result


def compare(before,after,outfile):
    before=Path(before);after=Path(after);a=read(before/'run.json');b=read(after/'run.json')
    fields=['case_id','input_hash','fixture_hash','model_config','mode','runtime_config_hash','scenario','mapping_hash','claims_hash','engine_hash']
    mismatches=[k for k in fields if a.get(k)!=b.get(k)]
    ea=read(before/'evaluation.json');eb=read(after/'evaluation.json')
    valid=not mismatches and ea['status']=='completed' and eb['status']=='completed'
    result={'comparable':valid,'mismatches':mismatches,'before_run':a['run_id'],'after_run':b['run_id'],
            'skill_changed':a['skill_hash']!=b['skill_hash'],'before_evaluation':ea,'after_evaluation':eb,
            'elapsed_seconds':[a['elapsed_seconds'],b['elapsed_seconds']],'usage':[a['usage'],b['usage']],
            'decision':'待人工决定','rationale':'填写具体产物和证据。无改善可以回退；单案例不代表总体性能。',
            'scope':'确定性离线回归只验证课程程序及 Skill 策略；不能作为 LLM A/B 质量结论。' if a['mode']=='offline' else '单案例实时结果，仍需人工语义复核和更多保留样例。'}
    write(outfile,result)
    return result


def full_run(out,case='complete',scenario='normal',skill_path=None,mapping=None,claims_path=None):
    start=time.monotonic();out=new_run(out,case,skill_path,scenario=scenario)
    try:
        plan=plan_stage(out)
        if plan['status']=='needs_clarification':
            finish(out,'needs_clarification','critical_scope_missing',time.monotonic()-start);return out
        if scenario in ['budget','timeout']:
            cfg=read(out/'run.json')['runtime_config']
            limit=cfg['controlled_budget_tokens'] if scenario=='budget' else cfg['controlled_timeout_seconds']
            observed=limit+20 if scenario=='budget' else limit+3
            trace(out,'controlled_constraint',kind=scenario,observed=observed,limit=limit,
                  controlled=True,real_provider_usage=False)
            write(out/'stop.json',{'reason':'controlled_'+scenario,'stage':'after_plan_before_tools',
                                  'controlled':True,'observed':observed,'limit':limit,
                                  'not_completed':['collect','extract','claims','report']})
            finish(out,'stopped','controlled_'+scenario,time.monotonic()-start);return out
        collect_stage(out,scenario,mapping);extract_stage(out);claims_stage(out,claims_path)
        if scenario in ['empty','error']:
            finish(out,'incomplete','no_usable_sources',time.monotonic()-start);return out
        report_stage(out);evaluate(out)
        finish(out,'completed',elapsed=time.monotonic()-start)
    except Exception as e:
        write(out/'error.json',{'type':type(e).__name__,'message':str(e)})
        finish(out,'failed',type(e).__name__,time.monotonic()-start)
        raise
    return out


def doctor():
    errors=[]
    if sys.version_info<(3,10):errors.append('需要 Python 3.10 或更新版本')
    for s in manifest()['sources']:
        if not (ROOT/s['path']).is_file() or sha(ROOT/s['path'])!=s['sha256']:errors.append(s['source_id']+' 资料缺失或校验不符')
    try:policy()
    except (OSError,ValueError) as e:errors.append(str(e))
    return {'ready':not errors,'errors':errors,'python':sys.version.split()[0],
            'mode':'offline','network_required':False,'api_key_required':False,
            'note':'学生模板中的 TODO 会造成质量检查不通过，这是练习起点；doctor 只检查包和环境。'}
