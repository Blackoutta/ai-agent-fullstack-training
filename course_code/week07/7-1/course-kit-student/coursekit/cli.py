from __future__ import annotations
import argparse
import json
import shutil
import sys
import time
from pathlib import Path
from . import core as c


def main(argv=None):
    p=argparse.ArgumentParser(description='DeerFlow 课程应用：离线默认，不调用模型。')
    sub=p.add_subparsers(dest='command',required=True)
    sub.add_parser('doctor')
    for name in ['plan','run']:
        s=sub.add_parser(name);s.add_argument('--case',default='complete',choices=['complete','missing','changed','heldout'])
        s.add_argument('--out',required=True);s.add_argument('--skill')
        if name=='run':
            s.add_argument('--scenario',default='normal',choices=['normal','empty','error','partial','budget','timeout'])
            s.add_argument('--mapping');s.add_argument('--claims')
    s=sub.add_parser('collect');s.add_argument('--plan-run',required=True);s.add_argument('--out',required=True)
    s.add_argument('--scenario',default='normal',choices=['normal','empty','error','partial']);s.add_argument('--mapping')
    s=sub.add_parser('extract');s.add_argument('--run',required=True)
    s=sub.add_parser('report');s.add_argument('--source-run',required=True);s.add_argument('--out',required=True);s.add_argument('--claims',default=str(c.ROOT/'claims/workbook.json'))
    s=sub.add_parser('check');s.add_argument('--run',required=True);s.add_argument('--stage',default='all',choices=['plan','sources','claims','report','all'])
    s=sub.add_parser('evaluate');s.add_argument('--run',required=True);s.add_argument('--simulate-grader-error',action='store_true')
    s=sub.add_parser('compare');s.add_argument('--before',required=True);s.add_argument('--after',required=True);s.add_argument('--out',required=True)
    s=sub.add_parser('submit');s.add_argument('--lesson',type=int,choices=range(1,5),required=True);s.add_argument('--runs',nargs='+',required=True);s.add_argument('--out',required=True)
    args=p.parse_args(argv)
    try:
        start=time.monotonic();result={};code=0
        if args.command=='doctor':
            result=c.doctor();code=0 if result['ready'] else 1
        elif args.command=='plan':
            out=c.new_run(args.out,args.case,args.skill);c.plan_stage(out);c.finish(out,elapsed=time.monotonic()-start)
            result={'run':str(out),'check':c.check(out,'plan')}
        elif args.command=='run':
            out=c.full_run(args.out,args.case,args.scenario,args.skill,args.mapping,args.claims);result=c.read(out/'run.json')
        elif args.command=='collect':
            parent=Path(args.plan_run);old=c.read(parent/'run.json');inp=c.read(parent/'input.json')
            out=c.new_run(args.out,inp['case_id'],parent/'SKILL.md',scenario=args.scenario)
            c.import_artifacts(out,parent,['input.json','research_plan.json','report_outline.md'])
            c.collect_stage(out,args.scenario,args.mapping);c.finish(out,elapsed=time.monotonic()-start);result={'run':str(out),'check':c.check(out,'sources')}
        elif args.command=='extract':
            out=Path(args.run)
            if (out/'extraction.json').exists():raise ValueError('extraction.json 已存在，请新建 collect 运行后重试')
            result=c.extract_stage(out)
        elif args.command=='report':
            parent=Path(args.source_run);inp=c.read(parent/'input.json')
            out=c.new_run(args.out,inp['case_id'],parent/'SKILL.md')
            c.import_artifacts(out,parent,['input.json','research_plan.json','report_outline.md','sources.json','extraction.json'])
            c.claims_stage(out,args.claims);c.report_stage(out);c.finish(out,elapsed=time.monotonic()-start)
            result={'run':str(out),'check':c.check(out)}
        elif args.command=='check':
            result=c.check(args.run,args.stage);code=0 if result['passed'] else 1
        elif args.command=='evaluate':
            result=c.evaluate(args.run,args.simulate_grader_error);code=2 if result['status']=='grader_error' else 0
        elif args.command=='compare':
            if Path(args.out).exists():raise ValueError('对比文件已存在，请换一个文件名')
            result=c.compare(args.before,args.after,args.out);code=0 if result['comparable'] else 1
        elif args.command=='submit':
            out=Path(args.out).resolve()
            if out.exists():raise ValueError('提交目录已存在，请换一个名字')
            runs=[Path(x).resolve() for x in args.runs]
            if any(r==out or r in out.parents for r in runs):raise ValueError('提交目录不能位于任何来源运行目录内')
            for r in runs:c.read(r/'run.json')
            out.mkdir(parents=True)
            for i,r in enumerate(runs,1):shutil.copytree(r,out/f'run-{i:02d}')
            for src,dst in [('skill/SKILL.md','SKILL.md'),('adapters/mapping.py','mapping.py'),('claims/workbook.json','workbook.json')]:shutil.copy2(c.ROOT/src,out/dst)
            c.write(out/'submission.json',{'lesson':args.lesson,'runs':[c.read(r/'run.json')['run_id'] for r in runs],'submitted_at':c.now(),'manual_review':'pending'})
            result={'submission':str(out),'note':'第4课请另附 comparison.json 和保留或回退理由。'}
        print(json.dumps(result,ensure_ascii=False,indent=2));return code
    except (OSError,ValueError,KeyError,TypeError) as e:
        print(f'{type(e).__name__}: {e}',file=sys.stderr);return 2
