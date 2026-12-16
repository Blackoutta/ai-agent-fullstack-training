"""Create a separate config copy in the DeerFlow environment; keep the original unchanged."""
from pathlib import Path
import argparse
import yaml

def main():
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--out',required=True);a=p.parse_args()
    out=Path(a.out)
    if out.exists():raise SystemExit('输出已存在，请换名；不会覆盖配置。')
    data=yaml.safe_load(Path(a.base).read_text(encoding='utf-8'))
    names=['course_public_search','course_internal_search']
    data['tools']=[x for x in data.get('tools',[]) if x['name'] not in names]
    data['tools'] += [{'name':n,'group':'course-research','use':'integrations.deerflow_tools:'+n} for n in names]
    if not any(g['name']=='course-research' for g in data.get('tool_groups',[])):
        data.setdefault('tool_groups',[]).append({'name':'course-research'})
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(yaml.safe_dump(data,allow_unicode=True,sort_keys=False),encoding='utf-8')
    print('已生成独立配置；原配置未修改。请保持与原配置相同目录，以保留相对路径含义。')
if __name__=='__main__':main()
