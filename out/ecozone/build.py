import pandas as pd, json
d=pd.read_parquet('out/parsed/paleo.parquet')
d['ord']=range(len(d))
d['ecozone']=d.ecozone.fillna('').str.strip()
G=json.load(open('out/ref/explorer_stats.json'))['G']
rows=[];qa=dict(reports=0,no_eco_rows=0,only_in_rows=0,nonmonotonic_md=0,conflicting_in=0,conflicting_at_same_md=0,lead_in_rows=0,reports_with_pos=0,same_code_extend_reports=0)
for (api,rid),g in d.groupby(['api12','report_id'],sort=False):
    qa['reports']+=1
    if not g.md.is_monotonic_increasing and not g.sort_values('ord').md.is_monotonic_increasing: pass
    nonmono = not g.sort_values('ord').md.is_monotonic_increasing
    qa['nonmonotonic_md']+=nonmono
    g=g.sort_values(['md','ord'],kind='stable')
    last_md,last_tvd=int(g.md.iloc[-1]),int(g.tvd.iloc[-1])
    e=g[g.ecozone!='']
    if len(e)==0: qa['no_eco_rows']+=1; continue
    if not (e.eco_at_in=='AT').any(): qa['only_in_rows']+=1; continue
    cur=None; ivs=[]; lead=0; rconf=rext=rsame=False
    for r in e.itertuples():
        if r.eco_at_in=='AT':
            if cur is not None and r.ecozone==cur['ecozone']:
                cur['n']+=1; rext=True; cur['fl'].add('EXTENDED_SAME_AT')
                if r.eco_def_pos=='POS': cur['fl'].add('POS')
                continue
            if cur is not None:
                cur['base']=(r.md,r.tvd)
                if r.md==cur['top'][0]: cur['fl'].add('AT_CONFLICT_SAME_MD'); rsame=True
            cur=dict(ecozone=r.ecozone,top=(r.md,r.tvd),base=None,conf=r.eco_def_pos,n=1,fl=set())
            if r.eco_def_pos=='POS': cur['fl'].add('POS')
            ivs.append(cur)
        else:
            if cur is None: lead+=1; continue
            cur['n']+=1
            if r.ecozone!=cur['ecozone']: cur['fl'].add('IN_CONFLICT'); rconf=True
            if r.eco_def_pos=='POS': cur['fl'].add('POS')
    if lead: ivs[0]['fl'].add('LEAD_IN_ROWS_BEFORE_FIRST_AT'); qa['lead_in_rows']+=1
    if nonmono: 
        for i in ivs: i['fl'].add('NONMONOTONIC_FILE_ORDER')
    ivs[-1]['base']=(last_md,last_tvd); ivs[-1]['fl'].add('BASE_LAST_SAMPLE')
    qa['conflicting_in']+=rconf; qa['conflicting_at_same_md']+=rsame; qa['same_code_extend_reports']+=rext
    qa['reports_with_pos']+=any('POS' in i['fl'] for i in ivs)
    for i in ivs:
        rows.append((api,rid,i['ecozone'],int(i['top'][0]),int(i['base'][0]),int(i['top'][1]),int(i['base'][1]),i['conf'],i['n'],';'.join(sorted(i['fl']))))
o=pd.DataFrame(rows,columns='api12 report_id ecozone top_md base_md top_tvd base_tvd open_conf n_rows flags'.split())
for c in ['api12','report_id','ecozone']: o[c]=o[c].astype('string')
o.to_parquet('out/ecozone/ecozone_intervals.parquet',index=False); o.to_csv('out/ecozone/ecozone_intervals.csv',index=False)
qa['intervals']=len(o); qa['reports_with_intervals']=o.groupby(['api12','report_id']).ngroups
qa['rows_total']=len(d); qa['rows_blank_ecozone']=int((d.ecozone=='').sum())
qa['chk_rows_vs_G']=qa['rows_total']==G['rows']; qa['chk_blank_vs_G']=qa['rows_blank_ecozone']==G['eco_blank_rows']
qa['chk_reports_vs_G']=qa['reports']==G['reports']
pd.Series(qa,name='count').rename_axis('metric').reset_index().to_csv('out/ecozone/qa.csv',index=False)
print(qa); print(o.ecozone.value_counts().to_dict()); print(o.open_conf.value_counts().to_dict()); print(o.flags.value_counts().head(12))
print((o.base_md<o.top_md).sum(),(o.base_md==o.top_md).sum())
