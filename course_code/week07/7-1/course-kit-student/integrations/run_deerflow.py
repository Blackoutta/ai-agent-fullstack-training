"""Optional real DeerFlow call. Never falls back to offline replay on failure."""
from pathlib import Path
import argparse
import importlib.util
import inspect
import json
import os
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from coursekit import core as c


def parse_answer(text):
    value=text.strip()
    if value.startswith('```json\n') and value.endswith('```'):value=value[8:-3].strip()
    elif value.startswith('```\n') and value.endswith('```'):value=value[4:-3].strip()
    data=json.loads(value)
    if not isinstance(data,dict) or 'research_plan' not in data or 'claims' not in data:
        raise ValueError('模型未返回 research_plan 与 claims JSON；原始响应已保存，不能当作成功报告。')
    return data


def main():
    p=argparse.ArgumentParser();p.add_argument('--config',required=True);p.add_argument('--model',required=True)
    p.add_argument('--out');p.add_argument('--case',default='complete',choices=['complete','missing','changed','heldout'])
    p.add_argument('--preflight',action='store_true');a=p.parse_args()
    from deerflow.client import DeerFlowClient
    from integrations.deerflow_tools import course_public_search, course_internal_search
    import yaml
    config_path=Path(a.config).resolve()
    config=yaml.safe_load(config_path.read_text(encoding='utf-8'))
    names={t['name'] for t in config.get('tools',[])}
    if not {'course_public_search','course_internal_search'}<=names:raise ValueError('配置缺少两个课程 Tool')
    if a.model not in {m['name'] for m in config.get('models',[])}:raise ValueError('model 必须是配置中的模型名称')
    for name in ['config_path','model_name','subagent_enabled']:
        if name not in inspect.signature(DeerFlowClient).parameters:raise ValueError('客户端接口与课程基线不一致：'+name)
    if not c.doctor()['ready']:raise ValueError('资料预检未通过')
    if a.preflight:
        # Exercise actual LangChain tool wrappers without making a model call.
        one=json.loads(course_public_search.invoke({'source_ids':['src_03']}))
        two=json.loads(course_internal_search.invoke({'source_ids':['src_05']}))
        if one['sources'][0]['source_id']!='src_03' or two['sources'][0]['source_id']!='src_05':raise ValueError('请先完成第二课 Tool 映射')
        print('通过：依赖、客户端签名、配置和两个真实 Tool 包装器；未调用模型，未验证完整 Agent。');return
    if not a.out:raise ValueError('实际调用需要 --out 新目录')
    start=time.monotonic();out=c.new_run(a.out,a.case,mode='deerflow_live')
    meta=c.read(out/'run.json');meta['model_config']={'model':a.model,'engine':'DeerFlowClient','config_sha256':c.sha(config_path)}
    meta['usage']={'input_tokens':None,'output_tokens':None,'total_tokens':None,'provider_calls':None,'measurement':'unknown_use_raw_events_for_provider_specific_accounting'}
    c.write(out/'run.json',meta)
    previous=os.environ.get('COURSE_TOOL_AUDIT_DIR');os.environ['COURSE_TOOL_AUDIT_DIR']=str(out)
    client=None;stream=None
    prompt=(c.ROOT/'skill/SKILL.md').read_text(encoding='utf-8')+'\n\n'+(c.ROOT/'integrations/live_prompt.md').read_text(encoding='utf-8')+'\nINPUT:\n'+json.dumps(c.case_input(a.case),ensure_ascii=False)
    (out/'prompt.txt').write_text(prompt,encoding='utf-8')
    try:
        client=DeerFlowClient(config_path=str(config_path),model_name=a.model,subagent_enabled=True,thinking_enabled=False)
        stream=client.stream(prompt,thread_id=meta['run_id'])
        chunks={};last=''
        with (out/'deerflow_events.jsonl').open('w',encoding='utf-8') as log:
            for event in stream:
                data=event.data
                log.write(json.dumps({'type':event.type,'data':data},ensure_ascii=False,default=str)+'\n');log.flush()
                if event.type=='messages-tuple' and data.get('type')=='ai' and isinstance(data.get('content'),str) and data['content']:
                    last=data.get('id') or '';chunks.setdefault(last,[]).append(data['content'])
        answer=''.join(chunks.get(last,[]));(out/'raw_answer.txt').write_text(answer,encoding='utf-8')
        result=parse_answer(answer)
        c.write(out/'research_plan.json',result['research_plan']);c.write(out/'claims.json',result['claims'])
        meta=c.read(out/'run.json');meta['claims_result_hash']=c.digest(result['claims']);c.write(out/'run.json',meta)
        if result['research_plan'].get('status')=='needs_clarification':
            c.finish(out,'needs_clarification','critical_scope_missing',time.monotonic()-start);return
        checked_plan=c.check(out,'plan')
        if not checked_plan['passed']:raise ValueError('真实计划未通过结构检查：'+str(checked_plan['errors']))
        audit_path=out/'tool_audit.jsonl'
        if not audit_path.exists():raise ValueError('没有课程 Tool 的实际调用证据，不能补造来源表。')
        audits=[json.loads(line) for line in audit_path.read_text(encoding='utf-8').splitlines()]
        got={x['tool'] for x in audits}
        if not {'course_public_search','course_internal_search'}<=got:raise ValueError('尚未验证两类 Tool 的实际调用')
        source_map={};calls=[]
        for i,audit in enumerate(audits):
            for src in audit['result']['sources']:
                if src['source_id'] is None:raise ValueError('Tool 返回缺失 source_id')
                src.update(acquisition_run_id=meta['run_id'],tool_call_id=f'live-{i}')
                source_map[src['source_id']]=src
            calls.append({'tool':audit['tool'],'call_id':f'live-{i}','status':audit['result']['status'],'error':audit['result'].get('error'),'controlled':False})
        c.write(out/'sources.json',{'status':'ok','mode':'snapshot','sources':list(source_map.values()),'tool_calls':calls})
        # Exact claims and citations are validated before making a final report.
        checked=c.check(out,'claims')
        if not checked['passed']:raise ValueError('真实模型输出未通过引用与结构检查：'+str(checked['errors']))
        c.report_stage(out)
        c.write(out/'live_validation.json',{'course_tool_calls':len(audits),'claims_structure_passed':True,
            'subagent_execution':'inspect deerflow_events.jsonl for actual task tool calls; not inferred from enabling flag',
            'human_semantic_review':'pending'})
        c.finish(out,'completed',elapsed=time.monotonic()-start)
        print('真实 Agent 响应与工具记录已保存：'+str(out)+'；仍需人工核验语义和子 Agent 执行。')
    except Exception as e:
        c.write(out/'error.json',{'type':type(e).__name__,'message':str(e)})
        c.finish(out,'failed',type(e).__name__,time.monotonic()-start)
        raise
    finally:
        if stream is not None:stream.close()
        if previous is None:os.environ.pop('COURSE_TOOL_AUDIT_DIR',None)
        else:os.environ['COURSE_TOOL_AUDIT_DIR']=previous

if __name__=='__main__':main()
